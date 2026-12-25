# Hệ thống chấm công bằng thẻ RFID/QR và IoT

Đề tài mô phỏng hệ thống chấm công bằng đầu đọc thẻ RFID hoặc mã QR gửi sự kiện quét lên AWS qua MQTT. Hệ thống ghi nhận lượt quét theo ca làm, xác định đi muộn, cho phép quản trị viên tra cứu theo nhân viên và khoảng ngày, đồng thời xuất báo cáo CSV hàng tháng.

## Mục tiêu Phase 1 (Tuần 1)

- Tìm hiểu vai trò, dữ liệu vào/ra và kiểm chứng kết nối thực tế của 6 dịch vụ AWS trên **AWS Academy Learner Lab**.
- Thiết kế kiến trúc tổng thể và luồng xử lý sự kiện quét thẻ, tra cứu và xuất báo cáo.
- Kiểm tra môi trường AWS (`us-east-1`, Default VPC, `LabRole`) và thiết lập bucket S3 lưu báo cáo có chặn truy cập công khai và gắn tag `Project`/`Owner`.

## Thành viên

| Thành viên | Họ và tên | Mã số sinh viên |
| --- | --- | --- |
| Thành viên 1 (TV1) | Nguyễn Đức Học | 24162039 |
| Thành viên 2 (TV2) | Lê Đặng Hoàng Anh | 24162006 |

## Tóm tắt vai trò các dịch vụ AWS

Hệ thống được xây dựng trên **6 dịch vụ AWS cốt lõi từ Tuần 1** (IoT Core, Lambda, DynamoDB, API Gateway, S3, SNS), và ở **Tuần 3** được bổ sung thêm **Amazon Cognito** cho chức năng xác thực và bảo vệ API quản trị. Chi tiết đối chiếu 6 dịch vụ ban đầu được tổng hợp trong [docs/services-summary.md](docs/services-summary.md).

| Dịch vụ | Vai trò trong hệ thống | Dữ liệu nhận và gửi |
| --- | --- | --- |
| **AWS IoT Core** | Tiếp nhận lượt quét từ đầu đọc mô phỏng qua MQTT trên TLS. | Nhận JSON gồm `eventId`, `deviceId`, `credentialType`, `credentialId`, `scannedAt` trên topic `attendance/scans`; IoT Rule chuyển sự kiện tới Lambda chấm công. |
| **AWS Lambda** | Chạy ba hàm chấm công (`attendance`), API quản trị (`admin_api`) và báo cáo tháng (`monthly_report`). | `attendance` tra thẻ, xử lý ca/ngày lễ/chống trùng, ghi DynamoDB và gửi SNS khi cần; `admin_api` tra cứu và gọi `monthly_report` tạo CSV trên S3. |
| **Amazon DynamoDB** | Lưu ánh xạ thẻ–nhân viên, thông tin ca làm và bản ghi chấm công. | Nhận yêu cầu đọc/ghi từ Lambda; trả thông tin thẻ, ca làm và dữ liệu chấm công theo bộ lọc/kỳ. |
| **Amazon API Gateway** | Cung cấp endpoint HTTPS cho trang quản trị (`GET /admin`), tra cứu (`GET /attendance`) và xuất báo cáo (`POST /reports/monthly`), kèm JWT Authorizer bảo vệ API. | Route dữ liệu nhận `Authorization: Bearer <access_token>`; JWT authorizer kiểm tra token và scope trước khi chuyển yêu cầu sang `admin_api`. Route `GET /admin` công khai để tải giao diện đăng nhập. |
| **Amazon Cognito** *(bổ sung Tuần 3)* | Quản lý danh tính quản trị viên và phát hành JWT qua Authorization Code + PKCE cho dashboard. | Xác thực người dùng qua Hosted UI, trả authorization code/token cho `admin/index.html` và cung cấp issuer/JWKS cho API Gateway JWT Authorizer. |
| **Amazon S3** | Lưu giao diện quản trị (`admin/index.html`) và tệp báo cáo CSV hàng tháng trong bucket riêng tư. | Nhận nội dung CSV từ `monthly_report` tại `reports/YYYY-MM/attendance.csv` và cung cấp presigned URL tải về cho quản trị viên đã xác thực. |
| **Amazon SNS** | Gửi email cảnh báo tiếng Việt cho quản trị viên khi có nhân viên đi muộn hoặc quét thẻ lỗi/vô hiệu hóa. | Nhận thông điệp từ `lambda/attendance.py` qua `LATE_ALERT_TOPIC_ARN` và gửi email tới các subscriber đã xác nhận. |

## Kiến trúc hệ thống

- Tài liệu thiết kế luồng chấm công, xác thực Cognito, tra cứu, báo cáo CSV và cảnh báo SNS: [docs/architecture.md](docs/architecture.md)
- Sơ đồ kiến trúc tổng thể: [docs/architecture.drawio.png](docs/architecture.drawio.png) · [File nguồn draw.io](docs/architecture.drawio)
- Sơ đồ Mermaid và ví dụ dữ liệu mẫu: [docs/services-summary.md#ba-luồng-hệ-thống](docs/services-summary.md#ba-luồng-hệ-thống)

## Nền tảng AWS đã thiết lập (Tuần 1)

Chi tiết kiểm tra và giới hạn Learner Lab xem tại [docs/aws-setup.md](docs/aws-setup.md) và [infra/README.md](infra/README.md).

- **Region:** `us-east-1` (N. Virginia)
- **Mạng & IAM:** Sử dụng Default VPC (`vpc-0bda5ccd0eab34c06`, CIDR `172.31.0.0/16`) và IAM Role có sẵn `LabRole`.
- **S3 Bucket báo cáo:**
  - Bucket `w1-attendance-test` tại `us-east-1` dùng kiểm thử lưu CSV mẫu `reports/w1-test.csv` (W1-01/W1-03).
  - Bucket `w1-attendance-reports-1210` tại `us-east-1` được tạo/kiểm tra tự động bằng script [infra/setup_s3.py](infra/setup_s3.py): bật đủ 4 cờ **Block Public Access** và gắn tag `Project=RFID-QR-Attendance`, `Owner=cloud-attendance-team`.
- **Thử nghiệm 6 dịch vụ:** Nhóm đã chạy thử thành công kết nối mẫu cho cả 6 dịch vụ trên Learner Lab (`docs/services-tv1.md`, `docs/services-tv2.md`, minh chứng tại `docs/evidence/week-1/`).

## Kết quả triển khai và kiểm thử Tuần 2

- **Luồng chấm công:** `reader/reader.py` gửi bản tin RFID/QR qua MQTT topic `attendance/scans`. IoT Rule `attendance_scans_to_lambda` gọi Lambda `rfid-qr-attendance-processor`, tra `AttendanceCredentials` và ghi `AttendanceRecords` theo `monthKey` và `recordKey`. Lambda xử lý đúng giờ, đi muộn, quét trùng, mã không tồn tại, ngoài ca và thẻ vô hiệu hóa.
- **Báo cáo tháng:** Lambda `rfid-qr-monthly-report` tạo CSV 7 cột từ `AttendanceRecords`. Trên Learner Lab của TV1, báo cáo được lưu trong bucket riêng tư `rfid-qr-attendance-reports` tại `reports/YYYY-MM/attendance.csv`. Kiểm thử tháng `2026-12` có 11 bản ghi và tháng `2026-01` rỗng vẫn tạo CSV chỉ có hàng tiêu đề.
- **Minh chứng:** [Kết quả TC-01 đến TC-08 và luồng MQTT](docs/test-results.md) · [Ảnh tuần 2](docs/evidence/week-2/) · [Worklog tuần 2](docs/worklog/worklog-week-2.md).

Bucket `w1-attendance-test` và `w1-attendance-reports-1210` ở mục Tuần 1 là tài nguyên thử nghiệm được ghi nhận trước đó. Bucket `rfid-qr-attendance-reports` là tài nguyên TV1 dùng cho kiểm thử báo cáo Tuần 2.

## Kết quả triển khai và kiểm thử Tuần 3

Đã hoàn thành các hạng mục **W3-01 đến W3-09**: API và trang quản trị, bảo vệ API, cảnh báo SNS, kiểm thử tích hợp, xử lý ngày lễ và cập nhật tài liệu kiến trúc. TV1 triển khai và nghiệm thu trên Learner Lab của TV1; TV2 phát triển chức năng và bổ sung minh chứng trên Learner Lab của TV2.

- **API và trang quản trị (W3-02, W3-03; issue #17, #18):**
  - Tra cứu chấm công theo tháng, tìm nhân viên, lọc trạng thái và phương thức RFID/QR; hỗ trợ tháng không có dữ liệu.
  - Tạo, xem trước và tải CSV 7 cột từ S3 riêng tư bằng presigned URL có hiệu lực 5 phút; đối chiếu dữ liệu với DynamoDB.

- **Đăng nhập Cognito & Bảo vệ API ([W3-04], Issue #19):**
  - Giao diện quản trị [`admin/index.html`](admin/index.html) (Material Design 3) tích hợp đăng nhập **Amazon Cognito** theo chuẩn **Authorization Code + PKCE** (`oidc-client-ts`), tự động đính kèm `Authorization: Bearer <token>` khi gọi API.
  - API Gateway HTTP API gắn **JWT Authorizer** trỏ về Cognito User Pool: giữ `GET /admin` ở chế độ công khai (`NONE`) để tải trang đăng nhập, bảo vệ `GET /attendance` bằng scope `attendance-api/attendance.read` và `POST /reports/monthly` bằng scope `attendance-api/reports.write`; CORS cho phép header `Content-Type, Authorization`.
  - Kiểm thử giao diện đăng nhập/đăng xuất và hai API bằng Postman: token hợp lệ đủ scope trả `200`, thiếu/sai/hết hạn token trả `401`, thiếu scope trả `403`.
  - Script [`lambda/setup_admin_api_monthly_report.py`](lambda/setup_admin_api_monthly_report.py) hỗ trợ tạo/cập nhật JWT Authorizer và giữ nguyên cấu hình bảo vệ route khi triển khai lại. Chi tiết đặc tả tại [docs/api.md](docs/api.md).
- **Cảnh báo SNS và theo dõi CloudWatch (W3-01, W3-05, W3-07; issue #16, #20, #56):**
  - Lambda `rfid-qr-attendance-processor` gửi email SNS khi ghi nhận lượt `LATE` mới và khi gặp thẻ không tồn tại (`UNKNOWN_CREDENTIAL`) hoặc bị vô hiệu hóa (`INACTIVE_CREDENTIAL`), đồng thời ghi log JSON có cấu trúc lên CloudWatch.
  - Đối chiếu các lượt kiểm thử qua eventId, Request ID và recordKey giữa CloudWatch, DynamoDB, email SNS, trang admin và CSV. Phương pháp dùng reader, MQTT mô phỏng hoặc Lambda Test được ghi trong từng bộ minh chứng.
- **Xử lý ngày lễ và ca biên (W3-08; issue #57):**
  - Cấu hình `HOLIDAY_DATES` (`YYYY-MM-DD`, phân cách bằng dấu phẩy) trong [`lambda/attendance.py`](lambda/attendance.py): lượt quét hợp lệ trong ca vào ngày lễ trả về `HOLIDAY`, không ghi `AttendanceRecords` và không gửi SNS đi muộn. Chi tiết quy tắc và bảng mốc thời gian xem tại [docs/shift-comparison.md](docs/shift-comparison.md).
  - TV1 hoàn thành **12/12 ca bằng Lambda Test trên AWS Console**: ngày lễ, chuyển ngày/tháng UTC+7, quét trùng sau 5 giây, trước/đúng 06:00 và 12:00, cùng kiểm tra SNS đi muộn ngày thường. DynamoDB giữ nguyên bản ghi đầu khi quét trùng; email SNS khớp ca thử.
- **Hướng dẫn và tài liệu (W3-06, W3-09; issue #21, #58):**
  - Hoàn thiện [hướng dẫn triển khai lại trên Learner Lab](infra/README.md), [bảng so sánh ca làm](docs/shift-comparison.md), tài liệu và sơ đồ kiến trúc với Cognito/JWT authorizer; phân biệt sáu dịch vụ ban đầu với Cognito được bổ sung ở tuần 3.
- **Kết quả và worklog:** [Kết quả kiểm thử](docs/test-results.md) · [Minh chứng tuần 3](docs/evidence/week-3/) · [Worklog tuần 3 — TV1 và TV2](docs/worklog/worklog-week-3.md).

## Cấu trúc dự án

| Đường dẫn | Nội dung |
| --- | --- |
| [`reader/`](reader/) | Vị trí mã Python mô phỏng đầu đọc RFID/QR. |
| [`lambda/`](lambda/) | Vị trí ba hàm Python xử lý chấm công, tra cứu và báo cáo. |
| [`admin/`](admin/) | Vị trí giao diện web quản trị. |
| [`infra/`](infra/) | Script thiết lập hạ tầng AWS ([`setup_s3.py`](infra/setup_s3.py), [`README.md`](infra/README.md)). |
| [`docs/`](docs/) | Tài liệu kỹ thuật, worklog và minh chứng thử nghiệm. |

<a id="phần-triển-khai-tiếp-theo"></a>

## Triển khai lại hệ thống trên Learner Lab

Làm theo [infra/README.md](infra/README.md) theo thứ tự: credentials → S3/DynamoDB → SNS → Lambda chấm công → IoT Core → API Gateway/Cognito → admin và CSV. Hướng dẫn có cách triển khai Lab mới, cập nhật code trên Lab hiện có, cấu hình public App Client/PKCE, JWT authorizer và hai scope API.

Dashboard đăng nhập Cognito, các API được bảo vệ theo scope, tra cứu chấm công, xuất/xem trước/tải CSV, SNS cảnh báo đi muộn/thẻ lỗi và xử lý ngày lễ đã có kết quả nghiệm thu trong [docs/test-results.md](docs/test-results.md). Xuất báo cáo tháng trả presigned URL về dashboard; SNS hiện dùng cho các cảnh báo chấm công.

## Tài liệu tham khảo nhanh

- [Tổng hợp 6 dịch vụ AWS](docs/services-summary.md) · [Báo cáo TV1](docs/services-tv1.md) · [Báo cáo TV2](docs/services-tv2.md)
- [Kiến trúc hệ thống](docs/architecture.md) · [Đặc tả API & xác thực JWT](docs/api.md) · [Đối chiếu ca làm & ngày lễ](docs/shift-comparison.md) · [Thiết lập môi trường AWS](docs/aws-setup.md)
- [Worklog Tuần 1](docs/worklog/worklog-week-1.md) · [Minh chứng Tuần 1](docs/evidence/week-1/)
- [Kết quả kiểm thử](docs/test-results.md) · [Worklog Tuần 2](docs/worklog/worklog-week-2.md) · [Minh chứng Tuần 2](docs/evidence/week-2/)
- [Worklog Tuần 3 — TV1 và TV2](docs/worklog/worklog-week-3.md) · [Minh chứng Tuần 3](docs/evidence/week-3/) · [Bảng so sánh ca làm](docs/shift-comparison.md)
