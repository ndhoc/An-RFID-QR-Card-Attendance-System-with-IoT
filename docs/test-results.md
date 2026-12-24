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

Bộ dữ liệu có sẵn gồm 5 bản ghi mẫu cũ không có `shift`/`credentialType`; phần thứ ba của `recordKey` là giờ như `08:05`. Dashboard và CSV đang hiển thị giá trị dự phòng đó ở cột ca; CSV giữ trạng thái `Present`/`Late`/`Absent`, còn bộ lọc gom nhóm theo nhãn giao diện. Đây là đặc điểm dữ liệu đã ghi nhận, không được chỉnh sửa để làm đẹp kết quả kiểm thử.

**Kết luận:** 15 ca đạt, trong đó ca tải CSV dùng file thực tế do người dùng chỉ định. Ba đầu việc TV1 của Issue #18 đã có kết quả và minh chứng trong repo. Chức năng đăng nhập #19 nằm ngoài phạm vi lượt này.

## 5. Kiểm thử TV1 xác thực Cognito và bảo vệ API (W3-04, Issue #19)

### Môi trường kiểm thử

- Thực hiện ngày **24/12/2026** trên AWS Academy Learner Lab của TV1, tài khoản `511321204334`, region `us-east-1`.
- Dashboard: <https://audc29xgqb.execute-api.us-east-1.amazonaws.com/admin>; HTTP API ID `audc29xgqb`.
- Cognito User Pool `us-east-1_TwVO3CUx4`, public App Client `rfid-qr-admin`, Client ID `5k0mje3vkdltho3ria0h6nf941`. Đăng nhập qua managed login, Authorization Code + PKCE.
- Hai scope: `attendance-api/attendance.read` cho `GET /attendance`, `attendance-api/reports.write` cho `POST /reports/monthly`.
- Kỳ dữ liệu dùng kiểm thử: `2026-12`; bucket báo cáo `rfid-qr-attendance-reports`.
- TV1 thực hiện thao tác trên trình duyệt và Postman, xác nhận kết quả và lưu ảnh trong `docs/evidence/week-3/`.

### Kiểm thử giao diện

| Mã ca | Thao tác | Kết quả thực tế | Đánh giá | Minh chứng |
| --- | --- | --- | --- | --- |
| W3-19-01 | Truy cập `/admin` khi chưa đăng nhập. | Hiện “Bạn cần đăng nhập để xem” và nút Đăng nhập; ẩn bảng dữ liệu, thống kê và các nút xem điểm danh/xuất CSV. | PASS | [Yêu cầu đăng nhập](./evidence/week-3/tv1-w3-04-login-required.png) |
| W3-19-02 | Đăng nhập bằng mật khẩu sai trên Cognito. | Cognito báo “Invalid input: Incorrect username or password.”; không vào dashboard. | PASS | [Đăng nhập sai](./evidence/week-3/tv1-w3-04-login-failed.png) |
| W3-19-03 | Đăng nhập đúng bằng tài khoản quản trị. | Quay lại `/admin`, dashboard tự tải danh sách tháng `2026-12`, không cần bấm Xem điểm danh; hiển thị 13 bản ghi, KPI đúng giờ/có mặt = 7, đi muộn = 5, khác = 1. | PASS | [Dashboard sau đăng nhập](./evidence/week-3/tv1-w3-04-login-success-dashboard.png) |
| W3-19-04 | Xuất CSV và mở xem trước khi đã đăng nhập. | Báo cáo tháng được tạo; modal xem trước tải được nội dung CSV, hiển thị các cột và dữ liệu chấm công. | PASS | [Xem trước CSV](./evidence/week-3/tv1-w3-04-authenticated-csv-preview.png) |
| W3-19-05 | Bấm Đăng xuất từ dashboard. | Trở về màn hình “Bạn cần đăng nhập để xem”; không còn hiển thị bảng, thống kê hoặc thông tin tài khoản đang đăng nhập. | PASS | [Sau đăng xuất](./evidence/week-3/tv1-w3-04-logout.png) |

### Kiểm thử trực tiếp hai API bằng Postman

Request tra cứu: `GET /attendance?month=2026-12`. Request báo cáo: `POST /reports/monthly`, header `Content-Type: application/json`, body `{"month":"2026-12"}`. Cả hai dùng API base `https://audc29xgqb.execute-api.us-east-1.amazonaws.com`.

TV1 lấy access token qua OAuth 2.0 Authorization Code (With PKCE), SHA-256, public client không có client secret. Token đủ scope được cấp với `openid email attendance-api/attendance.read attendance-api/reports.write`. Token thiếu scope được cấp mới với `openid email`. Ca token sai dùng chuỗi thử nghiệm `invalid-token`; ca token hết hạn dùng access token cũ theo quy trình kiểm thử TV1 đã xác nhận, gửi cố định bằng Bearer Token.

| Mã ca | API | Trường hợp | Kết quả thực tế | Đánh giá | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| W3-19-06 | GET /attendance | Không gửi token. | `401 Unauthorized`. | PASS | [GET thiếu token](./evidence/week-3/tv1-w3-04-attendance-no-token-401.png) |
| W3-19-07 | POST /reports/monthly | Không gửi token. | `401 Unauthorized`. | PASS | [POST thiếu token](./evidence/week-3/tv1-w3-04-monthly-report-no-token-401.png) |
| W3-19-08 | GET /attendance | Access token hợp lệ, đủ scope. | `200 OK`, `ok: true`, `month: 2026-12`, `count: 13`, có mảng `items`. | PASS | [GET token hợp lệ](./evidence/week-3/tv1-w3-04-attendance-valid-token-200.png) |
| W3-19-09 | POST /reports/monthly | Access token hợp lệ, đủ scope. | `200 OK`, `ok: true`, trả thông tin CSV tháng `2026-12` và URL tải có chữ ký. | PASS | [POST token hợp lệ](./evidence/week-3/tv1-w3-04-monthly-report-valid-token-200.png) |
| W3-19-10 | GET /attendance | Token sai. | `401 Unauthorized`. | PASS | [GET token sai](./evidence/week-3/tv1-w3-04-attendance-invalid-token-401.png) |
| W3-19-11 | POST /reports/monthly | Token sai. | `401 Unauthorized`. | PASS | [POST token sai](./evidence/week-3/tv1-w3-04-monthly-report-invalid-token-401.png) |
| W3-19-12 | GET /attendance | Access token hợp lệ nhưng thiếu scope API. | `403 Forbidden`. | PASS | [GET thiếu scope](./evidence/week-3/tv1-w3-04-attendance-missing-scope-403.png) |
| W3-19-13 | POST /reports/monthly | Access token hợp lệ nhưng thiếu scope API. | `403 Forbidden`. | PASS | [POST thiếu scope](./evidence/week-3/tv1-w3-04-monthly-report-missing-scope-403.png) |
| W3-19-14 | GET /attendance | Access token cũ đã hết hạn. | `401 Unauthorized`. | PASS | [GET token hết hạn](./evidence/week-3/tv1-w3-04-attendance-expired-token-401.png) |
| W3-19-15 | POST /reports/monthly | Access token cũ đã hết hạn. | `401 Unauthorized`. | PASS | [POST token hết hạn](./evidence/week-3/tv1-w3-04-monthly-report-expired-token-401.png) |

Cấu hình phục vụ Postman được lưu tại [callback URLs](./evidence/week-3/tv1-w3-04-postman-callback-config.png) và [OAuth 2.0 + PKCE](./evidence/week-3/tv1-w3-04-postman-oauth-pkce-config.png).

### Triển khai lại dùng JWT authorizer hiện có

TV1 chạy lại lệnh dưới đây, không truyền `--cognito-issuer` hoặc `--cognito-audience`:

```powershell
python lambda/setup_admin_api_monthly_report.py `
  --bucket rfid-qr-attendance-reports `
  --region us-east-1
```

| Mã ca | Thao tác kiểm tra | Kết quả thực tế | Đánh giá | Minh chứng |
| --- | --- | --- | --- | --- |
| W3-19-16 | Kiểm tra đầu ra script sau khi triển khai lại. | Lúc **20:11:01 UTC+7 ngày 24/12/2026**, script báo `Preserved existing JWT authorizer (cognito-jwt-authorizer) (63q3sy)`, in đúng scope của cả hai route và kết thúc `Status: PASS`. | PASS | [Đầu ra triển khai lại](./evidence/week-3/tv1-w3-04-redeploy-preserves-auth.png) |

Hướng dẫn cấu hình và tái hiện các ca thử: [Cognito TV1](./cognito-tv1-setup.md). Đặc tả request, scope và mã phản hồi: [API quản trị](./api.md).

## 6. Kiểm thử tích hợp và theo dõi CloudWatch (W3-05, Issue #20)

### Môi trường và dữ liệu thử

- Thực hiện ngày **24/12/2026** trên Learner Lab TV1, region `us-east-1`, Lambda `rfid-qr-attendance-processor`; topic `attendance/scans`, bảng `AttendanceRecords`, bucket `rfid-qr-attendance-reports` và trang admin như các mục trên.
- Lambda đã được cập nhật để ghi log JSON gồm `eventId`, `deviceId`, `requestId`, trạng thái và lý do từ chối. Exception được ghi traceback; lỗi AWS có thêm mã lỗi và tên thao tác. Bộ kiểm thử offline sau thay đổi đạt **31 test và 8 subtest**.
- Lượt reader dùng giờ thực: `eventId=b1ddb776-1287-459e-ac51-b0f833b4c1d7`, `scannedAt=2026-12-24T13:34:16Z`, tương ứng **20:34:16 UTC+7**. Reader gửi qua MQTT và Lambda xử lý thành `OUTSIDE_SHIFT`.
- Lượt thành công dùng **MQTT test client với thời gian mô phỏng**, `eventId=w3-05-simulated-20261224-001`, `deviceId=rfid-qr-attendance-reader-01`, RFID `RFID-12345678`, `scannedAt=2026-12-24T06:10:00Z`, tương ứng **13:10 UTC+7**. Trước khi gửi, TV1 query khóa `emp-001#2026-12-24#AFTERNOON` và xác nhận chưa có bản ghi. Sự kiện được gửi thực tế lúc khoảng **20:46 UTC+7** qua topic `attendance/scans`; IoT Rule gọi Lambda, ghi DynamoDB và publish SNS.
- Bản ghi có tiền tố `simulated` trong `eventId` là dữ liệu kiểm thử. Lượt thành công này xác nhận tích hợp từ MQTT test client trở đi; lượt reader riêng xác nhận đường đi đến Lambda và xử lý ngoài ca.

### Ca kiểm thử và kết quả thực tế

| Mã ca | Thao tác | Kết quả thực tế | Đánh giá | Minh chứng |
| --- | --- | --- | --- | --- |
| W3-20-01 | Chạy reader bằng giờ thực ngoài ca, tìm log theo eventId. | Reader in sự kiện lúc 20:34:16 UTC+7; CloudWatch có `PROCESSING` và `OUTSIDE_SHIFT` cho cùng eventId/deviceId, kèm lý do `Scan is outside check-in hours`. | PASS | [Reader](./evidence/week-3/tv1-w3-05-reader-outside-shift.png), [CloudWatch ngoài ca](./evidence/week-3/tv1-w3-05-cloudwatch-error.png) |
| W3-20-02 | Gửi lượt mô phỏng 13:10 qua MQTT test client và tra CloudWatch. | Log kết quả lúc 13:46:26.228 UTC ghi `LATE`, `monthKey=2026-12`, `recordKey=emp-001#2026-12-24#AFTERNOON`, `shift=AFTERNOON`, có `notificationMessageId`. | PASS | [CloudWatch thành công](./evidence/week-3/tv1-w3-05-cloudwatch-success.png) |
| W3-20-03 | Query bản ghi DynamoDB theo monthKey và recordKey của log. | Trả đúng 1 item của `emp-001`, ca `AFTERNOON`, trạng thái `LATE`, phương thức RFID; eventId nhận diện lượt mô phỏng. | PASS | [Bản ghi DynamoDB](./evidence/week-3/tv1-w3-05-dynamodb-record.png) |
| W3-20-04 | Kiểm tra hộp thư đã đăng ký SNS. | Nhận email “Thông báo chấm công đi muộn” lúc 20:46 UTC+7; nội dung có `emp-001`, giờ vào mô phỏng `2026-12-24T13:10:00+07:00`, đúng deviceId và recordKey. | PASS | [Email SNS](./evidence/week-3/tv1-w3-05-sns-late-email.png) |
| W3-20-05 | Đăng nhập admin, tải dữ liệu tháng 2026-12, xuất và xem trước CSV. | Dashboard và thẻ báo cáo hiển thị 14 bản ghi. Preview có dòng `emp-001`, ngày 24/12/2026, ca `AFTERNOON`, giờ vào 13:10 UTC+7, `LATE`, RFID và đúng deviceId. | PASS | [Admin và preview](./evidence/week-3/tv1-w3-05-admin-csv-preview.png) |
| W3-20-06 | Tải CSV từ admin và đối chiếu lượt vừa tạo với DynamoDB, log và preview. | File người dùng cung cấp `attendance(6).csv` có đúng 7 cột, 14 dòng dữ liệu; đúng 1 dòng khớp đủ bảy giá trị của lượt mô phỏng. Đã lưu bản sao nguyên nội dung vào thư mục minh chứng. | PASS | [CSV đã kiểm tra](./evidence/week-3/tv1-w3-05-attendance-2026-12.csv), [DynamoDB](./evidence/week-3/tv1-w3-05-dynamodb-record.png), [preview](./evidence/week-3/tv1-w3-05-admin-csv-preview.png) |

Dòng dữ liệu mô phỏng đã đối chiếu trong file CSV:

```csv
emp-001,2026-12-24,AFTERNOON,2026-12-24T13:10:00+07:00,LATE,RFID,rfid-qr-attendance-reader-01
```

### Cách xác định nguyên nhân qua CloudWatch

Trong log group `/aws/lambda/rfid-qr-attendance-processor`, lọc theo eventId của lượt cần kiểm tra:

```text
fields @timestamp, @message
| filter @message like /b1ddb776-1287-459e-ac51-b0f833b4c1d7/
| sort @timestamp asc
```

Lượt reader có `OUTSIDE_SHIFT` và lý do ngoài giờ nhận chấm công. Thời gian quét 13:34 UTC tương ứng 20:34 giờ Việt Nam, ngoài khung 06:00–11:00 và 12:00–17:00. Đây là từ chối nghiệp vụ ở mức WARNING. Reader có in cảnh báo kết nối, nhưng log cùng eventId xác nhận Lambda đã nhận và xử lý sự kiện.

Thay chuỗi lọc bằng `w3-05-simulated-20261224-001` để xem lượt thành công: log có `LATE`, recordKey và SNS message ID. Dùng recordKey đối chiếu DynamoDB và email; dùng mã nhân viên, ngày, ca và giờ vào đối chiếu preview/file CSV. Thời gian thực thi log là 20:46 UTC+7, còn giờ chấm công 13:10 UTC+7 là giá trị mô phỏng trong payload.

## 7. Kiểm thử SNS cảnh báo thẻ lỗi (W3-07, Issue #56)

### Môi trường và phương pháp

- Thực hiện tối **24/12/2026** trên Learner Lab TV1, tài khoản `511321204334`, region `us-east-1`, sau khi cập nhật code Lambda `rfid-qr-attendance-processor`.
- Dùng lại SNS topic `rfid-qr-attendance-late-alerts` qua biến `LATE_ALERT_TOPIC_ARN` và email subscription đã xác nhận. Không tạo topic mới.
- Gửi JSON qua **IoT Core MQTT test client**, topic `attendance/scans`, deviceId `rfid-qr-attendance-reader-01`. Các thời gian quét trong ca dưới đây là **thời gian mô phỏng**, không phải giờ thực gửi sự kiện. Tiền tố eventId `w3-07-simulated-` nhận diện các lượt thử.
- Bộ kiểm thử offline sau thay đổi đạt **36 test và 19 subtest**, gồm cảnh báo RFID/QR không tồn tại, thẻ vô hiệu hóa, không ghi công ở nhánh lỗi, lỗi cấu hình/SNS và hồi quy đi muộn.

### Payload thử và kết quả nhận email

Các payload dùng `credentialType`, `credentialId`, `scannedAt` theo bảng, cùng deviceId nêu trên:

| Ca | eventId | Loại / mã thẻ | scannedAt (UTC) | Giờ mô phỏng UTC+7 |
| --- | --- | --- | --- | --- |
| RFID không tồn tại | `w3-07-simulated-unknown-rfid-001` | RFID / `RFID-W3-07-NOT-FOUND` | `2026-12-24T06:20:00Z` | 13:20 |
| QR không tồn tại | `w3-07-simulated-unknown-qr-001` | QR / `https://attendance.local/qr/w3-07-not-found` | `2026-12-24T06:21:00Z` | 13:21 |
| Thẻ vô hiệu hóa | `w3-07-simulated-inactive-001` | RFID / `RFID-56789012` | `2026-12-24T06:22:00Z` | 13:22 |
| Hồi quy đi muộn | `w3-07-simulated-late-regression-001` | RFID / `RFID-23456789` | `2026-12-24T06:25:00Z` | 13:25 |

| Mã ca | Kiểm tra | Kết quả thực tế | Đánh giá | Minh chứng |
| --- | --- | --- | --- | --- |
| W3-56-01 | RFID không tồn tại gửi cảnh báo. | Email “Cảnh báo quét thẻ lỗi” đến lúc 21:18 UTC+7, ghi nguyên nhân “Mã thẻ không tồn tại”, trạng thái UNKNOWN_CREDENTIAL, loại RFID, đúng thiết bị, giờ mô phỏng 13:20 và eventId. | PASS | [Email RFID lỗi](./evidence/week-3/tv1-w3-07-unknown-rfid-email.png) |
| W3-56-02 | QR không tồn tại gửi cảnh báo. | Email cảnh báo đến lúc 21:20 UTC+7, ghi UNKNOWN_CREDENTIAL, loại QR, đúng thiết bị, giờ mô phỏng 13:21 và eventId. | PASS | [Email QR lỗi](./evidence/week-3/tv1-w3-07-unknown-qr-email.png) |
| W3-56-03 | Thẻ active=false gửi cảnh báo. | Email đến lúc 21:21 UTC+7, ghi nguyên nhân “Thẻ đã bị vô hiệu hóa”, INACTIVE_CREDENTIAL, RFID, đúng thiết bị, giờ mô phỏng 13:22 và eventId. | PASS | [Email thẻ vô hiệu hóa](./evidence/week-3/tv1-w3-07-inactive-email.png) |
| W3-56-04 | Kiểm tra lại SNS đi muộn sau khi thêm hai nhánh lỗi. | Email “Thông báo chấm công đi muộn” đến lúc 21:21 UTC+7, đúng `emp-002`, ca chiều, giờ mô phỏng 13:25, thiết bị và khóa `emp-002#2026-12-24#AFTERNOON`. DynamoDB có bản ghi LATE tương ứng. | PASS | [Email đi muộn](./evidence/week-3/tv1-w3-07-late-regression-email.png), [DynamoDB](./evidence/week-3/tv1-w3-07-no-error-records.png) |
| W3-56-05 | Xác nhận các lượt lỗi không phát sinh chấm công sai. | Scan AttendanceRecords lúc 21:25 UTC+7, lọc `eventId Contains w3-07-simulated-`: hoàn tất quét 17 item, trả đúng 1 item của `emp-002`, trạng thái LATE. Ba event lỗi không xuất hiện trong tập kết quả. | PASS | [Bộ lọc và kết quả DynamoDB](./evidence/week-3/tv1-w3-07-no-error-records.png) |

Email thẻ lỗi có nguyên nhân, trạng thái, loại thẻ, thiết bị, thời gian theo Việt Nam, eventId và thông báo không ghi nhận chấm công. Kết luận không ghi công sai dựa trên kết quả Scan DynamoDB, không chỉ dựa vào câu mô tả trong email.

Hướng dẫn cấu hình và hành vi khi thiếu topic/SNS lỗi nằm trong [Lambda README](../lambda/README.md) và [hướng dẫn triển khai](../infra/README.md). Các lượt MQTT mô phỏng trên được gửi thật qua IoT Core, Lambda và SNS; không mô tả chúng là reader chạy bằng giờ thực trong ca.
