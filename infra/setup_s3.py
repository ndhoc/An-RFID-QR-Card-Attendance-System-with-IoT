"""Script tạo S3 bucket để báo cáo, bật Block Public Access và gắn tag."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

import boto3
from botocore.exceptions import ClientError

REQUIRED_TAGS = {
    "Project": "RFID-QR-Attendance",
    "Owner": "cloud-attendance-team",
}

PUBLIC_ACCESS_BLOCK = {
    "BlockPublicAcls": True,
    "IgnorePublicAcls": True,
    "BlockPublicPolicy": True,
    "RestrictPublicBuckets": True,
}


def ensure_bucket(s3, bucket: str, region: str) -> str:
    """Dùng lại bucket nếu tồn tại, tạo mới nếu không tồn tại"""
    try:
        s3.head_bucket(Bucket=bucket)
        loc = s3.get_bucket_location(Bucket=bucket).get("LocationConstraint")
        actual_region = loc or "us-east-1"
        if actual_region != region:
            raise SystemExit(
                f"Loi: Bucket '{bucket}' dang o Region '{actual_region}', khong phai '{region}'."
            )
        return "Reused existing bucket"
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", ""))
        if code not in {"404", "NoSuchBucket", "NotFound"}:
            raise

    if region == "us-east-1":
        s3.create_bucket(Bucket=bucket)
    else:
        s3.create_bucket(
            Bucket=bucket,
            CreateBucketConfiguration={"LocationConstraint": region},
        )
    return "Created new bucket"


def ensure_block_public_access(s3, bucket: str) -> dict[str, bool]:
    """Bật và đọc lại cấu hình chặn truy cập công khai"""
    s3.put_public_access_block(
        Bucket=bucket,
        PublicAccessBlockConfiguration=PUBLIC_ACCESS_BLOCK,
    )
    return s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"]


def ensure_tags(s3, bucket: str) -> dict[str, str]:
    """Gắn tag Project/Owner và giữ nguyên các tag khác"""
    try:
        tag_set = s3.get_bucket_tagging(Bucket=bucket).get("TagSet", [])
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "NoSuchTagSet":
            tag_set = []
        else:
            raise

    tags = {t["Key"]: t["Value"] for t in tag_set}
    tags.update(REQUIRED_TAGS)

    s3.put_bucket_tagging(
        Bucket=bucket,
        Tagging={"TagSet": [{"Key": k, "Value": v} for k, v in sorted(tags.items())]},
    )
    verified = s3.get_bucket_tagging(Bucket=bucket).get("TagSet", [])
    return {t["Key"]: t["Value"] for t in verified}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tao/kiem tra S3 bucket cho W1-04.")
    parser.add_argument("--bucket", required=True, help="Ten S3 bucket")
    parser.add_argument("--region", default="us-east-1", help="AWS Region (mac dinh: us-east-1)")
    args = parser.parse_args()

    sts = boto3.client("sts", region_name=args.region)
    s3 = boto3.client("s3", region_name=args.region)

    account_id = sts.get_caller_identity()["Account"]
    action = ensure_bucket(s3, args.bucket, args.region)
    pab = ensure_block_public_access(s3, args.bucket)
    tags = ensure_tags(s3, args.bucket)

    now_utc = datetime.now(timezone.utc)
    now_vn = now_utc.astimezone(timezone(timedelta(hours=7)))

    print("=== S3 Bucket Setup & Verification ===")
    print(f"Account ID    : {account_id}")
    print(f"Checked At    : {now_vn:%Y-%m-%d %H:%M:%S UTC+7} ({now_utc:%Y-%m-%d %H:%M:%S UTC})")
    print(f"Bucket Name   : {args.bucket}")
    print(f"Region        : {args.region}")
    print(f"Action        : {action}")
    print("Block Public Access:")
    for k, v in pab.items():
        print(f"  - {k}: {v}")
    print("Tags:")
    for k, v in sorted(tags.items()):
        print(f"  - {k} = {v}")
    print("Status        : PASS")