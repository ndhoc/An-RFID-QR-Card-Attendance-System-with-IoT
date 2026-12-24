import json
import os
from datetime import datetime

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
s3 = boto3.client("s3")
lambda_client = boto3.client("lambda")

ATTENDANCE_RECORDS_TABLE = os.environ.get("ATTENDANCE_RECORDS_TABLE", "AttendanceRecords")
ATTENDANCE_CREDENTIALS_TABLE = os.environ.get("ATTENDANCE_CREDENTIALS_TABLE", "AttendanceCredentials")
REPORT_BUCKET = os.environ.get("REPORT_BUCKET")
MONTHLY_REPORT_FUNCTION_NAME = os.environ.get("MONTHLY_REPORT_FUNCTION_NAME", "rfid-qr-monthly-report")

records_table = dynamodb.Table(ATTENDANCE_RECORDS_TABLE)
credentials_table = dynamodb.Table(ATTENDANCE_CREDENTIALS_TABLE)

PRESIGNED_URL_EXPIRES = 300  # 5 phút

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
}



def _response(status_code: int, body: str, content_type: str = "application/json") -> dict:
    """Tạo phản hồi HTTP."""
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": content_type, **CORS_HEADERS},
        "body": body,
    }


def _get_method(event: dict) -> str:
    """Lấy HTTP method, hỗ trợ cả API Gateway v1 (REST) và v2 (HTTP API)."""
    return (event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method") or "GET").upper()


def _get_path(event: dict) -> str:
    """Lấy đường dẫn URL."""
    return (event.get("path") or event.get("requestContext", {}).get("http", {}).get("path") or "/")


def _get_query(event: dict) -> dict:
    return event.get("queryStringParameters") or {}


def _get_body(event: dict) -> dict:
    """Parse JSON body."""
    raw = event.get("body") or {}
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}
    return raw or {}



def _admin_page() -> dict:
    """GET /admin: trả về trang quản trị HTML đơn giản."""
    response = s3.get_object(Bucket=REPORT_BUCKET, Key="admin/index.html")
    html = response["Body"].read().decode("utf-8")
    return _response(200, html, "text/html; charset=utf-8")


def _attendance(month: str) -> dict:
    """GET /attendance?month=YYYY-MM: đọc AttendanceRecords từ DynamoDB."""
    if not month:
        return _response(400, json.dumps({"ok": False, "error": "Thiếu tham số month (YYYY-MM)"}))

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        return _response(400, json.dumps({"ok": False, "error": "Định dạng month phải là YYYY-MM"}))

    items = []
    query_kwargs = {"KeyConditionExpression": Key("monthKey").eq(month)}
    while True:
        resp = records_table.query(**query_kwargs)
        items.extend(resp.get("Items", []))
        last_key = resp.get("LastEvaluatedKey")
        if not last_key:
            break
        query_kwargs["ExclusiveStartKey"] = last_key

    return _response(200, json.dumps({
        "ok": True,
        "month": month,
        "count": len(items),
        "items": items,
    }, default=str))


def _call_monthly_report_lambda(month: str) -> dict:
    """Gọi trực tiếp Lambda monthly_report bằng boto3."""
    if not MONTHLY_REPORT_FUNCTION_NAME:
        raise RuntimeError("Chưa cấu hình biến môi trường MONTHLY_REPORT_FUNCTION_NAME")

    payload = json.dumps({"monthKey": month}).encode("utf-8")
    try:
        resp = lambda_client.invoke(
            FunctionName=MONTHLY_REPORT_FUNCTION_NAME,
            InvocationType="RequestResponse",
            Payload=payload,
        )
    except ClientError as exc:
        raise RuntimeError(f"Không gọi được Lambda monthly_report: {exc}") from exc

    raw_payload = resp.get("Payload")
    raw = raw_payload.read().decode("utf-8") if raw_payload else ""
    try:
        data = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Lambda monthly_report trả về không phải JSON: {raw}") from exc

    if resp.get("FunctionError"):
        message = data.get("errorMessage") or data.get("message") if isinstance(data, dict) else str(data)
        raise RuntimeError(f"Lambda monthly_report báo lỗi: {message}")

    if not isinstance(data, dict):
        raise RuntimeError(f"Lambda monthly_report trả về kiểu không hợp lệ: {data!r}")

    return data


def _reports_monthly(payload: dict) -> dict:
    """
    POST /reports/monthly:
    1. Gọi trực tiếp Lambda monthly_report để tạo CSV và lưu vào S3.
    2. Lấy bucket + s3Key từ phản hồi.
    3. Tạo presigned URL tải file (GET Object) có hạn 5 phút.
    4. Trả về URL cho client.
    """
    month = payload.get("month") or payload.get("monthKey")
    if not month:
        return _response(400, json.dumps({"ok": False, "error": "Thiếu trường 'month'/'monthKey' trong body"}))

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        return _response(400, json.dumps({"ok": False, "error": "Định dạng month phải là YYYY-MM"}))

    try:
        report_result = _call_monthly_report_lambda(month)
    except Exception as exc:
        return _response(502, json.dumps({"ok": False, "error": str(exc)}))

    if report_result.get("status") != "OK":
        status_code = 400 if report_result.get("status") == "INVALID_PAYLOAD" else 502
        return _response(status_code, json.dumps({
            "ok": False,
            "error": report_result.get("message", "API báo cáo không trả về trạng thái OK"),
            "report": report_result,
        }))

    s3_key = report_result.get("s3Key") or report_result.get("s3_key")
    bucket = report_result.get("bucket") or REPORT_BUCKET

    if not s3_key or not bucket:
        return _response(502, json.dumps({
            "ok": False,
            "error": f"API báo cáo không trả đủ S3 bucket/key: {report_result}",
        }))

    # Tạo presigned URL tải file (valid 5 phút)
    try:
        url = s3.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": bucket, "Key": s3_key},
            ExpiresIn=PRESIGNED_URL_EXPIRES,
        )
    except Exception as exc:
        return _response(500, json.dumps({"ok": False, "error": f"Không tạo được presigned URL: {exc}"}))

    return _response(200, json.dumps({
        "ok": True,
        "month": month,
        "bucket": bucket,
        "s3Key": s3_key,
        "url": url,
        "expiresIn": PRESIGNED_URL_EXPIRES,
        "recordCount": report_result.get("recordCount"),
    }))



def lambda_handler(event, context):
    """Entry point của AWS Lambda."""
    method = _get_method(event)
    path = _get_path(event)

    if method == "OPTIONS":
        return _response(200, "")

    if method == "GET" and path == "/admin":
        return _admin_page()

    if method == "GET" and path == "/attendance":
        month = _get_query(event).get("month", "")
        return _attendance(month)

    if method == "POST" and path == "/reports/monthly":
        payload = _get_body(event)
        return _reports_monthly(payload)

    return _response(404, json.dumps({"ok": False, "error": f"Không tìm thấy {method} {path}"}))