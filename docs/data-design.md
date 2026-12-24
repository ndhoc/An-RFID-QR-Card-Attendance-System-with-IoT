# Thiết kế dữ liệu DynamoDB

Dự án sử dụng hai bảng DynamoDB để lưu thông tin thẻ/chứng chỉ và bản ghi điểm danh. Tất cả các bảng được gắn tag `Project = RFID-QR-Attendance` và `Owner = cloud-attendance-team`.

## 1. Bảng AttendanceCredentials

Lưu thông tin chứng chỉ thẻ RFID/QR của mỗi nhân viên.

| Thuộc tính | Kiểu | Khóa | Mô tả |
|------------|------|------|-------|
| credentialKey | String | Partition key (HASH) | Mã định danh duy nhất của credential, ví dụ `emp-001` |
| cardId | String | - | Mã thẻ RFID, ví dụ `RFID-12345678` |
| qrCode | String | - | URL mã QR liên kết với credential |
| fullName | String | - | Họ và tên người sở hữu thẻ |
| department | String | - | Phòng ban, ví dụ `CNTT` |
| active | Boolean | - | Trạng thái credential còn hiệu lực hay không |
| createdAt | String | - | Thời điểm tạo credential (ISO 8601 UTC) |

### Item mẫu

```json
{
  "credentialKey": {"S": "emp-001"},
  "cardId": {"S": "RFID-12345678"},
  "qrCode": {"S": "https://attendance.local/qr/emp-001"},
  "fullName": {"S": "Nguyen Van A"},
  "department": {"S": "CNTT"},
  "active": {"BOOL": true},
  "createdAt": {"S": "2026-12-10T08:00:00Z"}
}
```

## 2. Bảng AttendanceRecords

Lưu bản ghi điểm danh theo tháng, cho phép truy vấn nhanh tất cả các bản ghi của một tháng.

| Thuộc tính | Kiểu | Khóa | Mô tả |
|------------|------|------|-------|
| monthKey | String | Partition key (HASH) | Tháng theo giờ Việt Nam, định dạng `YYYY-MM`, ví dụ `2026-12` |
| recordKey | String | Sort key (RANGE) | `{credentialKey}#{YYYY-MM-DD}#{shift}`, ví dụ `emp-001#2026-12-10#MORNING` |
| credentialKey | String | - | Tham chiếu credential của người điểm danh |
| shift | String | - | `MORNING` hoặc `AFTERNOON` |
| checkIn | String | - | Thời gian check-in (ISO 8601 UTC+7) |
| checkOut | String | - | Thời gian check-out (ISO 8601 UTC+7), null nếu chưa ra về |
| status | String | - | Trạng thái check-in: `ON_TIME` hoặc `LATE` |
| note | String | - | Ghi chú thêm |
| eventId | String | - | ID duy nhất của sự kiện quét từ reader |
| deviceId | String | - | Thing/MQTT client ID của reader |
| credentialType | String | - | `RFID` hoặc `QR` |
| credentialId | String | - | Mã thẻ RFID hoặc giá trị mã QR đã quét |
| scannedAt | String | - | Thời điểm quét gốc (ISO 8601 UTC) |

Một nhân viên chỉ có một `recordKey` cho mỗi ngày và ca. Lambda ghi bằng `PutItem` với điều kiện `attribute_not_exists(monthKey)`; nếu item cùng `monthKey` và `recordKey` đã tồn tại, lần quét tiếp theo bị từ chối và không ghi đè.

Ca sáng nhận check-in từ 06:00 đến trước 11:00, ca chiều từ 12:00 đến trước 17:00 theo giờ Việt Nam. Đúng 07:05 hoặc 13:05 vẫn là `ON_TIME`; sau các mốc đó là `LATE`. Lambda chỉ ghi bản ghi cho credential còn hiệu lực.

Biến môi trường `HOLIDAY_DATES` trên Lambda cấu hình danh sách ngày lễ theo giờ Việt Nam (`YYYY-MM-DD`, phân cách bằng dấu phẩy, ví dụ `2026-12-25,2027-01-01`). Khi có lượt quét hợp lệ trong ca vào ngày nằm trong `HOLIDAY_DATES`, Lambda trả về trạng thái `HOLIDAY`, không ghi bản ghi vào `AttendanceRecords` và không gửi thông báo SNS đi muộn.

Với bảng hiện tại, `cardId` và `qrCode` không phải khóa hoặc chỉ mục. Lambda dùng `Scan` với bộ lọc tương ứng để tìm credential; cách này phù hợp dữ liệu mẫu nhỏ nhưng cần chỉ mục hoặc cấu trúc tra cứu khác khi số nhân viên tăng.

### Item mẫu

```json
{
  "monthKey": {"S": "2026-12"},
  "recordKey": {"S": "emp-001#2026-12-10#MORNING"},
  "credentialKey": {"S": "emp-001"},
  "shift": {"S": "MORNING"},
  "checkIn": {"S": "2026-12-10T07:05:00+07:00"},
  "checkOut": {"NULL": true},
  "status": {"S": "ON_TIME"},
  "note": {"S": ""}
}
```

## 3. Tag

Mỗi bảng được gắn tag sau khi tạo:

- `Project = RFID-QR-Attendance`
- `Owner = cloud-attendance-team`

Các tag hiện có của bảng được giữ nguyên, chỉ các tag bắt buộc ở trên được upsert.
