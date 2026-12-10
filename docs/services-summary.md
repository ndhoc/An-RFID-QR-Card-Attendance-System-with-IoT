# Tổng hợp sáu dịch vụ AWS cho hệ thống chấm công

Hệ thống dự kiến nhận lượt quét từ đầu đọc RFID hoặc QR mô phỏng, lưu chấm công theo ca, cho phép quản trị viên tra cứu và xuất báo cáo tháng. Bản tổng hợp dựa trên [báo cáo TV1](services-tv1.md) và [báo cáo TV2](services-tv2.md).

## Vai trò và kết nối của sáu dịch vụ

| Dịch vụ | Vai trò | Dữ liệu nhận và gửi |
| --- | --- | --- |
| AWS IoT Core | Tiếp nhận lượt quét từ đầu đọc qua MQTT trên TLS. | Nhận JSON gồm `event_id`, `card_id`, `reader_id` và `scanned_at`. IoT Rule khớp topic và chuyển sự kiện sang Lambda `attendance`. |
| AWS Lambda | Xử lý ba nghiệp vụ chấm công, tra cứu và báo cáo. | `attendance` nhận sự kiện từ IoT Core, tra thẻ và ca rồi ghi DynamoDB. `admin_api` nhận yêu cầu từ API Gateway, đọc DynamoDB và trả kết quả JSON. `monthly_report` đọc chấm công theo tháng, lưu CSV lên S3 rồi gửi thông báo qua SNS. |
| Amazon DynamoDB | Lưu ánh xạ thẻ với nhân viên, dữ liệu ca làm cần tra cứu và bản ghi chấm công. | Nhận yêu cầu đọc và ghi từ Lambda. Trả thông tin thẻ và ca cho `attendance`, kết quả theo bộ lọc cho `admin_api` và dữ liệu theo kỳ cho `monthly_report`. |
| Amazon API Gateway | Cung cấp endpoint HTTPS để trang quản trị tra cứu chấm công. | Nhận yêu cầu có bộ lọc như mã nhân viên và khoảng ngày, chuyển tới `admin_api`, rồi trả mã trạng thái HTTP và nội dung JSON về trình duyệt. |
| Amazon S3 | Lưu báo cáo tháng vào bucket riêng tư. | Nhận nội dung CSV và khóa đối tượng từ `monthly_report`, ví dụ `reports/2026-11.csv`. Trả kết quả ghi cho Lambda và cung cấp tệp tải xuống khi yêu cầu có quyền truy cập. |
| Amazon SNS | Gửi email cho quản trị viên khi báo cáo tháng đã sẵn sàng. | Nhận kỳ báo cáo và tên tệp từ `monthly_report` sau khi Lambda lưu CSV thành công. Gửi email tới các địa chỉ đã xác nhận đăng ký SNS topic. |

## Ba luồng hệ thống

```mermaid
flowchart LR
    Reader[Đầu đọc mô phỏng] -->|MQTT qua TLS| IoT[AWS IoT Core]
    IoT -->|IoT Rule chuyển lượt quét| Attendance[Lambda attendance]
    Attendance <-->|Tra cứu thẻ, ca và ghi chấm công| DB[(Amazon DynamoDB)]
    Admin[Trang quản trị] <-->|Yêu cầu HTTPS và phản hồi JSON| API[Amazon API Gateway]
    API <-->|Chuyển yêu cầu và nhận kết quả| AdminLambda[Lambda admin_api]
    AdminLambda <-->|Truy vấn chấm công| DB
    Report[Lambda monthly_report] <-->|Đọc chấm công theo tháng| DB
    Report -->|Lưu CSV| S3[(Amazon S3)]
    Report -->|Gửi thông báo sau khi lưu thành công| SNS[Amazon SNS]
    SNS -->|Email| Manager[Quản trị viên]
```

1. **Ghi nhận lượt quét.** Lúc 08:00 giờ Việt Nam ngày 17/11/2026, `reader-01` gửi sự kiện `scan-001` của thẻ `CARD-012` lên `attendance/scans`. IoT Rule gọi `attendance`. Hàm tra thẻ, xác định nhân viên `NV012` và ca `SANG` rồi ghi bản ghi chấm công vào DynamoDB.
2. **Tra cứu chấm công.** Quản trị viên lọc theo nhân viên `NV012` và khoảng ngày có lượt quét. API Gateway gọi `admin_api` để truy vấn DynamoDB và trả kết quả chứa `scan-001` về trình duyệt.
3. **Xuất báo cáo tháng.** Khi được kích hoạt cho kỳ `2026-11`, `monthly_report` đọc các bản ghi trong kỳ, tổng hợp CSV và ghi `reports/2026-11.csv` lên S3. Sau khi S3 xác nhận ghi thành công, hàm gửi thông báo qua SNS. Quản trị viên có quyền truy cập tải CSV từ S3.

## Minh chứng tuần 1

- TV1 ghi lại kết quả thử từng dịch vụ, gồm topic MQTT, ghi và đọc DynamoDB, gọi Lambda qua API Gateway, lưu CSV và nhận email SNS. [Kết quả Learner Lab của TV1](services-tv1.md#kiểm-tra-trên-learner-lab)
- TV2 thử các luồng kết nối giữa dịch vụ bằng dữ liệu mẫu. Nhật ký công việc của TV2 ghi các mục từ 08/12/2026 đến 10/12/2026. [Worklog TV2](worklog/worklog-week-1.md#worklog-tuần-1--tv2) · [IoT Core và Lambda](evidence/week-1/w1-02-IoT-Core-Lambda.pdf) · [Lambda và DynamoDB](evidence/week-1/w1-02-Lambda-DynamoDB.pdf) · [API Gateway, Lambda, S3 và SNS](evidence/week-1/w1-02-API-Gateway-S3-SNS.pdf)
