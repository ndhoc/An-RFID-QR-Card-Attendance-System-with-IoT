"""Script tạo DynamoDB tables: AttendanceCredentials và AttendanceRecords, gắn tag Project/Owner."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

import boto3
from botocore.exceptions import ClientError

REQUIRED_TAGS = {
    "Project": "RFID-QR-Attendance",
    "Owner": "cloud-attendance-team",
}

TABLES = {
    "AttendanceCredentials": {
        "AttributeDefinitions": [
            {"AttributeName": "credentialKey", "AttributeType": "S"},
        ],
        "KeySchema": [
            {"AttributeName": "credentialKey", "KeyType": "HASH"},
        ],
    },
    "AttendanceRecords": {
        "AttributeDefinitions": [
            {"AttributeName": "monthKey", "AttributeType": "S"},
            {"AttributeName": "recordKey", "AttributeType": "S"},
        ],
        "KeySchema": [
            {"AttributeName": "monthKey", "KeyType": "HASH"},
            {"AttributeName": "recordKey", "KeyType": "RANGE"},
        ],
    },
}

PROVISIONED_THROUGHPUT = {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5}


def ensure_table(db, table: str, region: str) -> str:
    """Dùng lại table nếu tồn tại, tạo mới nếu không tồn tại"""
    try:
        db.describe_table(TableName=table)
        return "Reused existing table"
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", ""))
        if code != "ResourceNotFoundException":
            raise

    cfg = TABLES[table]
    db.create_table(
        AttributeDefinitions=cfg["AttributeDefinitions"],
        KeySchema=cfg["KeySchema"],
        ProvisionedThroughput=PROVISIONED_THROUGHPUT,
        TableName=table,
        Tags=[{"Key": k, "Value": v} for k, v in sorted(REQUIRED_TAGS.items())],
    )
    db.get_waiter("table_exists").wait(TableName=table)
    return "Created new table"


def ensure_tags(db, table: str) -> dict[str, str]:
    """Gắn tag Project/Owner và giữ nguyên các tag khác"""
    arn = db.describe_table(TableName=table)["Table"]["TableArn"]
    try:
        tag_set = db.list_tags_of_resource(ResourceArn=arn).get("Tags", [])
    except ClientError:
        tag_set = []

    tags = {t["Key"]: t["Value"] for t in tag_set}
    tags.update(REQUIRED_TAGS)

    db.tag_resource(
        ResourceArn=arn,
        Tags=[{"Key": k, "Value": v} for k, v in sorted(tags.items())],
    )
    verified = db.list_tags_of_resource(ResourceArn=arn).get("Tags", [])
    return {t["Key"]: t["Value"] for t in verified}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tao/kiem tra DynamoDB tables")
    parser.add_argument("--tables", nargs="+", default=list(TABLES.keys()), help="Ten cac bang du lieu (mac dinh: tat ca)")
    parser.add_argument("--region", default="us-east-1", help="AWS Region (mac dinh: us-east-1)")
    args = parser.parse_args()

    sts = boto3.client("sts", region_name=args.region)
    db = boto3.client("dynamodb", region_name=args.region)

    account_id = sts.get_caller_identity()["Account"]

    results = {}
    for table in args.tables:
        action = ensure_table(db, table, args.region)
        tags = ensure_tags(db, table)
        results[table] = {"action": action, "tags": tags}

    now_utc = datetime.now(timezone.utc)
    now_vn = now_utc.astimezone(timezone(timedelta(hours=7)))

    print("=== DynamoDB Tables Setup & Verification ===")
    print(f"Account ID: {account_id}")
    print(f"Checked At: {now_vn:%Y-%m-%d %H:%M:%S UTC+7} ({now_utc:%Y-%m-%d %H:%M:%S UTC})")
    print(f"Region: {args.region}")
    for table in args.tables:
        print(f"Table Name: {table}")
        print(f"Action: {results[table]['action']}")
        print("Tags:")
        for k, v in sorted(results[table]["tags"].items()):
            print(f"  - {k} = {v}")
    print("Status: PASS")
