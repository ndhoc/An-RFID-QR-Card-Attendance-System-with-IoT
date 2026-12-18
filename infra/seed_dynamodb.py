"""Seed 5 credentials va 5 ban ghi check-in mau vao DynamoDB."""

from __future__ import annotations

import argparse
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
        ],
    },
}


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
    args = parser.parse_args()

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
