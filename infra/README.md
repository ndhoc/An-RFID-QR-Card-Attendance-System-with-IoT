# Hướng dẫn chạy `infra/setup_s3.py` (W1-04)

## 1. Cách chạy

1. Khởi chạy **AWS Academy Learner Lab**, vào mục **AWS Details → AWS CLI**, sao chép thông tin **AWS Credentials** (`aws_access_key_id`, `aws_secret_access_key`, `aws_session_token`) và cấu hình vào môi trường (Luu vào ~/.aws/credentials).
2. Cài đặt thư viện phụ thuộc:

```bash
pip install -r infra/requirements.txt
```

3. Chạy script:

```bash
python infra/setup_s3.py --bucket <ten-bucket> --region us-east-1
```

## 2. Thông tin bucket
- **Bucket Name:** `w1-attendance-reports-1210`
- **Region:** `us-east-1`
- **Thời điểm tạo** `2026-12-10 20:38:23 UTC+7` (`2026-12-10 13:38:23 UTC`)
- **Action:** `Created new bucket`
- **Block Public Access:** `BlockPublicAcls: True`, `IgnorePublicAcls: True`, `BlockPublicPolicy: True`, `RestrictPublicBuckets: True`
- **Tags:** `Project = RFID-QR-Attendance`, `Owner = cloud-attendance-team`

## 3. Minh chứng:
- [evidence.pdf](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/infra/w1-04-s3-bucket/infra/evidence.pdf)
