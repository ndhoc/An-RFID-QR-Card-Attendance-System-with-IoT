# Kết quả kiểm thử Tuần 2 (W2-06, Issue #15)

## 1. Danh sách ca kiểm thử & Kết quả mong đợi (TV2)

### A. Luồng quét thẻ (`MQTT → IoT Rule → Lambda attendance → DynamoDB`)

| Mã ca | Kịch bản | Dữ liệu đầu vào | Kết quả mong đợi |
| --- | --- | --- | --- |
| `TC-01` | RFID đúng giờ ca sáng | `credentialType="RFID"`, `credentialId="RFID-12345678"`, `scannedAt="2026-12-18T00:05:00Z"` (`07:05+07:00`) | `status="ON_TIME"`, ghi `emp-001#2026-12-18#MORNING` vào `AttendanceRecords` |
| `TC-02` | QR đi muộn ca chiều | `credentialType="QR"`, `credentialId="https://attendance.local/qr/emp-002"`, `scannedAt="2026-12-18T06:10:00Z"` (`13:10+07:00`) | `status="LATE"`, ghi `emp-002#2026-12-18#AFTERNOON` vào `AttendanceRecords` |
| `TC-03` | Quét trùng cùng ngày & ca | `credentialType="RFID"`, `credentialId="RFID-12345678"`, `scannedAt="2026-12-18T00:15:00Z"` (`07:15+07:00`) | `status="DUPLICATE"`, không ghi đè bản ghi `emp-001#2026-12-18#MORNING` |
| `TC-04` | Mã thẻ sai / không tồn tại | `credentialType="RFID"`, `credentialId="RFID-99999999"`, `scannedAt="2026-12-18T00:00:00Z"` | `status="UNKNOWN_CREDENTIAL"`, không ghi vào `AttendanceRecords` |
| `TC-05` | Quét ngoài giờ ca làm | `credentialType="RFID"`, `credentialId="RFID-34567890"`, `scannedAt="2026-12-18T04:30:00Z"` (`11:30+07:00`) | `status="OUTSIDE_SHIFT"`, không ghi vào `AttendanceRecords` |
| `TC-06` | Thẻ bị vô hiệu hóa (`active=false`) | `credentialType="RFID"`, `credentialId="RFID-56789012"`, `scannedAt="2026-12-18T00:00:00Z"` | `status="INACTIVE_CREDENTIAL"`, không ghi vào `AttendanceRecords` |

### B. Luồng xuất báo cáo CSV tháng (`Lambda monthly_report → S3`)

| Mã ca | Kịch bản | Đầu vào | Kết quả mong đợi |
| --- | --- | --- | --- |
| `TC-07` | Xuất CSV tháng có dữ liệu | `{"monthKey": "2026-12"}` | `status="OK"`, tạo `reports/2026-12/attendance.csv` trên S3 có đủ 7 cột (`employee_id,date,shift,check_in_time_vn,status,credential_type,device_id`) và khớp các bản ghi trong `AttendanceRecords` |
| `TC-08` | Xuất CSV tháng rỗng | `{"monthKey": "2026-01"}` | `status="OK"`, `recordCount=0`, tạo `reports/2026-01/attendance.csv` trên S3 chỉ có 1 dòng tiêu đề 7 cột |

---

## 2. Bảng đối chiếu có sẵn trong PR #44

> Bảng này ghi lại bộ ảnh `tc1.png` đến `tc8.png` đã có trong PR #44. Kết quả TV1 trên Learner Lab riêng được ghi ở mục 3.

| Mã ca | Kết quả mong đợi | Kết quả thực tế trên Learner Lab | Đối chiếu (Đạt / Chưa đạt) | Minh chứng (`docs/evidence/week-2/`) |
| --- | --- | --- | --- | --- |
| `TC-01` | `ON_TIME`, ghi `emp-001#2026-12-18#MORNING` | `ON_TIME`, ghi `emp-001#2026-12-18#MORNING` | Pass | [Test-Case 1](./evidence/week-2/tc1.png) |
| `TC-02` | `LATE`, ghi `emp-002#2026-12-18#AFTERNOON` | `LATE`, ghi `emp-002#2026-12-18#AFTERNOON` | Pass | [Test-Case 2](./evidence/week-2/tc2.png) |
| `TC-03` | `DUPLICATE`, không ghi đè | `DUPLICATE`, không ghi đè | Pass | [Test-Case 3](./evidence/week-2/tc3.png) |
| `TC-04` | `UNKNOWN_CREDENTIAL`, không ghi DB | `UNKNOWN_CREDENTIAL`, không ghi DB | Pass | [Test-Case 4](./evidence/week-2/tc4.png) |
| `TC-05` | `OUTSIDE_SHIFT`, không ghi DB | `OUTSIDE_SHIFT`, không ghi DB | Pass | [Test-Case 5](./evidence/week-2/tc5.png) |
| `TC-06` | `INACTIVE_CREDENTIAL`, không ghi DB | `INACTIVE_CREDENTIAL`, không ghi DB | Pass | [Test-Case 6](./evidence/week-2/tc6.png) |
| `TC-07` | S3 `reports/2026-12/attendance.csv` khớp DynamoDB | S3 `reports/2026-12/attendance.csv` khớp DynamoDB | Pass | [Test-Case 7](./evidence/week-2/tc7.png), [Test-Case 7 - S3](./evidence/week-2/tc7-s3.png) |
| `TC-08` | S3 `reports/2026-01/attendance.csv` chỉ có header | S3 `reports/2026-01/attendance.csv` chỉ có header | Pass | [Test-Case 8](./evidence/week-2/tc8.png), [Test-Case 8 - S3](./evidence/week-2/tc8-s3.png) |

## 3. Kết quả kiểm thử của TV1 trên Learner Lab

TV1 kiểm thử tại `us-east-1` với Lambda `rfid-qr-attendance-processor`, bảng `AttendanceRecords` và bucket riêng tư `rfid-qr-attendance-reports`. Các ảnh dưới đây được lưu trong `docs/evidence/week-2/`.

| Mã ca | Kết quả TV1 quan sát được | Minh chứng |
| --- | --- | --- |
| `TC-01` | Lambda trả `ON_TIME`, `emp-001`, ca `MORNING`; DynamoDB có `emp-001#2026-12-18#MORNING`. | [Lambda](./evidence/week-2/tv1-tc01-rfid-on-time.png), [DynamoDB](./evidence/week-2/tv1-tc01-dynamodb.png) |
| `TC-02` | Lambda trả `LATE`, `emp-002`, ca `AFTERNOON`; DynamoDB có `emp-002#2026-12-18#AFTERNOON`. | [Lambda](./evidence/week-2/tv1-tc02-qr-late.png), [DynamoDB](./evidence/week-2/tv1-tc02-dynamodb.png) |
| `TC-03` | Lambda trả `DUPLICATE` cho khóa `emp-001#2026-12-18#MORNING`; ảnh DynamoDB cho thấy bản ghi gốc trước lần quét trùng. | [Lambda](./evidence/week-2/tv1-tc03-duplicate.png), [bản ghi gốc](./evidence/week-2/tv1-tc03-record-before.png) |
| `TC-04` | Lambda trả `UNKNOWN_CREDENTIAL` với mã RFID không tồn tại. | [Lambda](./evidence/week-2/tv1-tc04-unknown-credential.png) |
| `TC-05` | Lambda trả `OUTSIDE_SHIFT` cho lượt quét lúc 11:30 giờ Việt Nam. | [Lambda](./evidence/week-2/tv1-tc05-outside-shift.png) |
| `TC-06` | Lambda trả `INACTIVE_CREDENTIAL` cho thẻ vô hiệu hóa. | [Lambda](./evidence/week-2/tv1-tc06-inactive-credential.png) |
| `TC-07` | Lambda trả `OK`, `recordCount=11`; S3 có `reports/2026-12/attendance.csv` với 7 cột và 11 dòng dữ liệu. | [Lambda](./evidence/week-2/tv1-tc07-monthly-report.png), [S3](./evidence/week-2/tv1-tc07-s3.png), [CSV](./evidence/week-2/tv1-tc07-csv.png) |
| `TC-08` | Lambda trả `OK`, `recordCount=0`; CSV tháng `2026-01` chỉ có hàng tiêu đề 7 cột. | [DynamoDB](./evidence/week-2/dynamodb-2026-01-empty.png), [Lambda](./evidence/week-2/lambda-report-2026-01-empty.png), [S3](./evidence/week-2/s3-2026-01-attendance.png), [CSV](./evidence/week-2/csv-2026-01-header-only.png) |

### Kiểm tra luồng MQTT

Rule `attendance_scans_to_lambda` ở trạng thái Active, đọc topic `attendance/scans` và gọi Lambda `rfid-qr-attendance-processor`. TV1 nhập payload RFID trên MQTT test client cho ngày `2026-12-19`; sau đó DynamoDB trả về bản ghi `emp-001#2026-12-19#MORNING`. [IoT Rule](./evidence/week-2/tv1-mqtt-iot-rule.png), [payload MQTT](./evidence/week-2/tv1-mqtt-publish.png), [bản ghi DynamoDB](./evidence/week-2/tv1-mqtt-dynamodb-record.png).
