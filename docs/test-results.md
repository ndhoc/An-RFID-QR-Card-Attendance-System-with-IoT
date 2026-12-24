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

## 4. Kiểm thử TV1 trang quản trị và CSV (W3-03, Issue #18)

### Môi trường và phạm vi

- Thực hiện ngày **24/12/2026**, khoảng **08:43–08:50 UTC+7**, sau khi người dùng triển khai bản đã merge của PR #59.
- Bộ ảnh minh chứng được chụp lại ngày **24/12/2026**, hoàn tất lúc **09:09 UTC+7**, sau khi đưa con trỏ ra ngoài vùng chụp. Các trạng thái tìm kiếm/lọc, tháng rỗng và truy vấn DynamoDB được thực hiện lại; báo cáo tháng được tạo lại để chụp preview và nội dung preview vẫn khớp file CSV đã lưu.
- Nhánh lưu kết quả: `test/w3-tv1-dashboard-csv`; commit nguồn tham chiếu: `539c3c2805dfbea16c4e2b6824b8aaf5df7fff8a`.
- Dashboard thực tế: <https://audc29xgqb.execute-api.us-east-1.amazonaws.com/admin>, trình duyệt Brave, AWS Region `us-east-1`.
- Nguồn đối chiếu: bảng DynamoDB `AttendanceRecords`, query `monthKey` với `ConsistentRead=True`, đọc đủ các trang; CSV tại `s3://rfid-qr-attendance-reports/reports/2026-12/attendance.csv`.
- Dùng dữ liệu sẵn có: tháng `2026-12` có **13** bản ghi; tháng `2026-01` có **0** bản ghi. Không thêm, sửa hoặc xóa bản ghi chấm công, không cập nhật code hay cấu hình AWS trong lượt kiểm thử này. Bấm xuất CSV trên dashboard đã tạo lại báo cáo tháng `2026-12` như thiết kế.

### Ca kiểm thử và kết quả thực tế

Trước mỗi nhóm lọc, xóa tìm kiếm và đưa các bộ lọc còn lại về “Tất cả”. Đối chiếu cả số lượng lẫn nội dung hàng hiển thị; không dùng riêng số lượng để kết luận PASS.

| Mã ca | Thao tác / kết quả mong đợi | Kết quả thực tế | Đánh giá | Minh chứng |
| --- | --- | --- | --- | --- |
| W3-18-01 | Chọn tháng `2026-12`, bấm **Xem điểm danh**; dữ liệu khớp DynamoDB. | Hiển thị 13/13 bản ghi; KPI đúng giờ/có mặt = 7, đi muộn = 5, khác = 1. API trả 13 item, khớp đầy đủ các thuộc tính với DynamoDB. | PASS | [Dashboard](./evidence/week-3/w3-03-tv1-01-dashboard.jpg), [DynamoDB](./evidence/week-3/w3-03-tv1-15-dynamodb-month.jpg) |
| W3-18-02 | Tìm `emp-001`; chỉ hiện nhân viên tương ứng. | 6/13 bản ghi, đúng các hàng của `emp-001`. | PASS | [Tìm nhân viên](./evidence/week-3/w3-03-tv1-02-search-employee.jpg) |
| W3-18-03 | Tìm `emp-NOT-FOUND`; không có kết quả. | 0/13 bản ghi; thông báo “Không có bản ghi nào phù hợp.” | PASS | [Tìm không khớp](./evidence/week-3/w3-03-tv1-03-search-empty.jpg) |
| W3-18-04 | Lọc **Đúng giờ / Có mặt**. | 7/13 bản ghi, chỉ gồm `ON_TIME` hoặc `Present`. | PASS | [Đúng giờ](./evidence/week-3/w3-03-tv1-04-status-on-time.jpg) |
| W3-18-05 | Lọc **Đi muộn**. | 5/13 bản ghi, chỉ gồm `LATE` hoặc `Late`. | PASS | [Đi muộn](./evidence/week-3/w3-03-tv1-05-status-late.jpg) |
| W3-18-06 | Lọc **Vắng mặt / Khác**. | 1/13 bản ghi: `emp-005`, trạng thái `Absent`. | PASS | [Trạng thái khác](./evidence/week-3/w3-03-tv1-06-status-other.jpg) |
| W3-18-07 | Lọc phương thức **RFID**. | 6/13 bản ghi, đúng các bản ghi `credentialType=RFID`. | PASS | [RFID](./evidence/week-3/w3-03-tv1-07-type-rfid.jpg) |
| W3-18-08 | Lọc phương thức **QR**. | 2/13 bản ghi, đúng các bản ghi `credentialType=QR`. | PASS | [QR](./evidence/week-3/w3-03-tv1-08-type-qr.jpg) |
| W3-18-09 | Lọc **Dữ liệu mẫu / Khác**. | 5/13 bản ghi dữ liệu mẫu không có `credentialType`. | PASS | [Phương thức khác](./evidence/week-3/w3-03-tv1-09-type-other.jpg) |
| W3-18-10 | Kết hợp tìm `emp-001`, trạng thái **Đi muộn**, phương thức **RFID**. | Còn đúng 1 hàng: `emp-001`, ngày `2026-12-19`, ca chiều, giờ vào `16:18:04`. | PASS | [Lọc kết hợp](./evidence/week-3/w3-03-tv1-10-combined-filters.jpg) |
| W3-18-11 | Chọn tháng `2026-01` không có dữ liệu, bấm **Xem điểm danh**. | Hiển thị 0/0 bản ghi, các KPI bằng 0; có thông báo bảng rỗng, không có lỗi. DynamoDB xác nhận không có kết quả. | PASS | [Dashboard tháng rỗng](./evidence/week-3/w3-03-tv1-11-empty-month.jpg), [DynamoDB tháng rỗng](./evidence/week-3/w3-03-tv1-16-dynamodb-empty-month.jpg) |
| W3-18-12 | Trở về `2026-12`, bấm **Xuất báo cáo CSV**. | Thẻ báo cáo hiện số bản ghi 13, bộ đếm hiệu lực bắt đầu 05:00, có nút tải và xem trước. | PASS | [Tạo CSV](./evidence/week-3/w3-03-tv1-12-report-created.jpg) |
| W3-18-13 | Bấm **Xem trước CSV** sau khi tạo báo cáo. | Modal tải thành công; DOM có 7 cột và đủ 13 hàng dữ liệu, không báo lỗi CORS. Toàn bộ ô và thứ tự hàng khớp file CSV tải xuống. | PASS | [Preview](./evidence/week-3/w3-03-tv1-13-csv-preview.jpg) |
| W3-18-14 | Tải CSV bằng liên kết trên dashboard; xác minh file nhận được. | File người dùng chỉ định `attendance(5).csv` tồn tại trong Downloads, 1.101 byte, sửa cuối lúc 08:46:26 UTC+7. Nội dung trùng từng byte với đối tượng S3 vừa tạo và khớp preview. Công cụ tự động không xác nhận được sự kiện tải; xem giới hạn bên dưới. | PASS (có hỗ trợ người dùng) | [Bản sao CSV đã kiểm tra](./evidence/week-3/w3-03-tv1-attendance-2026-12.csv) |
| W3-18-15 | Đối chiếu CSV với toàn bộ bản ghi DynamoDB tháng `2026-12`. | Đúng 7 cột, 13 hàng không tính header; không thiếu/thừa hàng, các giá trị xuất báo cáo khớp DynamoDB. | PASS | [CSV đã kiểm tra](./evidence/week-3/w3-03-tv1-attendance-2026-12.csv), [DynamoDB](./evidence/week-3/w3-03-tv1-15-dynamodb-month.jpg) |

### Cách đối chiếu và giới hạn

CSV có các cột theo đúng thứ tự: `employee_id,date,shift,check_in_time_vn,status,credential_type,device_id`. Đối chiếu với `credentialKey`, ngày trong `recordKey`, `shift` (hoặc phần thứ ba của `recordKey` khi thiếu), `checkIn` chuẩn hóa UTC+7, `status`, `credentialType` và `deviceId`. Giá trị thiếu được biểu diễn bằng ô rỗng. So sánh theo đa tập đủ bảy giá trị trên mỗi hàng để phát hiện cả hàng trùng, thiếu và thừa; không phụ thuộc thứ tự DynamoDB trả về. Preview được so sánh cả thứ tự và từng ô với file tải xuống.

SHA-256 của file CSV đã đối chiếu: `74b9a8a2a5be4e4595a2227b27554d7121c7043b316b9a80c4c8f9cc6ecf05e8`.

Kiểm tra SDK xác nhận bucket có rule `attendance-dashboard-csv-preview`, cho phép `GET` từ origin `https://audc29xgqb.execute-api.us-east-1.amazonaws.com`. Preview thực tế đã đọc CSV thành công trong trình duyệt.

Lượt tự động bấm tải không nhận được sự kiện download trong thời hạn chờ; lần dùng công cụ tải liên kết báo bị hủy. Sau đó người dùng chỉ định file `attendance(5).csv`; file này được tìm thấy và đối chiếu trực tiếp với S3, preview và DynamoDB. Vì vậy ca W3-18-14 xác nhận file tải thực tế có hỗ trợ người dùng, không khẳng định luồng download đã được tự động hóa hoàn toàn hoặc xác định nguyên nhân hủy.

Bộ dữ liệu có sẵn gồm 5 bản ghi mẫu cũ không có `shift`/`credentialType`; phần thứ ba của `recordKey` là giờ như `08:05`. Dashboard và CSV đang hiển thị giá trị dự phòng đó ở cột ca; CSV giữ trạng thái `Present`/`Late`/`Absent`, còn bộ lọc gom nhóm theo nhãn giao diện. Đây là đặc điểm dữ liệu đã ghi nhận, không được chỉnh sửa để làm đẹp kết quả kiểm thử.

**Kết luận:** 15 ca đạt, trong đó ca tải CSV dùng file thực tế do người dùng chỉ định. Ba đầu việc TV1 của Issue #18 đã có kết quả và minh chứng trong repo. Chức năng đăng nhập #19 nằm ngoài phạm vi lượt này.
