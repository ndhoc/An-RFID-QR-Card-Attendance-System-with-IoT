"""Offline pytest checks for the W2-05 monthly CSV report generator."""

from __future__ import annotations

import csv
import importlib.util
import io
from pathlib import Path

import pytest


MODULE_PATH = Path(__file__).resolve().parents[1] / "lambda" / "monthly_report.py"
SPEC = importlib.util.spec_from_file_location("monthly_report", MODULE_PATH)
assert SPEC and SPEC.loader
monthly_report = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(monthly_report)


class FakeRecordsTable:
    def __init__(self, pages_by_month: dict[str, list[list[dict]]]):
        self.pages_by_month = pages_by_month
        self.calls: list[dict] = []

    def query(self, **kwargs):
        assert kwargs.get("ConsistentRead") is True
        self.calls.append(kwargs)
        expr = kwargs["KeyConditionExpression"]
        month_key = expr.get_expression()["values"][1]
        pages = self.pages_by_month.get(month_key, [[]])
        page_index = kwargs.get("ExclusiveStartKey", {}).get("page", 0)
        response: dict = {"Items": list(pages[page_index])}
        if page_index + 1 < len(pages):
            response["LastEvaluatedKey"] = {"page": page_index + 1}
        return response


class FakeDynamoDB:
    def __init__(self, pages_by_month: dict[str, list[list[dict]]]):
        self.records_table = FakeRecordsTable(pages_by_month)

    def Table(self, name: str):
        assert name == "AttendanceRecords"
        return self.records_table


class FakeS3Client:
    def __init__(self):
        self.objects: dict[tuple[str, str], dict] = {}

    def put_object(self, *, Bucket: str, Key: str, Body: bytes, ContentType: str):
        self.objects[(Bucket, Key)] = {
            "Body": Body,
            "ContentType": ContentType,
        }


@pytest.fixture
def fake_aws(monkeypatch: pytest.MonkeyPatch) -> tuple[FakeDynamoDB, FakeS3Client]:
    pages_by_month: dict[str, list[list[dict]]] = {
        "2026-11": [
            [
                {
                    "monthKey": "2026-11",
                    "recordKey": "emp-002#2026-11-17#AFTERNOON",
                    "credentialKey": "emp-002",
                    "shift": "AFTERNOON",
                    "checkIn": "2026-11-17T13:10:00+07:00",
                    "status": "LATE",
                    "credentialType": "QR",
                    "deviceId": "rfid-qr-attendance-reader-01",
                },
                {
                    "monthKey": "2026-11",
                    "recordKey": "emp-001#2026-11-17#AFTERNOON",
                    "credentialKey": "emp-001",
                    "shift": "AFTERNOON",
                    "checkIn": "2026-11-17T13:02:00+07:00",
                    "status": "ON_TIME",
                    "credentialType": "QR",
                    "deviceId": "rfid-qr-attendance-reader-01",
                },
            ],
            [
                {
                    "monthKey": "2026-11",
                    "recordKey": "emp-001#2026-11-17#MORNING",
                    "credentialKey": "emp-001",
                    "shift": "MORNING",
                    "checkIn": "2026-11-17T07:05:00+07:00",
                    "status": "ON_TIME",
                    "credentialType": "RFID",
                    "deviceId": "rfid-qr-attendance-reader-01",
                }
            ],
        ],
        "2026-12": [
            [
                {
                    "monthKey": "2026-12",
                    "recordKey": "emp-001#2026-12-10#MORNING",
                    "credentialKey": "emp-001",
                    "shift": "MORNING",
                    "checkIn": "2026-12-10T00:05:00Z",
                    "checkOut": None,
                    "status": "ON_TIME",
                    "note": "",
                }
            ]
        ],
    }
    db = FakeDynamoDB(pages_by_month)
    s3 = FakeS3Client()

    monkeypatch.setattr(monthly_report.boto3, "resource", lambda service: db)
    monkeypatch.setattr(monthly_report.boto3, "client", lambda service: s3)
    monkeypatch.setenv("REPORT_BUCKET", "w1-attendance-reports-1210")
    monkeypatch.setenv("RECORDS_TABLE", "AttendanceRecords")
    return db, s3


def test_populated_month_paginates_sorts_and_writes_csv_to_s3(
    fake_aws: tuple[FakeDynamoDB, FakeS3Client],
):
    db, s3 = fake_aws
    result = monthly_report.lambda_handler({"monthKey": "2026-11"}, None)
    assert result == {
        "status": "OK",
        "monthKey": "2026-11",
        "bucket": "w1-attendance-reports-1210",
        "s3Key": "reports/2026-11/attendance.csv",
        "recordCount": 3,
    }
    assert len(db.records_table.calls) == 2

    stored = s3.objects[("w1-attendance-reports-1210", "reports/2026-11/attendance.csv")]
    assert stored["ContentType"] == "text/csv; charset=utf-8"

    rows = list(csv.reader(io.StringIO(stored["Body"].decode("utf-8"))))
    assert rows == [
        [
            "employee_id",
            "date",
            "shift",
            "check_in_time_vn",
            "status",
            "credential_type",
            "device_id",
        ],
        [
            "emp-001",
            "2026-11-17",
            "MORNING",
            "2026-11-17T07:05:00+07:00",
            "ON_TIME",
            "RFID",
            "rfid-qr-attendance-reader-01",
        ],
        [
            "emp-001",
            "2026-11-17",
            "AFTERNOON",
            "2026-11-17T13:02:00+07:00",
            "ON_TIME",
            "QR",
            "rfid-qr-attendance-reader-01",
        ],
        [
            "emp-002",
            "2026-11-17",
            "AFTERNOON",
            "2026-11-17T13:10:00+07:00",
            "LATE",
            "QR",
            "rfid-qr-attendance-reader-01",
        ],
    ]


def test_empty_month_writes_header_only_csv(
    fake_aws: tuple[FakeDynamoDB, FakeS3Client],
):
    _, s3 = fake_aws
    result = monthly_report.lambda_handler({"monthKey": "2026-01"}, None)
    assert result["status"] == "OK"
    assert result["recordCount"] == 0
    assert result["s3Key"] == "reports/2026-01/attendance.csv"

    stored = s3.objects[("w1-attendance-reports-1210", "reports/2026-01/attendance.csv")]
    assert stored["Body"].decode("utf-8") == (
        "employee_id,date,shift,check_in_time_vn,status,credential_type,device_id\n"
    )


def test_seeded_record_without_device_fields_and_utc_checkin(
    fake_aws: tuple[FakeDynamoDB, FakeS3Client],
):
    _, s3 = fake_aws
    result = monthly_report.lambda_handler(
        {"month": "2026-12", "bucket": "custom-bucket"},
        None,
    )
    assert result["status"] == "OK"
    assert result["bucket"] == "custom-bucket"

    csv_text = s3.objects[("custom-bucket", "reports/2026-12/attendance.csv")]["Body"].decode(
        "utf-8"
    )
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert rows == [
        {
            "employee_id": "emp-001",
            "date": "2026-12-10",
            "shift": "MORNING",
            "check_in_time_vn": "2026-12-10T07:05:00+07:00",
            "status": "ON_TIME",
            "credential_type": "",
            "device_id": "",
        }
    ]


@pytest.mark.parametrize(
    "payload",
    ["bad", {}, {"monthKey": "2026-13"}],
)
def test_invalid_payloads_do_not_write(
    fake_aws: tuple[FakeDynamoDB, FakeS3Client],
    payload: object,
):
    _, s3 = fake_aws
    assert monthly_report.lambda_handler(payload, None)["status"] == "INVALID_PAYLOAD"
    assert len(s3.objects) == 0


def test_missing_bucket_config_does_not_write(
    fake_aws: tuple[FakeDynamoDB, FakeS3Client],
    monkeypatch: pytest.MonkeyPatch,
):
    _, s3 = fake_aws
    monkeypatch.setenv("REPORT_BUCKET", "")
    missing = monthly_report.lambda_handler({"monthKey": "2026-11"}, None)
    assert missing["status"] == "MISSING_CONFIG"
    assert len(s3.objects) == 0
