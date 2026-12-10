# Hệ thống chấm công bằng thẻ RFID/QR và IoT

Đồ án mô phỏng việc chấm công bằng đầu đọc thẻ RFID hoặc mã QR. Đầu đọc gửi lượt quét lên AWS qua MQTT. Hệ thống được thiết kế để ghi nhận chấm công theo ca, giúp quản trị viên tra cứu theo nhân viên và khoảng ngày, đồng thời xuất báo cáo tháng.

## Thành viên

| Thành viên | Họ và tên | Mã số sinh viên |
| --- | --- | --- |
| Thành viên 1 (TV1) | Nguyễn Đức Học | 24162039 |
| Thành viên 2 (TV2) | Lê Đặng Hoàng Anh | 24162006 |

## Kiến trúc dự kiến

1. **Ghi nhận lượt quét.** Đầu đọc mô phỏng gửi sự kiện JSON lên topic `attendance/scans` của **AWS IoT Core** qua MQTT trên TLS. IoT Rule gọi **AWS Lambda** `attendance` để tra thông tin thẻ và ca làm, rồi ghi bản ghi chấm công vào **Amazon DynamoDB**.
2. **Tra cứu chấm công.** Trang quản trị gửi yêu cầu HTTPS qua **Amazon API Gateway**. Lambda `admin_api` truy vấn DynamoDB và trả kết quả JSON về trình duyệt.
3. **Xuất báo cáo tháng.** Lambda `monthly_report` đọc dữ liệu chấm công trong kỳ và lưu CSV vào **Amazon S3**. Khi tệp đã được lưu, **Amazon SNS** gửi email thông báo cho quản trị viên.

Xem sơ đồ và ví dụ từ lượt quét đến báo cáo trong [bản tổng hợp sáu dịch vụ AWS](docs/services-summary.md#ba-luồng-hệ-thống).

## Cấu trúc dự án

| Đường dẫn | Nội dung |
| --- | --- |
| [`reader/`](reader/) | Vị trí mã Python mô phỏng đầu đọc RFID/QR. |
| [`lambda/`](lambda/) | Vị trí ba hàm Python xử lý chấm công, tra cứu và báo cáo. |
| [`admin/`](admin/) | Vị trí giao diện web quản trị. |
| [`infra/`](infra/) | Vị trí tài liệu và cấu hình hạ tầng AWS. |
| [`docs/`](docs/) | Tài liệu kỹ thuật, nhật ký thực hiện và minh chứng thử nghiệm. |

## Tiến độ và tài liệu

Nhóm đã thử các kết nối giữa sáu dịch vụ trên AWS Learner Lab bằng dữ liệu mẫu. Mã đầu đọc, các hàm Lambda của dự án và giao diện quản trị hiện đang ở giai đoạn khởi tạo.

- Báo cáo tìm hiểu và thử nghiệm của từng thành viên. [Báo cáo TV1](docs/services-tv1.md) · [Báo cáo TV2](docs/services-tv2.md)
- Cấu hình và giới hạn đã kiểm tra trên AWS Learner Lab. [Ghi chú môi trường AWS](docs/aws-setup.md)
- Kết quả và ảnh minh chứng thử nghiệm tuần đầu. [Minh chứng tuần 1](docs/evidence/week-1/)
