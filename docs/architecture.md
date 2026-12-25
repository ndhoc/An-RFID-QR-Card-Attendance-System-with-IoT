# Kiến trúc xử lý sự kiện quét thẻ RFID/QR

Hệ thống nhận lượt quét từ đầu đọc mô phỏng, xác định ca làm và trạng thái đi muộn, rồi lưu dữ liệu để quản trị viên tra cứu hoặc xuất báo cáo tháng.

## Sơ đồ tổng thể

Sơ đồ dựa trên [bản tổng hợp sáu dịch vụ AWS](services-summary.md#ba-luồng-hệ-thống), bổ sung IoT Rule và đường đi của yêu cầu tạo, tải báo cáo từ trang quản trị.

![Sơ đồ kiến trúc chấm công RFID/QR và xuất báo cáo tháng](architecture.drawio.png)

[Sơ đồ kiến trúc chỉnh sửa được trong draw.io](architecture.drawio)

## Ghi nhận lượt quét và xác định đi muộn

1. Đầu đọc mô phỏng gửi JSON qua MQTT trên TLS tới topic `attendance/scans` của AWS IoT Core. Bản tin gồm `eventId`, `deviceId`, `credentialType` (`RFID` hoặc `QR`), `credentialId` và `scannedAt` (ISO 8601 UTC).
2. IoT Rule khớp topic và chuyển bản tin sang Lambda `attendance` (`lambda/attendance.py`). Lambda đổi `scannedAt` sang giờ Việt Nam (`UTC+7`) để xác định ca làm: ca sáng `06:00`–`11:00` (hạn đúng giờ `07:05`), ca chiều `12:00`–`17:00` (hạn đúng giờ `13:05`). Ngoài hai khung giờ này trả về `OUTSIDE_SHIFT`.
3. Lambda tra `cardId` hoặc `qrCode` trong `AttendanceCredentials` để xác định nhân viên và kiểm tra `active = true`. Nếu ngày quét (`UTC+7`) nằm trong biến môi trường `HOLIDAY_DATES`, lượt quét hợp lệ trong ca trả về `HOLIDAY`, không ghi công và không gửi SNS đi muộn.
4. Với ngày làm việc bình thường, Lambda ghi bản ghi vào `AttendanceRecords` với khóa `monthKey` (`YYYY-MM`) và `recordKey` (`{credentialKey}#{YYYY-MM-DD}#{shift}`) cùng điều kiện `attribute_not_exists(monthKey)`. Nếu đã tồn tại, trả về `DUPLICATE` và không ghi đè. Toàn bộ quá trình được ghi log JSON có cấu trúc lên CloudWatch Logs.

## Xác thực Cognito và bảo vệ API (Tuần 3 - Issue #19)

1. Quản trị viên mở trang dashboard qua `GET /admin` trên API Gateway (route này giữ `AuthorizationType = NONE` để trình duyệt tải được giao diện `admin/index.html` từ S3).
2. Khi bấm **Đăng nhập**, `admin/index.html` sử dụng thư viện `oidc-client-ts` thực hiện luồng **Authorization Code + PKCE** với **Amazon Cognito** Hosted UI và nhận về token (ID/Access/Refresh token).
3. Mọi yêu cầu gọi API dữ liệu (`GET /attendance`, `POST /reports/monthly`) từ dashboard đều gửi kèm header `Authorization: Bearer <token>` (với CORS cho phép `Content-Type, Authorization`).
4. **API Gateway HTTP API** sử dụng **JWT Authorizer** (cấu hình `Issuer` từ Cognito User Pool và `Audience` là App Client ID) để xác thực chữ ký và hiệu lực token trước khi chuyển tiếp yêu cầu vào Lambda `admin_api`. Yêu cầu không có token hoặc token không hợp lệ bị từ chối ngay ở tầng API Gateway với mã `401 Unauthorized`.

## Tra cứu chấm công

1. Quản trị viên đã đăng nhập chọn tháng (`YYYY-MM`) trên trang quản trị; trình duyệt gửi yêu cầu `GET /attendance?month=YYYY-MM` kèm `Authorization: Bearer <token>` tới API Gateway.
2. Sau khi JWT Authorizer xác thực thành công, API Gateway chuyển yêu cầu sang Lambda `admin_api` (`lambda/admin_api.py`). Hàm truy vấn `AttendanceRecords` theo `monthKey` và trả danh sách bản ghi JSON để giao diện hiển thị bảng, bộ lọc và thẻ thống kê.

## Tạo và tải báo cáo CSV

1. Quản trị viên chọn tháng cần xuất và gửi `POST /reports/monthly` kèm JWT token qua API Gateway.
2. API Gateway xác thực JWT rồi gọi `admin_api`, sau đó `admin_api` gọi Lambda `monthly_report` (`lambda/monthly_report.py`) với `monthKey` đã chọn.
3. `monthly_report` đọc toàn bộ bản ghi của tháng từ `AttendanceRecords` và ghi tệp CSV 7 cột tại `reports/YYYY-MM/attendance.csv` trong bucket S3 riêng tư.
4. `admin_api` tạo S3 presigned URL (hiệu lực 5 phút) trả về cho dashboard để quản trị viên xem trước hoặc tải tệp CSV trực tiếp từ S3.

## Thông báo qua Amazon SNS

- **Đang vận hành (`lambda/attendance.py`):** Khi ghi mới một bản ghi `LATE` thành công, hoặc khi phát hiện lượt quét trong ca dùng thẻ không tồn tại (`UNKNOWN_CREDENTIAL`) / thẻ bị khóa (`INACTIVE_CREDENTIAL`), Lambda gửi email cảnh báo tiếng Việt qua SNS topic cấu hình trong `LATE_ALERT_TOPIC_ARN` tới các địa chỉ quản trị viên đã xác nhận subscription.
- **Hướng mở rộng (`lambda/monthly_report.py`):** Có thể bổ sung bước gửi SNS thông báo khi báo cáo CSV tháng được lưu thành công lên S3.
