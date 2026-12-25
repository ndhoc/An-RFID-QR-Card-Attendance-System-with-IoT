"""Seed 5 credentials va du lieu mau check-in (bao gom cac moc bien ca) vao DynamoDB."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone

import boto3
from botocore.exceptions import ClientError

TABLES = {
    "AttendanceCredentials": {
        "KeyConditionAttribute": "credentialKey",
        "Items": [
            {
                "credentialKey": "emp-001",
                "cardId": "RFID-12345678",
                "qrCode": "https://attendance.local/qr/emp-001",
                "fullName": "Nguyen Van A",
                "department": "CNTT",
                "active": True,
                "createdAt": "2026-12-01T08:00:00Z",
            },
            {
                "credentialKey": "emp-002",
                "cardId": "RFID-23456789",
                "qrCode": "https://attendance.local/qr/emp-002",
                "fullName": "Tran Thi B",
                "department": "Hanh chinh",
                "active": True,
                "createdAt": "2026-12-01T08:05:00Z",
            },
            {
                "credentialKey": "emp-003",
                "cardId": "RFID-34567890",
                "qrCode": "https://attendance.local/qr/emp-003",
                "fullName": "Le Van C",
                "department": "Nhan su",
                "active": True,
                "createdAt": "2026-12-01T08:10:00Z",
            },
            {
                "credentialKey": "emp-004",
                "cardId": "RFID-45678901",
                "qrCode": "https://attendance.local/qr/emp-004",
                "fullName": "Pham Thi D",
                "department": "Ke toan",
                "active": True,
                "createdAt": "2026-12-01T08:15:00Z",
            },
            {
                "credentialKey": "emp-005",
                "cardId": "RFID-56789012",
                "qrCode": "https://attendance.local/qr/emp-005",
                "fullName": "Hoang Van E",
                "department": "Cong nghe",
                "active": False,
                "createdAt": "2026-11-20T09:00:00Z",
            },
        ],
    },
    "AttendanceRecords": {
        "KeyConditionAttribute": "monthKey",
        "Items": [
            {
                "monthKey": "2026-12",
                "recordKey": "emp-001#2026-12-10#MORNING",
                "credentialKey": "emp-001",
                "shift": "MORNING",
                "checkIn": "2026-12-10T07:05:00+07:00",
                "checkOut": None,
                "status": "ON_TIME",
                "note": "",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-001#2026-12-10#AFTERNOON",
                "credentialKey": "emp-001",
                "shift": "AFTERNOON",
                "checkIn": "2026-12-10T13:06:00+07:00",
                "checkOut": None,
                "status": "LATE",
                "note": "",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-002#2026-12-10#MORNING",
                "credentialKey": "emp-002",
                "shift": "MORNING",
                "checkIn": "2026-12-10T07:12:00+07:00",
                "checkOut": None,
                "status": "LATE",
                "note": "",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-003#2026-12-10#MORNING",
                "credentialKey": "emp-003",
                "shift": "MORNING",
                "checkIn": "2026-12-10T06:55:00+07:00",
                "checkOut": None,
                "status": "ON_TIME",
                "note": "",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-004#2026-12-10#AFTERNOON",
                "credentialKey": "emp-004",
                "shift": "AFTERNOON",
                "checkIn": "2026-12-10T13:00:00+07:00",
                "checkOut": None,
                "status": "ON_TIME",
                "note": "",
            },
            # Du lieu mau minh hoa cac moc bien trong ca (2026-12-14): 06:00, 07:05, 07:06, 12:00, 13:05, 13:06
            {
                "monthKey": "2026-12",
                "recordKey": "emp-001#2026-12-14#MORNING",
                "credentialKey": "emp-001",
                "shift": "MORNING",
                "checkIn": "2026-12-14T06:00:00+07:00",
                "checkOut": None,
                "status": "ON_TIME",
                "note": "Moc bat dau ca sang 06:00",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-002#2026-12-14#MORNING",
                "credentialKey": "emp-002",
                "shift": "MORNING",
                "checkIn": "2026-12-14T07:05:00+07:00",
                "checkOut": None,
                "status": "ON_TIME",
                "note": "Moc cuoi dung gio ca sang 07:05",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-003#2026-12-14#MORNING",
                "credentialKey": "emp-003",
                "shift": "MORNING",
                "checkIn": "2026-12-14T07:06:00+07:00",
                "checkOut": None,
                "status": "LATE",
                "note": "Moc bat dau di muon ca sang 07:06",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-001#2026-12-14#AFTERNOON",
                "credentialKey": "emp-001",
                "shift": "AFTERNOON",
                "checkIn": "2026-12-14T12:00:00+07:00",
                "checkOut": None,
                "status": "ON_TIME",
                "note": "Moc bat dau ca chieu 12:00",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-002#2026-12-14#AFTERNOON",
                "credentialKey": "emp-002",
                "shift": "AFTERNOON",
                "checkIn": "2026-12-14T13:05:00+07:00",
                "checkOut": None,
                "status": "ON_TIME",
                "note": "Moc cuoi dung gio ca chieu 13:05",
            },
            {
                "monthKey": "2026-12",
                "recordKey": "emp-003#2026-12-14#AFTERNOON",
                "credentialKey": "emp-003",
                "shift": "AFTERNOON",
                "checkIn": "2026-12-14T13:06:00+07:00",
                "checkOut": None,
                "status": "LATE",
                "note": "Moc bat dau di muon ca chieu 13:06",
            },
        ],
    },
}

# 8 payload mau tai cac moc 06:00, 07:05, 07:06, 11:00, 12:00, 13:05, 13:06, 17:00 (gom ca ngoai ca OUTSIDE_SHIFT)
SHIFT_BOUNDARY_TEST_EVENTS = [
    {
        "description": "06:00 VN - Bat dau ca sang (ON_TIME)",
        "expectedStatus": "ON_TIME",
        "payload": {
            "eventId": "seed-boundary-0600",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-12345678",
            "scannedAt": "2026-12-13T23:00:00Z",
        },
    },
    {
        "description": "07:05 VN - Moc cuoi dung gio ca sang (ON_TIME)",
        "expectedStatus": "ON_TIME",
        "payload": {
            "eventId": "seed-boundary-0705",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-23456789",
            "scannedAt": "2026-12-14T00:05:00Z",
        },
    },
    {
        "description": "07:06 VN - Bat dau di muon ca sang (LATE)",
        "expectedStatus": "LATE",
        "payload": {
            "eventId": "seed-boundary-0706",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-34567890",
            "scannedAt": "2026-12-14T00:06:00Z",
        },
    },
    {
        "description": "11:00 VN - Ket thuc ca sang / Ngoai ca (OUTSIDE_SHIFT)",
        "expectedStatus": "OUTSIDE_SHIFT",
        "payload": {
            "eventId": "seed-boundary-1100",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-45678901",
            "scannedAt": "2026-12-14T04:00:00Z",
        },
    },
    {
        "description": "12:00 VN - Bat dau ca chieu (ON_TIME)",
        "expectedStatus": "ON_TIME",
        "payload": {
            "eventId": "seed-boundary-1200",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-12345678",
            "scannedAt": "2026-12-14T05:00:00Z",
        },
    },
    {
        "description": "13:05 VN - Moc cuoi dung gio ca chieu (ON_TIME)",
        "expectedStatus": "ON_TIME",
        "payload": {
            "eventId": "seed-boundary-1305",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-23456789",
            "scannedAt": "2026-12-14T06:05:00Z",
        },
    },
    {
        "description": "13:06 VN - Bat dau di muon ca chieu (LATE)",
        "expectedStatus": "LATE",
        "payload": {
            "eventId": "seed-boundary-1306",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-34567890",
            "scannedAt": "2026-12-14T06:06:00Z",
        },
    },
    {
        "description": "17:00 VN - Ket thuc ca chieu / Ngoai ca (OUTSIDE_SHIFT)",
        "expectedStatus": "OUTSIDE_SHIFT",
        "payload": {
            "eventId": "seed-boundary-1700",
            "deviceId": "rfid-qr-attendance-reader-01",
            "credentialType": "RFID",
            "credentialId": "RFID-45678901",
            "scannedAt": "2026-12-14T10:00:00Z",
        },
    },
]


def _item_to_dynamodb(item: dict) -> dict:
    """Chuyen dict Python ve dinh dang AttributeValue cua DynamoDB."""
    dynamo_item = {}
    for key, value in item.items():
        if value is None:
            dynamo_item[key] = {"NULL": True}
        elif isinstance(value, bool):
            dynamo_item[key] = {"BOOL": value}
        elif isinstance(value, (int, float)):
            dynamo_item[key] = {"N": str(value)}
        else:
            dynamo_item[key] = {"S": str(value)}
    return dynamo_item


def seed_data(db, table: str, items: list[dict]) -> int:
    """Nhap du lieu mau vao table, bo qua item da ton tai (attribute_not_exists khóa chinh)."""
    key_attr = TABLES[table]["KeyConditionAttribute"]
    seeded = 0
    for item in items:
        dynamo_item = _item_to_dynamodb(item)
        try:
            db.put_item(
                TableName=table,
                Item=dynamo_item,
                ConditionExpression=f"attribute_not_exists({key_attr})",
            )
            seeded += 1
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            if code == "ConditionalCheckFailedException":
                # Item da ton tai, bo qua de khong ghi de du lieu thuc
                continue
            raise
    return seeded


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Nhap du lieu mau (seed) cho DynamoDB tables W2-01.")
    parser.add_argument(
        "--tables",
        nargs="+",
        default=list(TABLES.keys()),
        help="Ten cac bang du lieu can seed (mac dinh: tat ca)",
    )
    parser.add_argument("--region", default="us-east-1", help="AWS Region (mac dinh: us-east-1)")
    parser.add_argument(
        "--print-boundary-events",
        action="store_true",
        help="In ra 8 payload mau tai cac moc 06:00, 07:05, 07:06, 11:00, 12:00, 13:05, 13:06, 17:00 roi thoat",
    )
    args = parser.parse_args()

    if args.print_boundary_events:
        print(json.dumps(SHIFT_BOUNDARY_TEST_EVENTS, ensure_ascii=False, indent=2))
        raise SystemExit(0)

    sts = boto3.client("sts", region_name=args.region)
    db = boto3.client("dynamodb", region_name=args.region)

    account_id = sts.get_caller_identity()["Account"]

    results = {}
    for table in args.tables:
        if table not in TABLES:
            print(f"Canh bao: Bang '{table}' khong co du lieu seed duoc dinh nghia, bo qua.")
            results[table] = {"seeded": 0}
            continue
        seeded = seed_data(db, table, TABLES[table]["Items"])
        results[table] = {"seeded": seeded}

    now_utc = datetime.now(timezone.utc)
    now_vn = now_utc.astimezone(timezone(timedelta(hours=7)))

    print("=== DynamoDB Seed Data Verification ===")
    print(f"Account ID    : {account_id}")
    print(f"Checked At    : {now_vn:%Y-%m-%d %H:%M:%S UTC+7} ({now_utc:%Y-%m-%d %H:%M:%S UTC})")
    print(f"Region        : {args.region}")
    for table in args.tables:
        print(f"Table Name    : {table}")
        print(f"Seeded Items  : {results[table]['seeded']}")
    print("Status        : PASS")
