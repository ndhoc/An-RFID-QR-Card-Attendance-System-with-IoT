# Lambda chấm công (W2-03)

`attendance.py` nhận trực tiếp JSON từ AWS IoT Rule hoặc Lambda test event. Handler là `attendance.lambda_handler`.

## Triển khai trên Learner Lab

1. Tạo Lambda tên `rfid-qr-attendance-processor` ở `us-east-1`, runtime Python 3.12 và execution role là `LabRole` có sẵn.
2. Đưa nội dung `lambda/attendance.py` vào file `attendance.py` trong Lambda. Không cần đóng gói Boto3 vì Python runtime của Lambda đã có SDK này.
3. Đặt handler thành `attendance.lambda_handler`. Hai biến môi trường tùy chọn là `CREDENTIAL_TABLE=AttendanceCredentials` và `RECORDS_TABLE=AttendanceRecords`; nếu không đặt, code dùng chính hai tên bảng đó.
4. Role cần quyền `dynamodb:Scan` cho `AttendanceCredentials`, `dynamodb:PutItem` cho `AttendanceRecords`, và quyền ghi log CloudWatch để xem kết quả chạy.

## Kết quả xử lý

- Mã RFID được tìm qua `cardId`, mã QR qua `qrCode`; credential phải `active=true`.
- `scannedAt` bắt buộc là ISO 8601 UTC. Lambda đổi sang UTC+7 trước khi xác định ngày, tháng và ca.
- Ca sáng: 06:00 đến trước 11:00; ca chiều: 12:00 đến trước 17:00. Đúng 07:05 hoặc 13:05 là `ON_TIME`, sau mốc là `LATE`.
- Khóa ghi công là `{credentialKey}#{YYYY-MM-DD}#{shift}`. Ghi có điều kiện trả `DUPLICATE` nếu nhân viên đã check-in trong cùng ngày và ca.
- Payload thiếu/sai, mã không tồn tại, credential không hoạt động và thời điểm ngoài ca đều không ghi vào `AttendanceRecords`.

## Thông báo đi muộn (Issue #16)

Sau khi một bản ghi `LATE` được ghi mới thành công, Lambda gửi email dạng văn bản tiếng Việt qua SNS topic do `LATE_ALERT_TOPIC_ARN` chỉ định. Email có mã nhân viên, tên, phòng ban, ca, giờ vào theo Việt Nam, khóa bản ghi và thiết bị. Quét lại cùng nhân viên/ngày/ca trả `DUPLICATE` trước bước gửi SNS. Lượt `ON_TIME` không gửi thông báo.

Để bật tính năng trên Learner Lab, [tạo topic và subscription](../infra/README.md#thông-báo-đi-muộn-issue-16), xác nhận email, sau đó cập nhật mã Lambda và thêm biến môi trường `LATE_ALERT_TOPIC_ARN` bằng ARN topic thực tế. `LabRole` cần quyền `sns:Publish` tới topic đó. Thiếu biến môi trường sẽ làm lượt `LATE` báo lỗi trước khi ghi dữ liệu, tránh có bản ghi đi muộn mà hệ thống chưa được cấu hình gửi cảnh báo.

SNS email cần người nhận xác nhận subscription. SNS Standard cùng thao tác ghi DynamoDB không tạo thành một giao dịch: nếu SNS lỗi sau khi bản ghi đã lưu, lần quét lại sẽ trả `DUPLICATE` và không gửi bù. Theo dõi lỗi Lambda/CloudWatch và xử lý thủ công bản ghi gặp lỗi; để bảo đảm gửi lại tự động khi lỗi mạng, cần thêm hàng đợi thông báo và quy trình đối soát riêng.

## Test trực tiếp Lambda

Tạo test event đúng giờ sáng:

```json
{
  "eventId": "test-on-time-1",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-12-15T00:05:00Z"
}
```

Kết quả đầu tiên phải là `ON_TIME` với `recordKey=emp-001#2026-12-15#MORNING`. Chạy lại cùng test event phải trả `DUPLICATE`.

Để thử đi muộn chiều, đổi `eventId`, dùng `credentialType=QR`, `credentialId=https://attendance.local/qr/emp-001` và `scannedAt=2026-12-15T06:06:00Z`; kết quả phải là `LATE` với ca `AFTERNOON`. Đổi `credentialId` thành mã không tồn tại để thử `UNKNOWN_CREDENTIAL`; bỏ một trường bắt buộc để thử `INVALID_PAYLOAD`; dùng `scannedAt=2026-12-15T04:00:00Z` để thử `OUTSIDE_SHIFT`.

Các bản ghi mẫu cũ trong Learner Lab dùng `recordKey` có giờ/phút và chưa được chuyển đổi. Dùng ngày chưa có bản ghi cũ để thử chống trùng, hoặc xử lý dữ liệu cũ trước khi kiểm thử cùng ngày.

---

# Lambda xuất báo cáo CSV tháng (W2-05, Issue #14)

`monthly_report.py` đọc toàn bộ bản ghi của một tháng trong `AttendanceRecords` theo `monthKey`, tạo tệp CSV gồm đúng 7 cột (`employee_id,date,shift,check_in_time_vn,status,credential_type,device_id`) và lưu vào bucket S3 riêng tư tại đường dẫn `reports/YYYY-MM/attendance.csv`. Khi tháng không có dữ liệu, tệp CSV vẫn được tạo với hàng tiêu đề.

## Triển khai trên Learner Lab

1. Tạo Lambda tên `rfid-qr-monthly-report` ở `us-east-1`, runtime Python 3.12, execution role là `LabRole` có sẵn và đặt **Timeout = 15 giây**.
2. Đưa nội dung `lambda/monthly_report.py` vào file `monthly_report.py` trong Lambda và đặt handler thành `monthly_report.lambda_handler`.
3. Cấu hình biến môi trường:
   - `REPORT_BUCKET=<ten-bucket-bao-cao-rieng-tu>` (ví dụ `w1-attendance-test` hoặc `w1-attendance-reports-1210` tùy tài khoản Learner Lab đang chạy).
   - `RECORDS_TABLE=AttendanceRecords` (tùy chọn, mặc định là `AttendanceRecords`).
4. `LabRole` cần quyền `dynamodb:Query` trên `AttendanceRecords`, `s3:PutObject` trên bucket báo cáo và ghi log CloudWatch.

## Dữ liệu chuẩn bị và kết quả mong đợi (2 ca thử trên Learner Lab)

Để tránh lẫn với các bản ghi thử nghiệm cũ trong tháng `2026-12`, dùng kỳ **`2026-11`** cho ca tháng có dữ liệu và kỳ **`2026-01`** cho ca tháng rỗng. *(Có thể chạy thêm với `2026-12` nếu muốn xuất toàn bộ dữ liệu seed + lượt quét hiện có).*

### Ca thử 1 — Tháng có dữ liệu (`monthKey = "2026-11"`)

#### Bước 1: Tạo 2 bản ghi mẫu đầy đủ trường cho kỳ `2026-11`
Có thể gọi Lambda `rfid-qr-attendance-processor` (W2-03) với 2 test event sau (hoặc chạy trên CloudShell):

- Lượt 1 (RFID, ca sáng, đúng giờ — `07:05` giờ VN):
```json
{
  "eventId": "w2-05-rfid-1",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-11-17T00:05:00Z"
}
```

- Lượt 2 (QR, ca chiều, đi muộn — `13:10` giờ VN):
```json
{
  "eventId": "w2-05-qr-2",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "QR",
  "credentialId": "https://attendance.local/qr/emp-002",
  "scannedAt": "2026-11-17T06:10:00Z"
}
```

#### Bước 2: Chạy `rfid-qr-monthly-report`
Test event trên Lambda `rfid-qr-monthly-report`:

```json
{
  "monthKey": "2026-11"
}
```

- **Phản hồi Lambda mong đợi:**
```json
{
  "status": "OK",
  "monthKey": "2026-11",
  "bucket": "<REPORT_BUCKET>",
  "s3Key": "reports/2026-11/attendance.csv",
  "recordCount": 2
}
```

- **Nội dung `reports/2026-11/attendance.csv` mong đợi trên S3:**
```csv
employee_id,date,shift,check_in_time_vn,status,credential_type,device_id
emp-001,2026-11-17,MORNING,2026-11-17T07:05:00+07:00,ON_TIME,RFID,rfid-qr-attendance-reader-01
emp-002,2026-11-17,AFTERNOON,2026-11-17T13:10:00+07:00,LATE,QR,rfid-qr-attendance-reader-01
```

*(Lưu ý: Nếu chạy thêm với `{"monthKey": "2026-12"}` trên bảng chỉ mới có 5 bản ghi từ `infra/seed_dynamodb.py`, tệp `reports/2026-12/attendance.csv` sẽ có `recordCount = 5`, trong đó hai cột `credential_type` và `device_id` để trống đối với các bản ghi seed không có hai thuộc tính này:)*

```csv
employee_id,date,shift,check_in_time_vn,status,credential_type,device_id
emp-001,2026-12-10,MORNING,2026-12-10T07:05:00+07:00,ON_TIME,,
emp-001,2026-12-10,AFTERNOON,2026-12-10T13:06:00+07:00,LATE,,
emp-002,2026-12-10,MORNING,2026-12-10T07:12:00+07:00,LATE,,
emp-003,2026-12-10,MORNING,2026-12-10T06:55:00+07:00,ON_TIME,,
emp-004,2026-12-10,AFTERNOON,2026-12-10T13:00:00+07:00,ON_TIME,,
```

### Ca thử 2 — Tháng rỗng (`monthKey = "2026-01"`)

Test event trên Lambda `rfid-qr-monthly-report`:

```json
{
  "monthKey": "2026-01"
}
```

- **Phản hồi Lambda mong đợi:**
```json
{
  "status": "OK",
  "monthKey": "2026-01",
  "bucket": "<REPORT_BUCKET>",
  "s3Key": "reports/2026-01/attendance.csv",
  "recordCount": 0
}
```

- **Nội dung `reports/2026-01/attendance.csv` mong đợi trên S3 (chỉ có hàng tiêu đề):**
```csv
employee_id,date,shift,check_in_time_vn,status,credential_type,device_id
```

### Lệnh CloudShell để TV1 lấy kết quả từ DynamoDB và S3 gửi TV2 đối chiếu

Thay `<REPORT_BUCKET>` bằng tên bucket thực tế trên Learner Lab:

```bash
BUCKET="<REPORT_BUCKET>"

# 1. Kiểm tra dữ liệu nguồn trong DynamoDB cho hai tháng
aws dynamodb query --region us-east-1 --table-name AttendanceRecords --consistent-read \
  --key-condition-expression "monthKey = :m" \
  --expression-attribute-values '{":m":{"S":"2026-11"}}' --no-cli-pager

aws dynamodb query --region us-east-1 --table-name AttendanceRecords --consistent-read \
  --key-condition-expression "monthKey = :m" \
  --expression-attribute-values '{":m":{"S":"2026-01"}}' --no-cli-pager

# 2. Tải và in nội dung hai tệp CSV từ S3 để đối chiếu
aws s3 cp "s3://$BUCKET/reports/2026-11/attendance.csv" -
aws s3 cp "s3://$BUCKET/reports/2026-01/attendance.csv" -
```

# Minh chứng của thành viên 2:
[Minh chứng đã tạo Lambda Function attendance.py và monthly_report.py](evidence.pdf)

---

# Triển khai tự động `admin_api`, `monthly_report`, `admin/index.html` và API Gateway (W3-02, Issue #17)

Script [`lambda/setup_admin_api_monthly_report.py`](setup_admin_api_monthly_report.py) tự động đóng gói, cấu hình và cho phép chạy lại nhiều lần (idempotent) trên AWS Learner Lab:

1. Upload `admin/index.html` lên S3 bucket với key `admin/index.html` (`Content-Type: text/html; charset=utf-8`), khớp với key Lambda quản trị đọc.
2. Đóng gói ZIP in-memory và tạo/cập nhật hai hàm Lambda dùng `LabRole` (Python 3.12, timeout `15s`):
   - `rfid-qr-monthly-report` (`REPORT_BUCKET`, `RECORDS_TABLE=AttendanceRecords`)
   - `rfid-qr-admin-api` (`REPORT_BUCKET`, `ATTENDANCE_RECORDS_TABLE`, `ATTENDANCE_CREDENTIALS_TABLE`, `MONTHLY_REPORT_FUNCTION_NAME`)
3. Tạo hoặc dùng lại HTTP API Gateway `rfid-qr-attendance-admin-api` (bật CORS), tích hợp `AWS_PROXY` (`PayloadFormatVersion=2.0`), gắn 3 route (`GET /admin`, `GET /attendance`, `POST /reports/monthly`), stage `$default` (`AutoDeploy=True`) và cấp quyền `lambda:InvokeFunction` cho `apigateway.amazonaws.com`.
4. Cấu hình CORS trên bucket S3 cho phép `GET` từ origin của API Gateway vừa tạo hoặc dùng lại, để JavaScript xem trước CSV qua presigned URL. Script giữ các rule CORS khác và cập nhật rule `attendance-dashboard-csv-preview` khi endpoint thay đổi. Danh tính chạy script cần quyền `s3:GetBucketCORS` và `s3:PutBucketCORS`; bucket vẫn riêng tư, URL vẫn cần chữ ký hợp lệ.

## Tham số dòng lệnh

| Tham số | Bắt buộc | Mặc định | Mô tả |
| --- | --- | --- | --- |
| `--bucket` | Có | — | Tên S3 bucket báo cáo (cũng là nơi lưu `admin/index.html`) |
| `--region` | Không | `us-east-1` | AWS Region triển khai |
| `--role-name` | Không | `LabRole` | Tên IAM Role có sẵn trong Learner Lab |
| `--admin-function` | Không | `rfid-qr-admin-api` | Tên hàm Lambda API quản trị |
| `--monthly-function` | Không | `rfid-qr-monthly-report` | Tên hàm Lambda xuất báo cáo tháng |
| `--api-name` | Không | `rfid-qr-attendance-admin-api` | Tên HTTP API Gateway |

## Lệnh chạy

Chạy từ thư mục gốc của repository (thay `<ten-bucket-s3>` bằng bucket thực tế, ví dụ `w1-attendance-reports-1210`):

```bash
python lambda/setup_admin_api_monthly_report.py --bucket <ten-bucket-s3> --region us-east-1
```

Sau khi chạy xong và thấy `Status : PASS`, script sẽ in ra **Invoke URL** cùng 3 đường dẫn để kiểm tra trực tiếp trên trình duyệt / `curl`:
- Trang quản trị: `<Invoke URL>/admin`
- Tra cứu điểm danh: `<Invoke URL>/attendance?month=2026-12`
- Xuất báo cáo tháng (`POST`): `<Invoke URL>/reports/monthly` (body JSON `{"month": "2026-12"}`)

# Minh chứng của thành viên 2:
[Minh chứng đã tạo Lambda Function admin-api và triên khai thành công bằng script lambda/setup_admin_api_monthly_report.py](evidence.pdf)


## Bảo vệ API bằng Amazon Cognito và JWT Authorizer (W3-04)

1. **Tạo Cognito User Pool & App Client (trên AWS Console tại `us-east-1`):**
   - Tạo **User Pool** (cho phép đăng nhập bằng `Email`), bật **Managed login / Hosted UI domain** (`https://<domain-prefix>.auth.us-east-1.amazoncognito.com`).
   - Tạo **App Client** loại **Single-page application (SPA)** / Public client (**không tạo Client secret**).
   - Trong mục **Login pages** của App Client:
     - **Allowed callback URLs:** `<Invoke URL>/admin`
     - **Allowed sign-out URLs:** `<Invoke URL>/admin`
     - **Identity providers:** `Cognito user pool`
     - **OAuth 2.0 grant types:** `Authorization code grant` (dùng cùng PKCE trên trình duyệt)
     - **OpenID Connect scopes:** `OpenID`, `Email`, `Phone`
   - Tạo user quản trị trong User Pool (không lưu mật khẩu vào repository).

2. **Cập nhật thông số Cognito trong `admin/index.html`:**
   - Mở `admin/index.html` và kiểm tra các hằng số `COGNITO_DOMAIN`, `USER_POOL_ID`, `client_id`, `redirect_uri`, `LOGOUT_URI` khớp với User Pool và `<Invoke URL>/admin` của phiên Lab hiện tại.

3. **Triển khai lại kèm JWT Authorizer & CORS `Authorization`:**

```powershell
.\.venv\Scripts\python.exe lambda/setup_admin_api_monthly_report.py `
  --bucket <ten-bucket-s3> `
  --region us-east-1 `
  --cognito-issuer "https://cognito-idp.us-east-1.amazonaws.com/<User-Pool-ID>" `
  --cognito-audience "<App-Client-ID>"
```

- Script sẽ tự động tạo/cập nhật **JWT Authorizer** (`IdentitySource = $request.header.Authorization`), bật header `Authorization` trong CORS, gắn Authorizer cho **`GET /attendance`** và **`POST /reports/monthly`**, đồng thời giữ **`GET /admin`** công khai để trình duyệt tải giao diện và nút **Đăng nhập**.
- Khi chạy lại script ở các lần sau mà không truyền `--cognito-issuer` / `--cognito-audience`, script sẽ **giữ nguyên** JWT Authorizer và cấu hình bảo vệ route đang có trên API Gateway.

4. **Kiểm thử sau khi bật bảo vệ:**

```powershell
$apiBase = "<Invoke URL>"
# 1. Trang /admin mở công khai (200)
Invoke-WebRequest "$apiBase/admin"
# 2. Gọi API chưa có token bị chặn (401 Unauthorized)
Invoke-RestMethod "$apiBase/attendance?month=2026-12"
# 3. Gọi API kèm JWT token lấy sau khi đăng nhập Cognito trên /admin (200)
$headers = @{ Authorization = "Bearer <ID_OR_ACCESS_TOKEN>" }
Invoke-RestMethod "$apiBase/attendance?month=2026-12" -Headers $headers
Invoke-RestMethod "$apiBase/reports/monthly" -Method Post -Headers $headers -ContentType "application/json" -Body '{"month":"2026-12"}'
```

Kiểm tra trang `/admin` mở qua HTTPS, đăng nhập Cognito thành công, số bản ghi API khớp `AttendanceRecords` cùng tháng, phản hồi xuất báo cáo có `recordCount` khớp và tải được CSV từ URL trả về. Mỗi lần xuất sẽ ghi đè đối tượng `reports/YYYY-MM/attendance.csv` của tháng đó. URL tải có hiệu lực 300 giây.

Đặc tả route, phản hồi và mã lỗi nằm trong [tài liệu API](../docs/api.md). Minh chứng kiểm thử của TV1, TV2 nằm trong [evidence/week-3](../docs/evidence/week-3/). Minh chứng của triển khai TV2 nằm trong [evidence.pdf](evidence.pdf)