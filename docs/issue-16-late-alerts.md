# Issue #16 — Thông báo SNS khi nhân viên đi muộn (W3-01)

## Mục tiêu và trạng thái

Khi một nhân viên chấm công đi muộn hợp lệ, hệ thống gửi email cho quản trị viên. Lượt quét tiếp theo của cùng nhân viên trong cùng ngày và ca không ghi đè bản chấm công và không tạo thêm thông báo. Luồng này đã được triển khai trên AWS Academy Learner Lab và xác nhận bằng lượt quét qua reader vào ngày 19/12/2026.

## Cách hệ thống hoạt động

1. `reader/reader.py` gửi thời gian quét thực qua MQTT topic `attendance/scans`. IoT Rule gọi `rfid-qr-attendance-processor`.
2. Lambda đổi thời gian UTC sang giờ Việt Nam, tra credential và xác định ca, trạng thái `ON_TIME` hoặc `LATE`.
3. Lambda ghi `AttendanceRecords` bằng điều kiện chống trùng theo `monthKey` và `recordKey = {credentialKey}#{YYYY-MM-DD}#{shift}`.
4. Chỉ sau khi ghi thành công một bản `LATE` mới, Lambda gọi `sns:Publish` tới topic trong biến môi trường `LATE_ALERT_TOPIC_ARN`. Lượt `ON_TIME` và lượt trả `DUPLICATE` không gọi SNS.

Email có tiêu đề **Thông báo chấm công đi muộn** và phần thân tiếng Việt gồm tên, mã nhân viên, bộ phận, ca, giờ vào theo giờ Việt Nam, thiết bị và mã bản ghi. `recordKey` giúp đối chiếu email với DynamoDB. Mã xử lý nằm trong [`lambda/attendance.py`](../lambda/attendance.py); script tạo topic và subscription nằm trong [`infra/setup_late_alerts.py`](../infra/setup_late_alerts.py).

## Cấu hình khi triển khai trên Learner Lab

- Region: `us-east-1`; Lambda: `rfid-qr-attendance-processor`, handler `attendance.lambda_handler`, runtime Python 3.12, timeout 15 giây, execution role `LabRole`.
- SNS topic: `rfid-qr-attendance-late-alerts` loại Standard. Email subscription phải được người nhận xác nhận trước khi gửi thông báo.
- Biến môi trường Lambda: `LATE_ALERT_TOPIC_ARN` bằng ARN của topic trong tài khoản lab hiện tại. Role cần quyền `sns:Publish` tới topic.
- Từ thư mục gốc repo trong môi trường đã có AWS credentials, chạy `python infra/setup_late_alerts.py --email <email-quan-tri> --region us-east-1`. Script dùng lại topic và subscription nếu đã tồn tại. Sau đó triển khai `lambda/attendance.py` và thêm biến môi trường trên, giữ nguyên các biến khác.

Hướng dẫn chi tiết hơn nằm trong [`infra/README.md`](../infra/README.md) và [`lambda/README.md`](../lambda/README.md). Reader dùng chứng chỉ IoT riêng; xem [`reader/README.md`](../reader/README.md). Không đưa chứng chỉ, private key hay AWS credentials vào Git.

## Kết quả vận hành ngày 19/12/2026

| Lượt quét | Quan sát |
| --- | --- |
| `emp-001`, ca chiều, 16:18:04 giờ Việt Nam, `eventId=3580221a-bc19-4893-91fb-5120b3904763` | DynamoDB ghi `LATE` với `recordKey=emp-001#2026-12-19#AFTERNOON`; email SNS đến lúc 16:18. Đây là phiên bản email JSON ban đầu. |
| Quét lại `emp-001` trong cùng ca | Không có email thứ hai. Truy vấn nhất quán DynamoDB cho thấy `eventId` vẫn là `3580221a-bc19-4893-91fb-5120b3904763`, tức bản ghi đầu tiên không bị ghi đè. |
| `emp-002`, ca chiều, 16:39:04 giờ Việt Nam, `eventId=aff80567-e6bf-4ed6-91dc-a013fdc34513` | Sau khi cập nhật định dạng email, quản trị viên nhận email tiếng Việt lúc 16:39 với `recordKey=emp-002#2026-12-19#AFTERNOON`. |

Ảnh minh chứng cuối cùng:

- [SNS topic và email subscription ở trạng thái Confirmed](evidence/week-3/w3-01-sns-topic-subscription.png).
- [Email thông báo đi muộn bằng tiếng Việt](evidence/week-3/w3-01-late-email.png).
