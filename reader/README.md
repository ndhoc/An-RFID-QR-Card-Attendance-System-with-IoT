# Reader giả lập RFID/QR (W2-02)

## Giao diện điểm danh cục bộ (tuần 4)

File giao diện là [`index.html`](index.html), lưu ngay trong repo. Để gửi MQTT, mở giao diện qua Python trên localhost thay vì nhấp đúp file HTML. Server chỉ phục vụ giao diện và API gửi quét; không phục vụ thư mục certificate/private key.

Sau khi cài `reader/requirements.txt`, chọn Python của `.venv` trong IDE rồi mở `reader/local_server.py` và bấm **Run**. Endpoint IoT, đường dẫn certificate/private key/CA, credentials và cổng được khai báo bằng các hằng ở đầu file. Các đường dẫn mặc định tính từ vị trí script nên chạy được dù IDE dùng thư mục làm việc khác.

Hoặc chạy từ thư mục gốc project:

```powershell
.venv/Scripts/python.exe -X utf8 reader/local_server.py
```

Các giá trị mặc định đang dùng cấu hình Lab chính của TV1. Khi thay thiết bị hoặc Lab, sửa các hằng ở đầu file. Nội dung private key và credentials vẫn nằm trong file riêng được Git bỏ qua. Biến môi trường AWS đã đặt sẽ được ưu tiên. Khi cần thay tạm cấu hình, vẫn có thể truyền tham số:

```powershell
python reader/local_server.py `
  --endpoint $iotEndpoint `
  --cert "<duong-dan-certificate.pem.crt>" `
  --key "<duong-dan-private.pem.key>" `
  --ca "reader/certs/AmazonRootCA1.pem"
```

Mở **http://127.0.0.1:8765** → chọn RFID/QR và thẻ mẫu (hoặc nhập mã) → bấm **Giả lập quét thẻ**. Nếu cổng bị chiếm, thêm `--web-port 8766` và mở địa chỉ được in trong terminal. Ctrl+C để dừng.

- HTML không chứa certificate, private key hoặc AWS credentials. Python gọi lại `reader.py` hiện có để gửi MQTT bằng certificate thiết bị.
- Mỗi lần bấm gửi đúng một sự kiện, dùng thời gian hiện tại của máy ở UTC; cần đồng hồ máy chính xác. Không có chức năng sửa giờ để giả thành lượt quét thật.
- Khi mở hoặc tải lại trang, Python đọc bảng `AttendanceCredentials` bằng boto3 với quyền `dynamodb:Scan` tại `us-east-1`. Mặc định dùng profile `default` trong `.aws/credentials` của project. Có thể đặt AWS_SHARED_CREDENTIALS_FILE, AWS_PROFILE, AWS_DEFAULT_REGION và CREDENTIAL_TABLE để đổi cấu hình. Trang chỉ dùng cho demo cục bộ với dữ liệu thử vì trình duyệt nhận mã thẻ. Nếu Lab hết phiên, vẫn có thể nhập mã thủ công. Chọn nhân viên chưa có bản ghi cùng ngày/ca để demo bản ghi mới.
- **Đã gửi MQTT** chỉ là xác nhận gửi. Dùng eventId để đối chiếu CloudWatch/DynamoDB, sau đó mở web admin để tra cứu hoặc xuất CSV. Giao diện không tự suy đoán thành công/đi muộn/quét trùng.
- Ngoài ca hoặc ngày lễ cấu hình sẽ không ghi công. Quét lại cùng nhân viên/ngày/ca không tạo bản ghi mới, kể cả đổi từ RFID sang QR.
- Khi quay video, mở giao diện này cạnh web admin. Nếu kiểm thử ngoài giờ bằng payload có thời gian mô phỏng trên Console thì phải ghi rõ đó là thời gian mô phỏng.

Các bước cấu hình AWS và cách chạy reader bằng lệnh vẫn ở bên dưới.

### Chạy lại trên Lab chính từ PowerShell

Khi đã cài boto3, paho-mqtt trong `.venv` và cập nhật `.aws/credentials`, chạy từ thư mục gốc. Đoạn lệnh này yêu cầu đúng một cặp certificate và private key trong `reader/certs/`. Nếu có nhiều cặp, dùng lệnh chỉ định đường dẫn ở trên.

```powershell
$env:AWS_SHARED_CREDENTIALS_FILE = (Resolve-Path .aws/credentials).Path
$iotEndpoint = .venv/Scripts/python.exe -c "import boto3; print(boto3.Session(profile_name='default').client('iot', region_name='us-east-1').describe_endpoint(endpointType='iot:Data-ATS')['endpointAddress'])"
if ($LASTEXITCODE -ne 0) { throw 'Không lấy được endpoint IoT.' }
$deviceCert = @(Get-Item reader/certs/*-certificate.pem.crt)
$deviceKey = @(Get-Item reader/certs/*-private.pem.key)
if ($deviceCert.Count -ne 1 -or $deviceKey.Count -ne 1) { throw 'Cần chọn đúng cặp certificate và private key.' }
.venv/Scripts/python.exe -X utf8 reader/local_server.py --endpoint $iotEndpoint --cert $deviceCert[0].FullName --key $deviceKey[0].FullName --ca reader/certs/AmazonRootCA1.pem
```

[Kết quả đối chiếu #73 trên Lab chính](../docs/evidence/week-4/README.md)

Reader gửi một sự kiện mỗi lần chạy lên AWS IoT Core qua MQTT topic `attendance/scans`.
Payload gồm `eventId`, `deviceId`, `credentialType`, `credentialId` và `scannedAt` ở UTC.

Triển khai Lab mới theo [hướng dẫn toàn hệ thống](../infra/README.md), gồm credentials, Thing/certificate/policy, IoT Rule và quyền gọi Lambda.

## Chuẩn bị

1. Tạo Thing `rfid-qr-attendance-reader-01` ở `us-east-1`, gắn certificate Active và policy cho phép client này `iot:Connect` và `iot:Publish` vào `attendance/scans`.
2. Lưu device certificate, private key và Amazon Root CA 1 trong `reader/certs/`. Cả thư mục được `.gitignore` bỏ qua; không dùng `git add -f` hoặc chia sẻ các file này.
3. Lấy Data-ATS endpoint trong AWS IoT Core → Settings hoặc bằng Boto3 trong terminal đã có AWS credentials:

```powershell
$iotEndpoint = python -c "import boto3; print(boto3.client('iot',region_name='us-east-1').describe_endpoint(endpointType='iot:Data-ATS')['endpointAddress'])"
```

Không thêm `https://` vào endpoint. Nếu credentials nằm trong `.aws/credentials` của project, đặt `$env:AWS_SHARED_CREDENTIALS_FILE = Join-Path $PWD '.aws\credentials'` trước khi gọi Boto3.
4. Cài thư viện bằng `uv pip install --python .venv/Scripts/python.exe -r reader/requirements.txt` trên Windows nếu venv không có pip. Hoặc dùng `python -m pip install -r reader/requirements.txt` trong venv có pip.

## Gửi sự kiện

Thay `<cert>`, `<key>` và `<ca>` bằng đường dẫn tới các file trong `reader/certs/`, ví dụ `reader/certs/<ten-file>.pem.crt`. Dùng cùng `deviceId` với Thing name và MQTT client ID.

```powershell
python reader/reader.py --endpoint $iotEndpoint --cert "<cert>" --key "<key>" --ca "<ca>" --credential-type RFID --credential-id RFID-12345678
python reader/reader.py --endpoint $iotEndpoint --cert "<cert>" --key "<key>" --ca "<ca>" --credential-type QR --credential-id https://attendance.local/qr/emp-001
```

Trong AWS IoT Core → Test → MQTT test client, đăng ký topic `attendance/scans` **trước khi chạy reader**. Sau mỗi lệnh, kiểm tra thông điệp xuất hiện trong MQTT test client. Lưu ảnh/log cho cả RFID và QR vào `docs/evidence/week-2/`.

Reader dùng giờ thực. Khi kiểm thử tuần 3, lưu minh chứng mới vào `docs/evidence/week-3/`, tra log theo `eventId` để xác nhận Lambda thực sự xử lý; riêng dòng `Published` không thay cho đối chiếu CloudWatch/DynamoDB. Giờ ca, SNS và kiểm tra admin/CSV nằm trong hướng dẫn triển khai toàn hệ thống.
