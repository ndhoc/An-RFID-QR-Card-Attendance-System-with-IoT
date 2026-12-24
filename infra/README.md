# Hướng dẫn chạy `infra/setup_s3.py` (W1-04)

## Cognito và scope cho API quản trị (W3-04, Issue #19)

Làm theo [hướng dẫn Cognito TV1 từng bước](../docs/cognito-tv1-setup.md) để tạo User Pool, public App Client, managed login, user quản trị và resource server `attendance-api`. Bật hai custom scope `attendance-api/attendance.read`, `attendance-api/reports.write` cho App Client trước khi triển khai frontend mới.

Script `lambda/setup_admin_api_monthly_report.py` tự gắn scope read cho `GET /attendance`, scope write cho `POST /reports/monthly`, giữ `GET /admin` công khai. Các lần triển khai lại sẽ sửa scope thiếu/sai/thừa và dùng lại JWT authorizer hiện có; nếu chưa có authorizer, phải truyền cả `--cognito-issuer` và `--cognito-audience`. Lệnh triển khai đầy đủ và ma trận kiểm thử 401/403 nằm trong hướng dẫn trên.

## Thông báo đi muộn (Issue #16)

Trong AWS Academy Learner Lab đang chạy, cấu hình AWS credentials cho CloudShell hoặc máy local như phần hướng dẫn bên dưới. Từ thư mục gốc repo, chạy:

```bash
python infra/setup_late_alerts.py --email <email-quan-tri> --region us-east-1
```

Script tạo (hoặc dùng lại) topic `rfid-qr-attendance-late-alerts` và email subscription; chạy lại không tạo subscription trùng. Mở email của AWS SNS và chọn **Confirm subscription**. Trong SNS console, trạng thái subscription phải là **Confirmed**. Sao chép `Topic ARN` do script in ra.

Trong Lambda console, mở `rfid-qr-attendance-processor` ở `us-east-1`, cập nhật file `attendance.py` từ repo và bấm **Deploy**. Tại **Configuration → Environment variables**, thêm `LATE_ALERT_TOPIC_ARN=<Topic ARN>`; giữ các biến đang có. Kiểm tra execution role `LabRole` có `sns:Publish` cho topic. Sau đó quét một thẻ của nhân viên chưa có bản ghi trong ca hiện tại vào thời điểm đi muộn; email sẽ chứa `recordKey` của bản ghi mới. Quét lại cùng ca phải trả `DUPLICATE`, không có email thứ hai. Lưu ảnh topic, subscription đã Confirmed và email mẫu (che địa chỉ cá nhân nếu chia sẻ công khai) trong `docs/evidence/week-3/`.

Không ghi thời gian quét giả lập vào dữ liệu vận hành. Reader dùng thời gian thực; chờ đúng khung ca sáng (sau 07:05, trước 11:00) hoặc chiều (sau 13:05, trước 17:00) theo giờ Việt Nam để nghiệm thu luồng thật.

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
- [Minh chứng đã thiết lập S3 Bucket và tạo các bảng AttendanceCredentials và AttendanceRecords trong DynamoDB](evidence.pdf)

# Chuyển sự kiện MQTT tới Lambda (W2-04, Issue #13)

Rule `attendance_scans_to_lambda` ở `us-east-1` dùng SQL phiên bản `2016-03-23`.
Câu lệnh `SELECT * FROM 'attendance/scans'` chuyển toàn bộ payload của reader đến
Lambda `rfid-qr-attendance-processor`. Lambda kiểm tra ca và ghi vào `AttendanceRecords`.

## Tạo rule trong Learner Lab mới

Nếu rule đã **Active**, chuyển đến phần kiểm tra. Khi triển khai mới, tạo hai bảng,
nạp dữ liệu nhân viên và [triển khai Lambda với LabRole](../lambda/README.md) trước.
Quyền cho IoT Core gọi Lambda được cấp trực tiếp trên function, không cần tạo IAM role mới.

Chạy khối Bash sau trong CloudShell từ thư mục gốc của repo. Lệnh `sed` thay
`<ACCOUNT_ID>` trong [mẫu JSON](iot-rule.json) bằng ID tài khoản lab hiện tại khi gửi cho AWS.

```bash
(
  set -eu
  region=us-east-1
  rule=attendance_scans_to_lambda
  account=$(aws sts get-caller-identity --query Account --output text)
  rule_arn="arn:aws:iot:$region:$account:rule/$rule"
  payload=$(sed "s/<ACCOUNT_ID>/$account/g" infra/iot-rule.json)

  aws lambda add-permission --region "$region" \
    --function-name rfid-qr-attendance-processor --statement-id "$rule" \
    --principal iot.amazonaws.com --action lambda:InvokeFunction \
    --source-arn "$rule_arn" --source-account "$account"

  aws iot create-topic-rule --region "$region" --rule-name "$rule" \
    --topic-rule-payload "$payload"
  aws iot tag-resource --region "$region" --resource-arn "$rule_arn" \
    --tags Key=Project,Value=RFID-QR-Attendance Key=Owner,Value=cloud-attendance-team
)
```

## Kiểm tra luồng chấm công

1. Trong **IoT Core → Message routing → Rules**, kiểm tra trạng thái **Active**, topic và Lambda đích.
   Trong **Lambda → Configuration → Permissions**, kiểm tra quyền `lambda:InvokeFunction`
   của `iot.amazonaws.com` có `AWS:SourceArn` trỏ đúng rule trên.
2. Chạy [reader](../reader/README.md) với mã còn hiệu lực trong ca sáng (06:00 đến trước 11:00)
   hoặc ca chiều (12:00 đến trước 17:00) theo giờ Việt Nam. Chọn nhân viên chưa chấm công
   trong ca đó. Ghi lại `eventId` và giờ gửi thực tế.
3. Trong CloudWatch, mở `/aws/lambda/rfid-qr-attendance-processor` theo giờ gửi.
   Kiểm tra các dòng `START`, `END`, `REPORT` có cùng `RequestId`. Log mặc định không có `eventId`.
4. Tra bản ghi trong CloudShell và đối chiếu `eventId` với reader. Thay tháng, nhân viên,
   ngày và ca trong lệnh dưới đây nếu kiểm tra lượt quét mới.

```bash
aws dynamodb get-item --region us-east-1 --table-name AttendanceRecords --consistent-read \
  --key '{"monthKey":{"S":"2026-12"},"recordKey":{"S":"emp-002#2026-12-15#MORNING"}}' \
  --query 'Item.{eventId:eventId.S,deviceId:deviceId.S,recordKey:recordKey.S,checkIn:checkIn.S,status:status.S}' \
  --output json --no-cli-pager
```

## Minh chứng ngày 15/12/2026

Lượt thử gửi vào buổi tối dùng thời gian quét giả lập 07:00 UTC+7. DynamoDB trả về
`ON_TIME` cho ca sáng của `emp-002`, với `eventId` khớp reader là
`f116d674-b7ae-43f8-81b7-39494b06b7ed`. Reader hiện dùng thời gian thực.

- [Rule và SQL](../docs/evidence/week-2/iot-rule.png), [action Lambda](../docs/evidence/week-2/iot-rule-action.png) và [quyền gọi](../docs/evidence/week-2/iot-rule-permission.png)
- [Log CloudWatch](../docs/evidence/week-2/iot-rule-cloudwatch-logs.png) và [bản ghi DynamoDB](../docs/evidence/week-2/iot-rule-dynamodb-record.png)

## Triển khai API quản trị và báo cáo tháng (W3-02, Issue #17)

Chạy từ thư mục gốc của repo trong phiên AWS Academy Learner Lab đang hoạt động. Cần có Python 3.12 với `boto3`, AWS credentials của phiên Lab, `LabRole`, hai bảng DynamoDB `AttendanceRecords` và `AttendanceCredentials`, cùng một S3 bucket riêng tư trong `us-east-1`. Kiểm tra tên bucket thuộc tài khoản Lab hiện tại trước khi chạy. Ví dụ dưới đây dùng bucket `rfid-qr-attendance-reports` của lần triển khai TV1. Tên bucket trong phần W1-04 ở trên thuộc một lần triển khai khác.

Từ W3-04, lệnh dưới đây dùng để triển khai lại khi đã có JWT authorizer. Lần đầu bật Cognito phải truyền thêm issuer/audience theo [hướng dẫn TV1](../docs/cognito-tv1-setup.md#5-cập-nhật-frontend-và-triển-khai).

```powershell
.\.venv\Scripts\python.exe lambda/setup_admin_api_monthly_report.py --bucket rfid-qr-attendance-reports --region us-east-1
```

Nếu chưa có môi trường `.venv`, cài `boto3` rồi dùng `python` thay cho đường dẫn Python ở trên. Các tùy chọn `--role-name`, `--admin-function`, `--monthly-function` và `--api-name` cho phép đổi tên tài nguyên. Giá trị mặc định lần lượt là `LabRole`, `rfid-qr-admin-api`, `rfid-qr-monthly-report` và `rfid-qr-attendance-admin-api`.

Script upload `admin/index.html` lên S3, tạo hoặc cập nhật hai Lambda, tạo hoặc dùng lại HTTP API Gateway, cấu hình stage `$default` tự triển khai và cấp quyền API Gateway gọi Lambda quản trị. Hai Lambda dùng `LabRole`. Lambda quản trị đọc `AttendanceRecords` và gọi Lambda báo cáo tháng. Lambda báo cáo tháng tạo `reports/YYYY-MM/attendance.csv` trong bucket đã chọn. Chạy lại script sẽ cập nhật các Lambda và dùng lại API có cùng tên.

HTML được lưu với key `admin/index.html`, khớp với Lambda quản trị. Script cũng cấu hình CORS trên bucket S3 cho phép `GET` từ origin của API Gateway để xem trước CSV qua presigned URL, giữ các rule CORS khác đã có. Danh tính chạy script cần thêm quyền `s3:GetBucketCORS` và `s3:PutBucketCORS`. CORS của API Gateway không thay thế cấu hình này trên S3.

Khi script in `Status : PASS`, lấy `Invoke URL` từ đầu ra để kiểm thử. Không cần thêm tên stage vào URL.

```powershell
$apiBase = "<Invoke URL>"
Invoke-WebRequest "$apiBase/admin"
$headers = @{ Authorization = "Bearer <ACCESS_TOKEN-du-hai-scope>" }
Invoke-RestMethod "$apiBase/attendance?month=2026-12" -Headers $headers
Invoke-RestMethod "$apiBase/reports/monthly" -Method Post -Headers $headers -ContentType "application/json" -Body '{"month":"2026-12"}'
```

Kiểm tra trang `/admin` mở qua HTTPS, số bản ghi API khớp `AttendanceRecords` cùng tháng, phản hồi xuất báo cáo có `recordCount` khớp và tải được CSV từ URL trả về. Mỗi lần xuất sẽ ghi đè đối tượng `reports/YYYY-MM/attendance.csv` của tháng đó. URL tải có hiệu lực 300 giây. Từ W3-04, cả hai API dữ liệu yêu cầu access token và scope tương ứng; kiểm thử thêm thiếu token trả 401 và token hợp lệ thiếu scope trả 403.

Đặc tả route, phản hồi và mã lỗi nằm trong [tài liệu API](../docs/api.md). Minh chứng kiểm thử của TV1 nằm trong [evidence/week-3](../docs/evidence/week-3/).
