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
- [Minh chứng đã tạo S3 Bucket](s3_evidence.pdf)

# Hướng dẫn chạy `infra/setup_dynamodb.py` (W2-01)

## 1. Cách chạy

1. Cài đặt thư viện phụ thuộc:

```bash
pip install -r infra/requirements.txt
```

2. Chạy script tạo bảng (tạo cả hai bảng hoặc chỉ định bảng cụ thể):

```bash
python infra/setup_dynamodb.py --tables AttendanceCredentials AttendanceRecords --region us-east-1
```

3. (Tuỳ chọn) Nhập dữ liệu mẫu cho 5 nhân viên bằng script riêng:

```bash
python infra/seed_dynamodb.py --tables AttendanceCredentials AttendanceRecords --region us-east-1
```

Script `seed_dynamodb.py` sẽ ghi 5 item vào `AttendanceCredentials` và 5 bản ghi điểm danh vào `AttendanceRecords`. Nếu item đã tồn tại (trùng khóa chính) thì sẽ bị bỏ qua để tránh ghi đè dữ liệu thực.

Từ W2-03, các bản ghi mẫu mới dùng `recordKey = {credentialKey}#{YYYY-MM-DD}#{MORNING|AFTERNOON}` và `status = ON_TIME|LATE`. Script không xóa hoặc chuyển đổi các bản ghi mẫu cũ đã tạo trước khi đổi định dạng khóa. Nếu chạy lại trên cùng Learner Lab, bản ghi cũ vẫn còn và 5 bản ghi theo định dạng mới có thể được thêm vào; kiểm tra dữ liệu trước khi dùng bảng để thử chống trùng.

## 2. Thông tin bảng

- **AttendanceCredentials:** Partition key `credentialKey` (String)
- **AttendanceRecords:** Partition key `monthKey` (String), Sort key `recordKey` (String)
- **Region:** `us-east-1`
- **Throughput:** 5 RCU / 5 WCU (provisioned)
- **Tags:** `Project = RFID-QR-Attendance`, `Owner = cloud-attendance-team`

## 3. Minh chứng:
- [Minh chứng đã tạo các bảng AttendanceCredentials và AttendanceRecords trong DynamoDB](dynamodb_evidence.pdf)
