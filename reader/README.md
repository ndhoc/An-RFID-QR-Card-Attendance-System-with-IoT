# Reader giả lập RFID/QR (W2-02)

Reader gửi một sự kiện mỗi lần chạy lên AWS IoT Core qua MQTT topic `attendance/scans`.
Payload gồm `eventId`, `deviceId`, `credentialType`, `credentialId` và `scannedAt` ở UTC.

## Chuẩn bị

1. Tạo Thing `rfid-qr-attendance-reader-01` ở `us-east-1`, gắn certificate Active và policy cho phép client này `iot:Connect` và `iot:Publish` vào `attendance/scans`.
2. Lưu device certificate, private key và Amazon Root CA 1 trong `reader/certs/`. Cả thư mục được `.gitignore` bỏ qua; không dùng `git add -f` hoặc chia sẻ các file này.
3. Lấy Data-ATS endpoint trong AWS IoT Core → Settings hoặc bằng lệnh `aws iot describe-endpoint --endpoint-type iot:Data-ATS --region us-east-1 --query endpointAddress --output text`.
4. Cài thư viện bằng `uv pip install --python .venv/Scripts/python.exe -r reader/requirements.txt` trên Windows nếu venv không có pip. Hoặc dùng `python -m pip install -r reader/requirements.txt` trong venv có pip.

## Gửi sự kiện

Thay `<cert>`, `<key>` và `<ca>` bằng đường dẫn tới các file trong `reader/certs/`, ví dụ `reader/certs/<ten-file>.pem.crt`. Dùng cùng `deviceId` với Thing name và MQTT client ID.

```powershell
python reader/reader.py --endpoint atyiyaclwxu8p-ats.iot.us-east-1.amazonaws.com --cert "<cert>" --key "<key>" --ca "<ca>" --credential-type RFID --credential-id RFID-12345678
python reader/reader.py --endpoint atyiyaclwxu8p-ats.iot.us-east-1.amazonaws.com --cert "<cert>" --key "<key>" --ca "<ca>" --credential-type QR --credential-id https://attendance.local/qr/emp-001
```

Trong AWS IoT Core → Test → MQTT test client, đăng ký topic `attendance/scans` **trước khi chạy reader**. Sau mỗi lệnh, kiểm tra thông điệp xuất hiện trong MQTT test client. Lưu ảnh/log cho cả RFID và QR vào `docs/evidence/week-2/`.
