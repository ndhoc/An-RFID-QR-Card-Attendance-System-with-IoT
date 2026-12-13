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
| monthKey | String | Partition key (HASH) | Tháng điểm danh định dạng `YYYY-MM`, ví dụ `2026-12` |
| recordKey | String | Sort key (RANGE) | Mã định danh bản ghi, định dạng `{credentialKey}#{YYYY-MM-DD}#{HH:mm}`, ví dụ `emp-001#2026-12-10#08:05` |
| credentialKey | String | - | Tham chiếu credential của người điểm danh |
| checkIn | String | - | Thời gian check-in (ISO 8601 UTC+7) |
| checkOut | String | - | Thời gian check-out (ISO 8601 UTC+7), null nếu chưa ra về |
| status | String | - | Trạng thái: `Present`, `Late`, `Absent` |
| note | String | - | Ghi chú thêm |

### Item mẫu

```json
{
  "monthKey": {"S": "2026-12"},
  "recordKey": {"S": "emp-001#2026-12-10#08:05"},
  "credentialKey": {"S": "emp-001"},
  "checkIn": {"S": "2026-12-10T08:05:00+07:00"},
  "checkOut": {"S": "2026-12-10T17:30:00+07:00"},
  "status": {"S": "Present"},
  "note": {"S": ""}
}
```

## 3. Tag

Mỗi bảng được gắn tag sau khi tạo:

- `Project = RFID-QR-Attendance`
- `Owner = cloud-attendance-team`

Các tag hiện có của bảng được giữ nguyên, chỉ các tag bắt buộc ở trên được upsert.
