"""Process RFID/QR scan events into one attendance record per employee, day and shift."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, time, timedelta, timezone
from typing import Any

import boto3
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError


VN_TIMEZONE = timezone(timedelta(hours=7))
REQUIRED_FIELDS = ("eventId", "deviceId", "credentialType", "credentialId", "scannedAt")
CREDENTIAL_TABLE = os.environ.get("CREDENTIAL_TABLE", "AttendanceCredentials")
RECORDS_TABLE = os.environ.get("RECORDS_TABLE", "AttendanceRecords")
LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)


def _publish_late_notification(topic_arn: str, record: dict[str, Any], credential: dict[str, Any]) -> str:
    """Notify the administrator only for a newly inserted late check-in."""
    shift_name = "Ca sáng" if record["shift"] == "MORNING" else "Ca chiều"
    message = "\n".join(
        [
            "THÔNG BÁO CHẤM CÔNG ĐI MUỘN",
            "",
            f"Nhân viên: {credential.get('fullName') or record['credentialKey']}",
            f"Mã nhân viên: {record['credentialKey']}",
            f"Bộ phận: {credential.get('department') or 'Chưa cập nhật'}",
            f"Ca làm: {shift_name}",
            f"Giờ vào (Việt Nam): {record['checkIn']}",
            f"Thiết bị: {record['deviceId']}",
            f"Mã bản ghi: {record['recordKey']}",
        ]
    )
    response = boto3.client("sns").publish(
        TopicArn=topic_arn,
        Subject="Thông báo chấm công đi muộn",
        Message=message,
    )
    return response["MessageId"]


def _invalid(message: str) -> dict[str, str]:
    return {"status": "INVALID_PAYLOAD", "message": message}


def _credential_error_result(
    payload: dict[str, str], local_at: datetime, status: str, message: str
) -> dict[str, str]:
    """Notify rejected credentials using the existing attendance alert topic."""
    topic_arn = os.environ.get("LATE_ALERT_TOPIC_ARN", "").strip()
    if not topic_arn:
        raise RuntimeError("LATE_ALERT_TOPIC_ARN is required for credential error alerts")
    reason = {
        "UNKNOWN_CREDENTIAL": "Mã thẻ không tồn tại",
        "INACTIVE_CREDENTIAL": "Thẻ đã bị vô hiệu hóa",
    }[status]
    response = boto3.client("sns").publish(
        TopicArn=topic_arn,
        Subject="Cảnh báo quét thẻ lỗi",
        Message="\n".join([
            "CẢNH BÁO QUÉT THẺ LỖI",
            "",
            f"Nguyên nhân: {reason}",
            f"Trạng thái: {status}",
            f"Loại thẻ: {payload['credentialType']}",
            f"Thiết bị: {payload['deviceId']}",
            f"Thời gian quét (Việt Nam): {local_at.isoformat(timespec='seconds')}",
            f"Mã sự kiện: {payload['eventId']}",
            "Không ghi nhận chấm công cho lượt quét này.",
        ]),
    )
    return {
        "status": status,
        "message": message,
        "notificationMessageId": response["MessageId"],
    }


def _parse_event(event: Any) -> tuple[dict[str, str], datetime] | dict[str, str]:
    if not isinstance(event, dict):
        return _invalid("Event must be a JSON object")

    for field in REQUIRED_FIELDS:
        if not isinstance(event.get(field), str) or not event[field].strip():
            return _invalid(f"Missing or invalid field: {field}")

    if event["credentialType"] not in ("RFID", "QR"):
        return _invalid("credentialType must be RFID or QR")

    try:
        scanned_at = datetime.fromisoformat(event["scannedAt"].replace("Z", "+00:00"))
    except ValueError:
        return _invalid("scannedAt must be an ISO 8601 UTC timestamp")
    if scanned_at.tzinfo is None or scanned_at.utcoffset() != timedelta(0):
        return _invalid("scannedAt must include the UTC timezone")

    return ({field: event[field].strip() for field in REQUIRED_FIELDS}, scanned_at)


def _holiday_dates() -> set[str]:
    raw = os.environ.get("HOLIDAY_DATES", "")
    return {item.strip() for item in raw.split(",") if item.strip()}


def _shift_and_status(local_time: time) -> tuple[str, str] | None:
    if time(6) <= local_time < time(11):
        return "MORNING", "LATE" if local_time > time(7, 5) else "ON_TIME"
    if time(12) <= local_time < time(17):
        return "AFTERNOON", "LATE" if local_time > time(13, 5) else "ON_TIME"
    return None


def _find_credential(table: Any, credential_type: str, credential_id: str) -> list[dict[str, Any]]:
    field = "cardId" if credential_type == "RFID" else "qrCode"
    matches: list[dict[str, Any]] = []
    scan_args: dict[str, Any] = {
        "FilterExpression": Attr(field).eq(credential_id),
        "ConsistentRead": True,
    }

    while True:
        page = table.scan(**scan_args)
        matches.extend(page.get("Items", []))
        if len(matches) > 1 or "LastEvaluatedKey" not in page:
            return matches
        scan_args["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def _process_event(event: Any) -> dict[str, Any]:
    """Validate a scan, notify rejected credentials, or record attendance."""
    parsed = _parse_event(event)
    if isinstance(parsed, dict):
        return parsed
    payload, scanned_at = parsed

    local_at = scanned_at.astimezone(VN_TIMEZONE)
    shift_result = _shift_and_status(local_at.time())
    if shift_result is None:
        return {"status": "OUTSIDE_SHIFT", "message": "Scan is outside check-in hours"}
    shift, status = shift_result

    db = boto3.resource("dynamodb")
    credentials = _find_credential(
        db.Table(CREDENTIAL_TABLE), payload["credentialType"], payload["credentialId"]
    )
    if not credentials:
        return _credential_error_result(
            payload, local_at, "UNKNOWN_CREDENTIAL", "Scan code was not found"
        )
    if len(credentials) > 1:
        return {"status": "AMBIGUOUS_CREDENTIAL", "message": "Scan code matches multiple employees"}

    credential = credentials[0]
    if credential.get("active") is not True:
        return _credential_error_result(
            payload, local_at, "INACTIVE_CREDENTIAL", "Credential is inactive"
        )

    credential_key = credential["credentialKey"]
    local_date = local_at.strftime("%Y-%m-%d")
    month_key = local_at.strftime("%Y-%m")
    if local_date in _holiday_dates():
        return {
            "status": "HOLIDAY",
            "credentialKey": credential_key,
            "shift": shift,
            "date": local_date,
            "monthKey": month_key,
            "message": "Scan occurred on a configured holiday; attendance was not recorded",
        }

    record_key = f"{credential_key}#{local_date}#{shift}"
    record = {
        "monthKey": month_key,
        "recordKey": record_key,
        "credentialKey": credential_key,
        "shift": shift,
        "checkIn": local_at.isoformat(timespec="seconds"),
        "checkOut": None,
        "status": status,
        "note": "",
        "eventId": payload["eventId"],
        "deviceId": payload["deviceId"],
        "credentialType": payload["credentialType"],
        "credentialId": payload["credentialId"],
        "scannedAt": scanned_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
    }

    topic_arn = os.environ.get("LATE_ALERT_TOPIC_ARN", "").strip()
    if status == "LATE" and not topic_arn:
        raise RuntimeError("LATE_ALERT_TOPIC_ARN is required for late check-ins")

    try:
        db.Table(RECORDS_TABLE).put_item(
            Item=record,
            ConditionExpression="attribute_not_exists(monthKey)",
        )
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
            return {"status": "DUPLICATE", "recordKey": record_key}
        raise

    result = {
        "status": status,
        "credentialKey": credential_key,
        "shift": shift,
        "monthKey": month_key,
        "recordKey": record_key,
        "checkIn": record["checkIn"],
    }
    if status == "LATE":
        result["notificationMessageId"] = _publish_late_notification(topic_arn, record, credential)
    return result


def lambda_handler(event: Any, context: Any) -> dict[str, Any]:
    """Process an IoT scan and log correlation IDs, outcome, and exceptions."""
    source = event if isinstance(event, dict) else {}
    log_context = {
        key: source[key] if isinstance(source.get(key), str) else None
        for key in ("eventId", "deviceId")
    }
    log_context["requestId"] = getattr(context, "aws_request_id", None)
    LOGGER.info(json.dumps({**log_context, "status": "PROCESSING"}, ensure_ascii=False))
    try:
        result = _process_event(event)
    except Exception as exc:
        failure = {**log_context, "status": "ERROR", "errorType": type(exc).__name__}
        if isinstance(exc, ClientError):
            failure["errorCode"] = exc.response.get("Error", {}).get("Code")
            failure["operation"] = exc.operation_name
        LOGGER.exception(json.dumps(failure, ensure_ascii=False))
        raise

    outcome = {
        **log_context,
        **{key: result[key] for key in (
            "status", "message", "monthKey", "recordKey", "shift", "notificationMessageId"
        ) if key in result},
    }
    log = LOGGER.info if result["status"] in ("ON_TIME", "LATE", "DUPLICATE") else LOGGER.warning
    log(json.dumps(outcome, ensure_ascii=False))
    return result
