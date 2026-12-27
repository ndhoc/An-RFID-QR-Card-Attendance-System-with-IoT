# #73 — Kiểm thử đầu đọc cục bộ ngày 27/12/2026

Môi trường TV1, us-east-1, giờ Việt Nam. Server chạy trên 127.0.0.1:8765. Mã nguồn đang làm việc trên nhánh `feat/73-local-reader`, nền `5693e35` cùng các thay đổi chưa commit của #73. Kiểm thử offline bằng pytest với 49 ca và 19 subtest đạt, trong đó 10 ca kiểm tra HTTP local dùng reader giả lập.

## Danh sách thẻ từ DynamoDB

Sau lần quét trên Edge, trang đã chuyển từ danh sách mẫu cố định sang đọc AttendanceCredentials mỗi khi tải trang. Trên Brave, giao diện hiển thị đủ 5 nhân viên, đánh dấu emp-005 bị vô hiệu hóa và đổi đúng mã khi chuyển emp-002 từ RFID sang QR. Lần kiểm tra này không gửi thêm lượt quét. Bộ kiểm thử riêng cho reader sau thay đổi đạt 11/11 ca, gồm cả phân trang, bảng rỗng và lỗi AWS.

## Quét trên Edge theo đồng hồ máy (bản dùng danh sách mẫu)

Mỗi lượt trả HTTP 200 và PUBLISHED. [Log CloudWatch và truy vấn DynamoDB trước khi chạy ca mô phỏng](73-real.json) lưu mã sự kiện, Request ID và thời điểm đối chiếu. Lambda kiểm tra giờ trước khi tra thẻ. Cả bốn lượt đều ngoài ca, không ghi công. Bốn ảnh dưới đây chứng minh việc gửi từ giao diện.

| Giờ | Ảnh | Mong đợi và thực tế | Kết quả |
|---|---|---|---|
| 19:40:13 | [RFID emp-001](73-RFID-001-1798375215989.png) | OUTSIDE_SHIFT | Đạt |
| 19:40:16 | [QR emp-002](73-QR-002-1798375217842.png) | OUTSIDE_SHIFT | Đạt |
| 19:40:18 | [RFID emp-005](73-RFID-005-1798375219664.png) | OUTSIDE_SHIFT | Đạt |
| 19:40:19 | [RFID emp-001 lần hai](73-RFID-001-1798375221482.png) | OUTSIDE_SHIFT | Đạt |

## Gửi MQTT trực tiếp với trường scannedAt mô phỏng

[Payload, log Lambda và hai bản ghi DynamoDB](73-simulated.json) được đối chiếu theo eventId. Các bản tin này đi qua IoT Core trên Lab chính, dùng cùng thiết bị và topic, không đi qua trình duyệt. Khoảng cách 5 giây áp dụng cho scannedAt.

| Giờ mô phỏng | Ca thử | Mong đợi và thực tế | Kết quả |
|---|---|---|---|
| 07:00:00 | RFID emp-001 | ON_TIME, ghi nhận lần đầu | Đạt |
| 07:00:05 | RFID emp-001 lặp lại | DUPLICATE, giữ eventId đầu | Đạt |
| 07:02:00 | QR emp-002 | ON_TIME, ghi nhận lần đầu | Đạt |
| 07:03:00 | RFID emp-005 bị khóa | INACTIVE_CREDENTIAL, không ghi công, có notificationMessageId | Đạt |

SNS đã nhận cảnh báo. Chưa xác nhận email đến hộp thư.

## Đối chiếu web admin sau đăng nhập Cognito

Dashboard tháng 12/2026 hiển thị đúng hai dòng ngày 27/12/2026, khớp với [bản ghi DynamoDB của các lượt mô phỏng](73-simulated.json).

| Nhân viên | Ca | Giờ vào (UTC+7) | Phương thức | Trạng thái |
|---|---|---|---|---|
| emp-001 | Sáng | 07:00:00 | RFID | Đúng giờ (ON_TIME) |
| emp-002 | Sáng | 07:02:00 | QR | Đúng giờ (ON_TIME) |

Không có dòng thứ hai cho emp-001 hay bản ghi cho emp-005 trong ngày này. Khi quay video #27, chọn nhân viên chưa có bản ghi trong ca và quét trong giờ nhận điểm danh để minh họa ghi công từ trình duyệt.
