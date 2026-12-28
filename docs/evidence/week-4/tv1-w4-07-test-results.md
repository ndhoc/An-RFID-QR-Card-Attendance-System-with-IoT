# W4-07 · Kiểm thử lại ngày 28/12/2026

Commit `58a9b61`, Lab TV1 ở us-east-1, giờ Việt Nam. Năm lượt đầu từ giao diện Edge đọc thẻ từ DynamoDB hoặc nhập thủ công. Lượt cuối chạy trực tiếp reader/reader.py. Cả sáu lượt dùng đồng hồ thật, MQTT, IoT Core và Lambda trên AWS.

| Giờ | Nguồn và ảnh | Mong đợi | Lambda | SNS nhận | Kết quả |
|---|---|---|---|---|---|
| 08:46:49 | [RFID emp-001](tv1-w4-07-local-rfid-late.png) | Đi muộn | LATE | Có | Đạt |
| 08:46:54 | [Đổi sang QR cùng người sau 5 giây](tv1-w4-07-local-duplicate.png) | Trùng | DUPLICATE | Không | Đạt |
| 08:46:56 | [QR emp-002](tv1-w4-07-local-qr-late.png) | Đi muộn | LATE | Có | Đạt |
| 08:46:58 | [RFID emp-005](tv1-w4-07-local-inactive.png) | Thẻ bị khóa | INACTIVE_CREDENTIAL | Có | Đạt |
| 08:47:00 | [QR nhập tay](tv1-w4-07-local-unknown.png) | Mã không tồn tại | UNKNOWN_CREDENTIAL | Có | Đạt |
| 08:47:12 | CLI RFID emp-001 | Trùng | DUPLICATE | Không | Đạt |

Đối chiếu [eventId từ trình duyệt](tv1-w4-07-browser-events.json) với [log CloudWatch, Request ID, mã SNS và bản ghi DynamoDB](tv1-w4-07-aws-results.json). Trước khi thử chưa có bản ghi ngày 28/12. Sau khi thử có đúng hai bản ghi ca sáng, giữ eventId của lượt đầu cho từng người. CLI có cảnh báo MQTT_CS_DISCONNECTED nhưng Lambda đã xử lý eventId 5ab5d3d3-35ba-42d1-a5e6-95dd6ab72a69. Bốn notificationMessageId xác nhận SNS nhận bản tin. Hai ảnh email bên dưới xác nhận thực nhận cho ca emp-001 đi muộn và thẻ RFID bị khóa.

## Email SNS thực nhận ngày 28/12/2026

| Ca | Đối chiếu trong ảnh | Minh chứng |
|---|---|---|
| emp-001 đi muộn | Giờ vào 08:46:49 UTC+7, recordKey emp-001#2026-12-28#MORNING | [Email đi muộn](tv1-w4-07-sns-late.png) |
| Thẻ RFID bị vô hiệu hóa | INACTIVE_CREDENTIAL, giờ quét 08:46:58 UTC+7, eventId 2dc32d56-95cb-4f79-9bfe-36927a7804d6 | [Email thẻ bị khóa](tv1-w4-07-sns-invalid.png) |

Hai ảnh có người gửi AWS Notifications và ngày nhận 28/12/2026, khớp dữ liệu kiểm thử. Chưa có ảnh đối chiếu riêng email emp-002 đi muộn hoặc mã không tồn tại.

Giao diện tải đủ 5 nhân viên. Nhấp đúp ở mỗi lượt chỉ tạo một yêu cầu, nút bị khóa khi chờ và mở lại khi trả kết quả. Mã toàn dấu cách không gửi. Thử riêng bằng phản hồi HTTP mô phỏng cho thấy lỗi 502 ẩn chi tiết cũ và mở lại nút, lỗi 503 khi tải danh sách vẫn cho nhập thủ công.

Kiểm thử offline bằng `.venv/Scripts/python.exe -m pytest tests -q -p no:cacheprovider --basetemp tmp/pytest-73-20261228-0845` đạt 50 passed, 19 subtests passed. Khi chạy lại, dùng thư mục tạm mới.

## Đối chiếu web admin sau đăng nhập Cognito

Dashboard tháng 12/2026 hiển thị 25/25 bản ghi với tất cả trạng thái và phương thức. Có đúng hai dòng ngày 28/12, khớp với [DynamoDB](tv1-w4-07-aws-results.json).

| Nhân viên | Ca | Giờ vào (UTC+7) | Phương thức | Trạng thái |
|---|---|---|---|---|
| emp-001 | Sáng | 08:46:49 | RFID | Đi muộn (LATE) |
| emp-002 | Sáng | 08:46:56 | QR | Đi muộn (LATE) |

Hai lượt quét trùng không tạo thêm dòng hoặc thay đổi lần vào đầu tiên của emp-001. Thẻ bị khóa và mã không tồn tại không tạo bản ghi. Kết quả đối chiếu đạt.
