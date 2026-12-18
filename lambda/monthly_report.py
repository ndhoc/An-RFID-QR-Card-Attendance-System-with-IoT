"""Generate monthly attendance CSV reports from DynamoDB and upload them to S3."""

from __future__ import annotations

import csv
import io
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key


VN_TIMEZONE = timezone(timedelta(hours=7))
MONTH_KEY_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CSV_COLUMNS = (
    "employee_id",
    "date",
    "shift",
    "check_in_time_vn",
    "status",
    "credential_type",
    "device_id",
)
SHIFT_ORDER = {"MORNING": 0, "AFTERNOON": 1}


def _invalid(message: str, status: str = "INVALID_PAYLOAD") -> dict[str, str]:
    return {"status": status, "message": message}


def report_s3_key(month_key: str) -> str:
    """Return the target S3 object key for a given YYYY-MM month."""
    return f"reports/{month_key}/attendance.csv"


def query_month_records(table: Any, month_key: str) -> list[dict[str, Any]]:
    """Query all AttendanceRecords items matching monthKey across pages."""
    items: list[dict[str, Any]] = []
    query_args: dict[str, Any] = {
        "KeyConditionExpression": Key("monthKey").eq(month_key),
        "ConsistentRead": True,
    }

    while True:
        page = table.query(**query_args)
        items.extend(page.get("Items", []))
        if "LastEvaluatedKey" not in page:
            return items
        query_args["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def _format_check_in_vn(raw_check_in: str) -> tuple[str, str]:
    """Normalize an ISO 8601 timestamp to UTC+7 and extract its YYYY-MM-DD date."""
    if not raw_check_in:
        return "", ""
    try:
        parsed = datetime.fromisoformat(raw_check_in.replace("Z", "+00:00"))
    except ValueError:
        return raw_check_in, ""

    local_dt = (
        parsed.replace(tzinfo=VN_TIMEZONE) if parsed.tzinfo is None else parsed.astimezone(VN_TIMEZONE))
    return local_dt.isoformat(timespec="seconds"), local_dt.strftime("%Y-%m-%d")


def record_to_csv_row(item: dict[str, Any]) -> dict[str, str]:
    """Map one AttendanceRecords DynamoDB item to the 7 required CSV columns."""
    record_key = str(item.get("recordKey") or "").strip()
    key_parts = record_key.split("#") if record_key else []

    employee_id = str(item.get("credentialKey") or (key_parts[0] if key_parts else "")).strip()

    raw_check_in = str(item.get("checkIn") or "").strip()
    check_in_time_vn, parsed_date = _format_check_in_vn(raw_check_in)

    if len(key_parts) >= 2 and DATE_RE.match(key_parts[1]):
        date_str = key_parts[1]
    else:
        date_str = parsed_date

    shift = str(item.get("shift") or (key_parts[2] if len(key_parts) >= 3 else "")).strip()

    return {
        "employee_id": employee_id,
        "date": date_str,
        "shift": shift,
        "check_in_time_vn": check_in_time_vn,
        "status": str(item.get("status") or "").strip(),
        "credential_type": str(item.get("credentialType") or "").strip(),
        "device_id": str(item.get("deviceId") or "").strip(),
    }


def build_csv(items: list[dict[str, Any]]) -> tuple[str, int]:
    """Build CSV text with header row (even when items is empty) and row count."""
    rows = [record_to_csv_row(item) for item in items]
    rows.sort(
        key=lambda r: (
            r["employee_id"],
            r["date"],
            SHIFT_ORDER.get(r["shift"], 99),
            r["check_in_time_vn"],
            r["device_id"],
        )
    )

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue(), len(rows)


def generate_monthly_report(
    month_key: str,
    *,
    bucket: str,
    table_name: str = "AttendanceRecords",
    dynamodb_resource: Any = None,
    s3_client: Any = None,
) -> dict[str, Any]:
    """Read AttendanceRecords by monthKey, build CSV, and store it in private S3."""
    db = dynamodb_resource or boto3.resource("dynamodb")
    s3 = s3_client or boto3.client("s3")

    items = query_month_records(db.Table(table_name), month_key)
    csv_content, record_count = build_csv(items)
    s3_key = report_s3_key(month_key)

    s3.put_object(
        Bucket=bucket,
        Key=s3_key,
        Body=csv_content.encode("utf-8"),
        ContentType="text/csv; charset=utf-8",
    )

    return {
        "status": "OK",
        "monthKey": month_key,
        "bucket": bucket,
        "s3Key": s3_key,
        "recordCount": record_count,
    }


def lambda_handler(event: Any, context: Any) -> dict[str, Any]:
    """Lambda entry point accepting {'monthKey': 'YYYY-MM'} (or {'month': 'YYYY-MM'})."""
    if not isinstance(event, dict):
        return _invalid("Event must be a JSON object")

    raw_month = event.get("monthKey") if "monthKey" in event else event.get("month")
    if not isinstance(raw_month, str) or not MONTH_KEY_RE.match(raw_month.strip()):
        return _invalid("monthKey must match YYYY-MM (01-12)")
    month_key = raw_month.strip()

    raw_bucket = event.get("bucket")
    if raw_bucket is not None and (not isinstance(raw_bucket, str) or not raw_bucket.strip()):
        return _invalid("bucket must be a non-empty string when provided")
    bucket = (raw_bucket.strip() if isinstance(raw_bucket, str) else os.environ.get("REPORT_BUCKET", "").strip())
    if not bucket:
        return _invalid("REPORT_BUCKET environment variable or event.bucket is required", status="MISSING_CONFIG",)

    table_name = os.environ.get("RECORDS_TABLE", "AttendanceRecords").strip() or "AttendanceRecords"
    return generate_monthly_report(month_key, bucket=bucket, table_name=table_name)