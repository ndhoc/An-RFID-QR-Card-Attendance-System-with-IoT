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
