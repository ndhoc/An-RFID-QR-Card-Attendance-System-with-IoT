# Triển khai và triển khai lại trên AWS Academy Learner Lab (W3-06, Issue #21)

Hướng dẫn dùng PowerShell trên Windows và Python 3.12 từ thư mục gốc repo. Các script Python dùng Boto3, không bắt buộc cài AWS CLI. Thứ tự: credentials → S3/DynamoDB → SNS → Lambda chấm công → IoT Core → HTTP API/Cognito → API quản trị → reader và CSV.

Luồng chấm công: reader → MQTT `attendance/scans` → IoT Rule → Lambda → DynamoDB; lượt `LATE` mới gửi email SNS. Luồng quản trị: trình duyệt → Cognito → API Gateway JWT authorizer → Lambda → DynamoDB/S3. HTML được Lambda đọc từ S3 riêng tư và trả qua `/admin`; không cần S3 website hosting hoặc CloudFront.

## 1. Chuẩn bị Lab, Python và credentials

1. Start Lab, mở AWS Console khi Lab sẵn sàng, chọn **N. Virginia (`us-east-1`)**.
2. Máy cần Python 3.12. Nếu chưa có môi trường ảo:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r infra/requirements.txt -r reader/requirements.txt
```

Nếu đang dùng venv do `uv` tạo và không có pip:

```powershell
uv pip install --python .venv/Scripts/python.exe -r infra/requirements.txt -r reader/requirements.txt
```

3. Trong AWS Details → AWS CLI, lấy credentials của phiên hiện tại, lưu tại `.aws/credentials` trong project, profile `[default]`. File chứa ba trường `aws_access_key_id`, `aws_secret_access_key`, `aws_session_token`; không đưa giá trị thật vào repository.
4. Chỉ định đường dẫn cho terminal hiện tại và kiểm tra tài khoản:

```powershell
$env:AWS_SHARED_CREDENTIALS_FILE = Join-Path $PWD '.aws\credentials'
python -c "import boto3; r=boto3.client('sts',region_name='us-east-1').get_caller_identity(); print('Account:',r['Account'])"
```

Nếu dùng profile khác, đặt `$env:AWS_PROFILE` đúng tên. Credentials từ biến môi trường có thể được ưu tiên hơn file; khi bị `ExpiredToken`, kiểm tra nguồn đang dùng và cập nhật cả ba giá trị. Không in secret key hoặc session token để chẩn đoán.

End Lab/hết phiên rồi Start Lab cùng Lab thường giữ tài nguyên và ID. Khi chỉ mở lại phiên, cập nhật credentials nếu cần và đăng nhập admin lại; không cần tạo lại Cognito. Reset Lab hoặc chuyển tài khoản thì phải triển khai lại và cập nhật các ID mới.

## 2. Chọn tên tài nguyên và kiểm tra LabRole

Ghi lại các giá trị trước khi triển khai. Tên bucket S3 phải duy nhất toàn cục, dùng bucket thuộc đúng tài khoản Lab hiện tại.

| Thành phần | Tên/cấu hình mặc định |
| --- | --- |
| Region | `us-east-1` |
| Execution role của ba Lambda | `LabRole` có sẵn trong Lab |
| DynamoDB thẻ/nhân viên | `AttendanceCredentials`, partition key `credentialKey` (String) |
| DynamoDB chấm công | `AttendanceRecords`, partition key `monthKey` (String), sort key `recordKey` (String) |
| S3 | `<bucket-bao-cao-cua-ban>`, riêng tư |
| SNS Standard topic | `rfid-qr-attendance-late-alerts` |
| Lambda chấm công | `rfid-qr-attendance-processor` |
| Lambda quản trị | `rfid-qr-admin-api` |
| Lambda báo cáo | `rfid-qr-monthly-report` |
| IoT Thing và MQTT client ID | `rfid-qr-attendance-reader-01` |
| IoT Rule | `attendance_scans_to_lambda` |
| MQTT topic | `attendance/scans` |
| HTTP API | `rfid-qr-attendance-admin-api`, stage `$default`, auto-deploy |
| Cognito public App Client | `rfid-qr-admin` |
| Cognito resource server | `attendance-api` |
| JWT authorizer | `cognito-jwt-authorizer` |
| Tags của các script setup | `Project=RFID-QR-Attendance`, `Owner=cloud-attendance-team` |

Trong IAM → Roles → LabRole, kiểm tra role có thể được Lambda sử dụng. Không tạo role mới thay LabRole trong môi trường bị giới hạn IAM. Các quyền cần cho luồng chạy:

| Thành phần | Quyền cần có trên tài nguyên tương ứng |
| --- | --- |
| Lambda chấm công | DynamoDB `Scan` bảng credentials, `PutItem` bảng records; SNS `Publish` topic cảnh báo; CloudWatch Logs |
| Lambda quản trị | S3 `GetObject` cho HTML/CSV, DynamoDB `Query` bảng records, Lambda `InvokeFunction` hàm báo cáo; CloudWatch Logs |
| Lambda báo cáo | DynamoDB `Query` bảng records, S3 `PutObject` CSV; CloudWatch Logs |
| Danh tính chạy setup | Tạo/đọc/cập nhật tài nguyên theo script; `iam:PassRole` cho LabRole; S3 `GetBucketCORS`/`PutBucketCORS` |

Nếu bị AccessDenied, xác định action/resource từ lỗi và đối chiếu quyền Lab. Policy của thiết bị IoT và quyền để IoT/API Gateway gọi Lambda được cấu hình riêng ở các bước sau.

## 3. Tạo S3 và DynamoDB

Thay tên bucket rồi chạy:

```powershell
$reportBucket = '<bucket-bao-cao-cua-ban>'
python infra/setup_s3.py --bucket $reportBucket --region us-east-1
python infra/setup_dynamodb.py --tables AttendanceCredentials AttendanceRecords --region us-east-1
```

S3 phải bật đủ bốn cờ Block Public Access; không mở public bucket để phục vụ dashboard. Hai bảng DynamoDB dùng provisioned throughput 5 RCU/5 WCU theo script.

Với Lab mới, có thể chỉ nạp danh sách nhân viên để reader có thẻ kiểm thử:

```powershell
python infra/seed_dynamodb.py --tables AttendanceCredentials --region us-east-1
```

Muốn nạp cả dữ liệu chấm công mẫu, truyền thêm `AttendanceRecords`. Script bỏ qua item đã có cùng khóa; không xóa/chuyển đổi dữ liệu cũ. Bản ghi mẫu mới dùng ca `MORNING`/`AFTERNOON`; dữ liệu lịch sử có thể còn khóa chứa giờ và trạng thái `Present`/`Late`/`Absent`. Không chạy seed chỉ để ép tổng số bản ghi khớp ảnh minh chứng.

Thẻ mẫu đang active của `emp-001`: RFID `RFID-12345678`, QR `https://attendance.local/qr/emp-001`. `emp-005` trong seed bị vô hiệu hóa.

## 4. Tạo SNS và xác nhận email

<a id="thông-báo-đi-muộn-issue-16"></a>

```powershell
python infra/setup_late_alerts.py --email '<email-ban-kiem-soat>' --region us-east-1
```

Script tạo/dùng lại topic `rfid-qr-attendance-late-alerts` và email subscription; chạy lại với cùng email không tạo trùng. Mở email AWS SNS, chọn **Confirm subscription**; kiểm tra subscription đã Confirmed. Ghi lại Topic ARN để đặt `LATE_ALERT_TOPIC_ARN` ở Lambda chấm công.

Email được gửi cho lượt `LATE` mới sau khi ghi DynamoDB thành công. Từ W3-07, hai nhánh `UNKNOWN_CREDENTIAL` và `INACTIVE_CREDENTIAL` cũng gửi cảnh báo qua cùng topic, kết thúc trước bước ghi công. `ON_TIME`, `DUPLICATE`, `OUTSIDE_SHIFT`, `INVALID_PAYLOAD` và `AMBIGUOUS_CREDENTIAL` không gửi email. Lambda báo cáo tháng hiện tạo CSV, không publish SNS báo cáo. Không cấu hình thêm biến SNS cho `monthly_report.py` khi code chưa đọc biến đó.

## 5. Tạo hoặc cập nhật Lambda chấm công

1. Lambda Console → Create function → Author from scratch; tên `rfid-qr-attendance-processor`, Python 3.12, execution role **Use an existing role → LabRole**. Nếu đã có, mở hàm hiện có.
2. Trong Code, tạo/mở module `attendance.py`, dán toàn bộ [lambda/attendance.py](../lambda/attendance.py), rồi **Deploy**.
3. Runtime settings → Handler: **`attendance.lambda_handler`**. Đặt timeout 15 giây.
4. Configuration → Environment variables: thêm `LATE_ALERT_TOPIC_ARN` bằng Topic ARN bước 4; giữ các biến hiện có. Hai tên bảng có thể dùng mặc định trong code hoặc đặt rõ như bảng biến bên dưới.
5. Kiểm tra role có quyền ghi CloudWatch; log group mặc định `/aws/lambda/rfid-qr-attendance-processor`. Với log JSON của Lambda, giữ mức application INFO để xem lượt bắt đầu/thành công.

Khi chỉ cập nhật code của hàm đã tồn tại, có thể dùng lệnh sau. Lệnh không thay role, biến môi trường hoặc cấu hình Cognito:

```powershell
python -c "import boto3,io,zipfile; b=io.BytesIO(); z=zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED); z.write('lambda/attendance.py','attendance.py'); z.close(); c=boto3.client('lambda',region_name='us-east-1'); c.update_function_code(FunctionName='rfid-qr-attendance-processor',ZipFile=b.getvalue()); c.get_waiter('function_updated_v2').wait(FunctionName='rfid-qr-attendance-processor'); print('PASS: attendance code updated')"
```

### Biến môi trường mà code hiện đọc

| Lambda | Biến | Giá trị/mặc định |
| --- | --- | --- |
| attendance | `CREDENTIAL_TABLE` | `AttendanceCredentials` |
| attendance | `RECORDS_TABLE` | `AttendanceRecords` |
| attendance | `LATE_ALERT_TOPIC_ARN` | ARN topic bước 4; dùng cho LATE và cảnh báo thẻ UNKNOWN_CREDENTIAL/INACTIVE_CREDENTIAL |
| admin_api | `REPORT_BUCKET` | Bucket riêng tư bước 3 |
| admin_api | `ATTENDANCE_RECORDS_TABLE` | `AttendanceRecords` |
| admin_api | `ATTENDANCE_CREDENTIALS_TABLE` | `AttendanceCredentials` |
| admin_api | `MONTHLY_REPORT_FUNCTION_NAME` | `rfid-qr-monthly-report` |
| monthly_report | `REPORT_BUCKET` | Bucket riêng tư bước 3 |
| monthly_report | `RECORDS_TABLE` | `AttendanceRecords` |

**Ngày lễ:** mã nguồn hiện không đọc biến ngày lễ, không có holiday table hoặc dịch vụ lịch nghỉ. Việc chấm công hiện dựa vào giờ ca mỗi ngày, chưa loại ngày lễ/cuối tuần. Không có biến `HOLIDAY_*` cần đặt trong phiên bản này; yêu cầu cấu hình ngày lễ chỉ áp dụng khi chức năng tương ứng được triển khai.

## 6. Cấu hình IoT Thing, certificate, policy và rule

### 6.1. Thiết bị và quyền gửi MQTT

1. IoT Core → All devices/Manage → Things → Create single thing: `rfid-qr-attendance-reader-01`.
2. Tạo certificate, kích hoạt **Active**, tải device certificate và private key; tải **Amazon Root CA 1** theo liên kết AWS. Gắn certificate vào Thing.
3. Lưu các file vào `reader/certs/`. Không commit certificate/private key; dùng đường dẫn thực tế khi chạy reader.
4. IoT Core → Security → Policies → Create policy, tên gợi ý `rfid-qr-attendance-reader-policy`. Dùng JSON dưới đây, thay `<ACCOUNT_ID>` bằng STS account ở bước 1:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "iot:Connect",
      "Resource": "arn:aws:iot:us-east-1:<ACCOUNT_ID>:client/rfid-qr-attendance-reader-01"
    },
    {
      "Effect": "Allow",
      "Action": "iot:Publish",
      "Resource": "arn:aws:iot:us-east-1:<ACCOUNT_ID>:topic/attendance/scans"
    }
  ]
}
```

5. Gắn policy vào **certificate**, không chỉ tạo policy. Thing, certificate Active và policy phải thuộc cùng Lab/region. Reader chỉ publish; không cần quyền Subscribe/Receive cho chương trình hiện tại. MQTT test client trong Console dùng danh tính AWS Console riêng.
6. Lấy Data-ATS endpoint, không thêm `https://`:

```powershell
$iotEndpoint = python -c "import boto3; print(boto3.client('iot',region_name='us-east-1').describe_endpoint(endpointType='iot:Data-ATS')['endpointAddress'])"
```

### 6.2. IoT Rule gọi Lambda

Trong IoT Core → Message routing → Rules, tạo rule `attendance_scans_to_lambda` với SQL version `2016-03-23`:

```sql
SELECT * FROM 'attendance/scans'
```

Thêm action Lambda, chọn `rfid-qr-attendance-processor` cùng region, lưu rule ở trạng thái Active. Payload tương ứng nằm trong [iot-rule.json](iot-rule.json); nếu dùng mẫu JSON này qua SDK/CLI, phải thay `<ACCOUNT_ID>` trước khi gửi.

Trong Lambda → Configuration → Permissions → Resource-based policy, kiểm tra `iot.amazonaws.com` được `lambda:InvokeFunction`, điều kiện SourceArn đúng rule và SourceAccount đúng Lab. Nếu Console chưa tạo quyền, chạy một lần:

```powershell
python -c "import boto3; a=boto3.client('sts').get_caller_identity()['Account']; boto3.client('lambda',region_name='us-east-1').add_permission(FunctionName='rfid-qr-attendance-processor',StatementId='attendance_scans_to_lambda',Principal='iot.amazonaws.com',Action='lambda:InvokeFunction',SourceArn=f'arn:aws:iot:us-east-1:{a}:rule/attendance_scans_to_lambda',SourceAccount=a); print('PASS: IoT invoke permission added')"
```

Nếu `ResourceConflictException`, statement ID đã tồn tại: kiểm tra policy hiện có có đúng rule/account, không chạy lặp lệnh hoặc xóa quyền đang dùng. Chạy lại hệ thống trong cùng Lab thì dùng lại Thing, certificate và rule đã đúng cấu hình.

## 7. Tạo HTTP API rỗng và cấu hình Cognito

Để tránh vòng phụ thuộc callback/API URL, với Lab mới tạo trước **HTTP API rỗng** tên `rfid-qr-attendance-admin-api` trong API Gateway Console, stage `$default`, auto-deploy. Chưa cần thêm route/integration. Lấy **Invoke URL**, đặt `ADMIN_URL=<Invoke URL>/admin`, không thêm stage hay dấu `/` cuối. Nếu API đã có, dùng lại đúng tên/URL.

Thực hiện [hướng dẫn Cognito từng bước](../docs/cognito-tv1-setup.md). Cấu hình cần có:

1. User Pool đăng nhập bằng email, **tắt self-service sign-up**.
2. Public App Client **Single-page application**, tên `rfid-qr-admin`, **không có client secret**.
3. Cognito domain cho managed login; nếu Console tạo domain/branding mặc định thì dùng lại.
4. Resource server identifier `attendance-api`, scope name `attendance.read` và `reports.write`.
5. Trong App Client → Login pages: provider Cognito user pool, chỉ Authorization code grant; OIDC scopes `openid`, `email`; bật cả hai custom scope.
6. Callback URL và sign-out URL cùng là `ADMIN_URL`. Postman chỉ thêm vào callback danh sách URL khớp với helper đang hiển thị: `/v1/callback` hoặc `/v1/browser-callback` trên `https://oauth.pstmn.io`; không thay callback dashboard.
7. Users → Create user: email quản trị bạn kiểm soát, mật khẩu nhập riêng trong Console. Lần đầu có thể yêu cầu đổi mật khẩu tạm. Không lưu mật khẩu hoặc token thật vào source/tài liệu.

Ghi lại User Pool ID, Client ID, Cognito domain và ADMIN_URL của **Lab hiện tại**. Domain đăng nhập có dạng `https://<prefix>.auth.us-east-1.amazoncognito.com`; issuer của authorizer khác domain này, có dạng `https://cognito-idp.us-east-1.amazonaws.com/<USER_POOL_ID>`.

Mở `admin/index.html`, cập nhật `COGNITO_DOMAIN`, `USER_POOL_ID`, `LOGOUT_URI`, `cognitoAuthConfig.client_id`, `cognitoAuthConfig.redirect_uri`. Giữ:

```javascript
response_type: "code",
scope: "openid email attendance-api/attendance.read attendance-api/reports.write",
```

Thư viện OIDC thực hiện PKCE. Frontend gửi `access_token` trong `Authorization: Bearer ...`, không dùng ID token cho API. Khi tạo Lab mới, không giữ ID/URL hardcode của Lab TV1 có sẵn trong HTML.

## 8. Triển khai Lambda quản trị, báo cáo và JWT authorizer

Sau khi có Cognito và HTML đúng cấu hình:

```powershell
python lambda/setup_admin_api_monthly_report.py `
  --bucket $reportBucket `
  --region us-east-1 `
  --cognito-issuer 'https://cognito-idp.us-east-1.amazonaws.com/<USER_POOL_ID>' `
  --cognito-audience '<CLIENT_ID>'
```

Script dùng LabRole, tạo/cập nhật hai Lambda Python 3.12 với timeout 15 giây; handler `admin_api.lambda_handler` và `monthly_report.lambda_handler`. Script upload HTML vào `admin/index.html` trên S3, gắn Lambda proxy integration (payload 2.0), cấp quyền API Gateway gọi Lambda quản trị, tạo/dùng lại API theo tên và auto-deploy stage `$default`.

Script cấu hình JWT authorizer:

| Thuộc tính | Giá trị |
| --- | --- |
| Type | JWT |
| Identity source | `$request.header.Authorization` |
| Issuer | `https://cognito-idp.us-east-1.amazonaws.com/<USER_POOL_ID>` |
| Audience | Public App Client ID |

| Route | Authorization | Scope bắt buộc |
| --- | --- | --- |
| `GET /admin` | NONE | Không có |
| `GET /attendance` | JWT | Chỉ `attendance-api/attendance.read` |
| `POST /reports/monthly` | JWT | Chỉ `attendance-api/reports.write` |

CORS của HTTP API cho phép origin `*`, methods GET/POST/OPTIONS, headers Content-Type/Authorization theo cấu hình script. CORS preflight do HTTP API xử lý, không gắn JWT lên OPTIONS. CORS S3 có rule `attendance-dashboard-csv-preview`, cho GET từ API origin để preview CSV bằng presigned URL; bucket vẫn riêng tư. Hai lớp CORS có mục đích khác nhau.

Nếu chưa cung cấp issuer/audience và chưa có JWT authorizer, script báo lỗi thay vì tạo route dữ liệu công khai. Script không tạo User Pool/App Client hoặc IoT resources, và không deploy Lambda chấm công.

## 9. Chạy reader và kiểm tra quản trị/CSV

Trong IoT Core → MQTT test client, subscribe `attendance/scans` trước khi chạy reader nếu muốn quan sát payload. Chọn nhân viên chưa có record cùng ngày/ca, dùng certificate/key tương ứng Thing. Nếu có nhiều file certificate, chọn đúng một cặp thay vì lấy tất cả.

```powershell
$readerCert = '<duong-dan-certificate.pem.crt>'
$readerKey = '<duong-dan-private.pem.key>'
python reader/reader.py `
  --endpoint $iotEndpoint `
  --cert $readerCert `
  --key $readerKey `
  --ca reader/certs/AmazonRootCA1.pem `
  --credential-type RFID `
  --credential-id RFID-12345678
```

Để thử QR, đổi `--credential-type QR --credential-id https://attendance.local/qr/emp-001`. `deviceId` mặc định và MQTT client ID là Thing name; nếu đổi, phải đổi cả policy tương ứng.

Reader dùng giờ thực UTC, Lambda đổi UTC+7. Khung ca sáng `[06:00,11:00)`, chiều `[12:00,17:00)`; sau 07:05 hoặc 13:05 là LATE. Quét lại cùng nhân viên/ngày/ca trả DUPLICATE, không gửi thêm email. Ngoài ca trả OUTSIDE_SHIFT. Chỉ tạo dữ liệu mô phỏng trong bài kiểm thử được đánh dấu rõ; kết quả #20 có ghi riêng lượt dùng MQTT test client với thời gian mô phỏng, không coi đó là reader chấm công thật trong ca.

1. Tìm eventId của reader trong CloudWatch → Logs → Log Analytics/Logs Insights, log group `/aws/lambda/rfid-qr-attendance-processor`, chọn thời gian gửi:

```text
fields @timestamp, @message
| filter @message like /EVENT_ID_CAN_TIM/
| sort @timestamp asc
```

2. Đối chiếu recordKey/eventId trên DynamoDB. Với LATE mới, kiểm tra email SNS cùng recordKey. `notificationMessageId` xác nhận SNS nhận publish; cần hộp thư để xác nhận email thực nhận.
3. Mở `ADMIN_URL`: chưa đăng nhập chỉ thấy yêu cầu đăng nhập. Đăng nhập đúng qua Cognito thì dashboard tự tải dữ liệu; nhập sai bị chặn. Chọn tháng của lượt quét và tìm nhân viên/ngày/ca/giờ tương ứng.
4. Xuất CSV, xem trước, tải file; kiểm tra đủ 7 cột `employee_id,date,shift,check_in_time_vn,status,credential_type,device_id`, có dòng của lượt mới, số dòng dữ liệu khớp số bản ghi tháng.
5. CSV lưu tại `reports/YYYY-MM/attendance.csv`; xuất lại ghi đè đối tượng cùng tháng. URL tải hiệu lực 300 giây; lấy URL mới khi hết hạn.
6. Đăng xuất: xóa trạng thái và dữ liệu hiển thị, quay về yêu cầu đăng nhập. Khi phiên hết hạn và không refresh được, phải đăng nhập lại.
7. Kiểm thử API trực tiếp: đủ scope → 200; thiếu token, token sai/hết hạn → 401; token hợp lệ thiếu scope → 403. Cách lấy token Postman và request cụ thể trong [hướng dẫn Cognito](../docs/cognito-tv1-setup.md) và [đặc tả API](../docs/api.md).

## 10. Triển khai lại mà giữ xác thực

### Cùng Lab, giữ tài nguyên

1. Cập nhật AWS credentials và kiểm tra STS account. Xác nhận bucket, pool/client/domain và Invoke URL vẫn đúng.
2. Nếu cập nhật `attendance.py`, chỉ dùng bước 5; giữ `LATE_ALERT_TOPIC_ARN` và biến môi trường hiện có.
3. Với admin/báo cáo, kiểm tra HTML vẫn chứa đúng Cognito của Lab rồi chạy:

```powershell
$reportBucket = '<bucket-bao-cao-cua-ban>'
python lambda/setup_admin_api_monthly_report.py --bucket $reportBucket --region us-east-1
```

4. Script dùng lại JWT authorizer, sửa scope thiếu/sai/thừa về đúng một scope mỗi route và giữ `/admin` công khai. Đầu ra phải có `Preserved existing JWT authorizer`, hai dòng Required scope và PASS.
5. Kiểm tra API Gateway vẫn có đúng issuer/audience, routes và CORS; mở admin để kiểm tra đăng nhập/gọi API. PASS của script chỉ xác nhận triển khai kết thúc, không thay cho kết quả kiểm thử HTTP thực tế.

Script admin cập nhật Environment của hai Lambda bằng bộ biến do script quản lý trong bảng bước 5. Các biến tự thêm ngoài bộ này không được script tự giữ; nếu có cấu hình bổ sung, cần tích hợp vào script trước khi triển khai lại. Script không thay cấu hình User Pool/App Client, user Cognito hoặc Lambda chấm công.

### Sau Reset Lab hoặc chuyển tài khoản

Làm lại từ bước 1: chọn bucket riêng của tài khoản mới, tạo DynamoDB/SNS/IoT/Lambda, tạo HTTP API và Cognito mới. Cập nhật HTML với tất cả ID/URL mới, truyền lại cả issuer/audience trong lần triển khai đầu. Certificate IoT và Topic ARN của Lab cũ không dùng thay cho tài nguyên Lab mới.

## 11. Cấu hình tham chiếu trên Lab TV1

Cấu hình đã được đọc trực tiếp bằng SDK từ Lab TV1 ngày **24/12/2026**, chỉ đọc và không thay đổi tài nguyên. Giá trị dưới đây là ví dụ triển khai hiện có, không phải hằng số dùng cho mọi Lab:

| Mục | Giá trị TV1 đã đối chiếu |
| --- | --- |
| Account / Region / role | `511321204334` / `us-east-1` / `LabRole` |
| Bucket và public access | `rfid-qr-attendance-reports`, đủ 4 cờ Block Public Access |
| Bảng | `AttendanceCredentials`, `AttendanceRecords`, ACTIVE và đúng key schema |
| Lambda | Cả ba Active, Python 3.12, timeout 15s, đúng handler và LabRole |
| SNS | `arn:aws:sns:us-east-1:511321204334:rfid-qr-attendance-late-alerts`, có email subscription đã xác nhận |
| IoT Thing / endpoint | `rfid-qr-attendance-reader-01` / `atyiyaclwxu8p-ats.iot.us-east-1.amazonaws.com` |
| IoT Rule | `attendance_scans_to_lambda`, Active, SQL 2016-03-23, đúng topic và Lambda |
| API | `audc29xgqb`, đúng 3 route; hai route dữ liệu dùng JWT và scope riêng |
| API base | `https://audc29xgqb.execute-api.us-east-1.amazonaws.com` |
| User Pool | `us-east-1_TwVO3CUx4`, đăng nhập email, `AllowAdminCreateUserOnly=true` |
| App Client | `rfid-qr-admin`, ID `5k0mje3vkdltho3ria0h6nf941`, code grant và đủ 4 scope OIDC/API |
| Domain | `https://us-east-1twvo3cux4.auth.us-east-1.amazoncognito.com` |
| Callback / sign-out | API base + `/admin`; callback có thêm cả hai URL Postman đã dùng |
| Authorizer | `63q3sy`, JWT, issuer của pool TV1, audience đúng Client ID |
| CORS | API có Authorization header; S3 GET từ origin API base |
| Lambda chấm công | Có LATE_ALERT_TOPIC_ARN; tên bảng dùng mặc định; không có biến ngày lễ |

Kết quả chạy thật và ảnh minh chứng #19/#20 nằm trong [docs/test-results.md](../docs/test-results.md). Việc đối chiếu cấu hình không đồng nghĩa đã xóa Lab để chạy lại toàn bộ hướng dẫn từ đầu.

Worklog tuần 3 tổng hợp khi hoàn thành các issue theo kế hoạch nhóm.

## 12. Xử lý lỗi thường gặp

| Hiện tượng | Kiểm tra/cách xử lý |
| --- | --- |
| Không nhận lệnh `aws` | Dùng các lệnh Python/Boto3 của hướng dẫn này; AWS CLI không phải điều kiện bắt buộc |
| ExpiredToken / NoCredentialsError | Start Lab, cập nhật đủ ba credentials, đường dẫn AWS_SHARED_CREDENTIALS_FILE và profile/biến môi trường |
| LATE_ALERT_TOPIC_ARN thiếu | Đặt đúng ARN topic của Lab; lượt LATE và nhánh cảnh báo thẻ lỗi sẽ báo lỗi, không ghi công nếu thiếu biến |
| MQTT không tới Lambda | Endpoint, certificate Active, policy gắn certificate, client ID/topic ARN, IoT Rule Active, quyền invoke Lambda; đối chiếu eventId |
| OUTSIDE_SHIFT / DUPLICATE | Ngoài ca hoặc đã có khóa nhân viên/ngày/ca; đây là kết quả nghiệp vụ, không sửa dữ liệu thật để ép thành công |
| ERROR khi SNS Publish | Xem traceback/errorCode/operation, quyền SNS và subscription; DynamoDB có thể đã ghi trước lỗi, quét lại không tự gửi bù |
| redirect_mismatch / invalid_scope | Callback phải khớp tuyệt đối; bật và request đúng scope trong App Client/HTML/Postman |
| API 401 / 403 | Kiểm tra access token, issuer/client ID/thời hạn; token hợp lệ thiếu scope trả 403 |
| Preview CSV lỗi CORS | Cần cả API CORS Authorization và S3 CORS origin đúng API; kiểm tra quyền GetBucketCORS/PutBucketCORS |
| Link CSV hết hạn | Tạo lại báo cáo để lấy presigned URL mới; không mở public bucket |

## Tài liệu và minh chứng liên quan

- [Cognito TV1 từng bước](../docs/cognito-tv1-setup.md), [Lambda và log CloudWatch](../lambda/README.md), [reader](../reader/README.md), [đặc tả API](../docs/api.md).
- [Kết quả kiểm thử](../docs/test-results.md), [minh chứng tuần 3](../docs/evidence/week-3/).
- Minh chứng nền tảng lịch sử: [DynamoDB/S3 W2-01](evidence.pdf), [IoT Rule](../docs/evidence/week-2/iot-rule.png), [quyền Lambda](../docs/evidence/week-2/iot-rule-permission.png). Các bucket `w1-attendance-test`, `w1-attendance-reports-1210` thuộc các lượt thử trước, không mặc định là bucket Lab hiện tại.
- AWS: [tạo Thing/certificate/policy](https://docs.aws.amazon.com/iot/latest/developerguide/create-iot-resources.html), [gắn policy vào certificate](https://docs.aws.amazon.com/iot/latest/developerguide/attach-to-cert.html), [JWT authorizer và scope](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html), [Cognito managed login](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-managed-login.html).
