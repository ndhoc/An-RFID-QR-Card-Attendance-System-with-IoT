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

## Tóm tắt vai trò 6 dịch vụ AWS

Chi tiết đối chiếu được tổng hợp trong [docs/services-summary.md](docs/services-summary.md).

| Dịch vụ | Vai trò trong hệ thống | Dữ liệu nhận và gửi |
| --- | --- | --- |
| **AWS IoT Core** | Tiếp nhận lượt quét từ đầu đọc mô phỏng qua MQTT trên TLS. | Nhận JSON (`event_id`, `card_id`, `reader_id`, `scanned_at`); IoT Rule khớp topic và chuyển sự kiện sang Lambda `attendance`. |
| **AWS Lambda** | Chạy logic serverless cho 3 nghiệp vụ: chấm công (`attendance`), API quản trị (`admin_api`) và báo cáo tháng (`monthly_report`). | Nhận event từ IoT Rule / API Gateway; đọc ghi DynamoDB, lưu CSV lên S3 và gửi thông báo qua SNS. |
| **Amazon DynamoDB** | Lưu ánh xạ thẻ–nhân viên, thông tin ca làm và bản ghi chấm công. | Nhận yêu cầu đọc/ghi từ Lambda; trả thông tin thẻ, ca làm và dữ liệu chấm công theo bộ lọc/kỳ. |
| **Amazon API Gateway** | Cung cấp endpoint HTTPS cho trang quản trị tra cứu chấm công và yêu cầu xuất báo cáo. | Nhận HTTP request từ trình duyệt, chuyển sang `admin_api` / `monthly_report` và trả JSON response. |
| **Amazon S3** | Lưu tệp báo cáo CSV hàng tháng trong bucket riêng tư. | Nhận nội dung CSV từ `monthly_report` (vd `reports/2026-11.csv`) và cung cấp tệp tải về cho người có quyền. |
| **Amazon SNS** | Gửi email thông báo cho quản trị viên khi báo cáo tháng đã sẵn sàng (và cảnh báo khi cần). | Nhận thông điệp từ Lambda sau khi lưu S3 thành công và gửi email tới các subscriber đã xác nhận. |

## Kiến trúc hệ thống

- Tài liệu thiết kế chi tiết 3 luồng (ghi nhận lượt quét, tra cứu chấm công, tạo/tải báo cáo CSV & SNS): [docs/architecture.md](docs/architecture.md)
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

## Cấu trúc dự án

| Đường dẫn | Nội dung |
| --- | --- |
| [`reader/`](reader/) | Vị trí mã Python mô phỏng đầu đọc RFID/QR. |
| [`lambda/`](lambda/) | Vị trí ba hàm Python xử lý chấm công, tra cứu và báo cáo. |
| [`admin/`](admin/) | Vị trí giao diện web quản trị. |
| [`infra/`](infra/) | Script thiết lập hạ tầng AWS ([`setup_s3.py`](infra/setup_s3.py), [`README.md`](infra/README.md)). |
| [`docs/`](docs/) | Tài liệu kỹ thuật, worklog và minh chứng thử nghiệm. |

## Phần chưa triển khai & Kế hoạch Tuần 2

### Chưa triển khai (mới ở trạng thái khởi tạo)
- Mã đầu đọc mô phỏng gửi MQTT (`reader/reader.py`).
- Các hàm Lambda nghiệp vụ (`lambda/attendance.py`, `lambda/admin_api.py`, `lambda/monthly_report.py`).
- Trang web quản trị (`admin/index.html`) và cấu hình API Gateway chính thức.
- Thiết kế chi tiết bảng DynamoDB (`docs/data-design.md`) và đặc tả API (`docs/api.md`).

### Kế hoạch Tuần 2
1. Tạo bảng DynamoDB và nạp dữ liệu nhân viên/thẻ giả lập (`W2-01`).
2. Viết bộ đọc giả lập RFID/QR gửi sự kiện MQTT tới AWS IoT Core (`W2-02`).
3. Viết Lambda tính ca làm, xác định đi muộn và chống chấm công trùng (`W2-03`).
4. Tạo IoT Rule chuyển sự kiện MQTT tới Lambda xử lý chấm công (`W2-04`).
5. Viết module tổng hợp và xuất báo cáo CSV tháng lưu vào S3 (`W2-05`).
6. Kiểm thử từng thành phần và lưu minh chứng tuần 2 (`W2-06`).

## Tài liệu tham khảo nhanh

- [Tổng hợp 6 dịch vụ AWS](docs/services-summary.md) · [Báo cáo TV1](docs/services-tv1.md) · [Báo cáo TV2](docs/services-tv2.md)
- [Kiến trúc hệ thống](docs/architecture.md) · [Thiết lập môi trường AWS](docs/aws-setup.md)
- [Worklog Tuần 1](docs/worklog/worklog-week-1.md) · [Minh chứng Tuần 1](docs/evidence/week-1/)
