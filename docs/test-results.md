# Kết quả kiểm thử Tuần 2 (W2-06, Issue #15)

## 1. Script tạo dữ liệu và kết quả kiểm thử offline (`pytest`)

- **Script tạo dữ liệu thử:** [`tests/generate_w2_test_data.py`](../tests/generate_w2_test_data.py)
- **Tệp dữ liệu chuẩn hóa:** [`tests/w2_test_cases.json`](../tests/w2_test_cases.json) (ngày mẫu `2026-12-18`, tháng rỗng `2026-01`)
- **Kiểm thử tự động offline:**
  - Lệnh chạy: `pytest -v` (trên [`tests/test_attendance.py`](../tests/test_attendance.py), [`tests/test_monthly_report.py`](../tests/test_monthly_report.py), [`tests/test_w2_test_data.py`](../tests/test_w2_test_data.py))
  - Kết quả offline (mock DynamoDB & S3): **13/13 test PASS**.

Tạo lại dữ liệu thử cho ngày khác nếu cần:

```bash
python tests/generate_w2_test_data.py --date 2026-12-18 --empty-month 2026-01
```

---

## 2. Danh sách ca kiểm thử & Kết quả mong đợi (TV2)

### A. Luồng quét thẻ (`MQTT → IoT Rule → Lambda attendance → DynamoDB`)

| Mã ca | Kịch bản | Dữ liệu đầu vào (`tests/w2_test_cases.json`) | Kết quả mong đợi |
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

## 3. Bảng đối chiếu kết quả thực tế trên AWS Learner Lab (TV1)

> TV1 chạy các ca trên Learner Lab (`us-east-1`), lưu ảnh/log vào `docs/evidence/week-2/` và gửi kết quả để TV2 đối chiếu điền vào bảng dưới đây.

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
