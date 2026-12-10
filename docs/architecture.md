# Kiến trúc xử lý sự kiện quét thẻ RFID/QR

Hệ thống nhận lượt quét từ đầu đọc mô phỏng, xác định ca làm và trạng thái đi muộn, rồi lưu dữ liệu để quản trị viên tra cứu hoặc xuất báo cáo tháng.

## Sơ đồ tổng thể

Sơ đồ dựa trên [bản tổng hợp sáu dịch vụ AWS](services-summary.md#ba-luồng-hệ-thống), bổ sung IoT Rule và đường đi của yêu cầu tạo, tải báo cáo từ trang quản trị.

![Sơ đồ kiến trúc chấm công RFID/QR và xuất báo cáo tháng](architecture.drawio.png)

[Sơ đồ kiến trúc chỉnh sửa được trong draw.io](architecture.drawio)

## Ghi nhận lượt quét và xác định đi muộn

1. Đầu đọc mô phỏng gửi JSON qua MQTT trên TLS tới topic `attendance/scans` của AWS IoT Core. Bản tin có `event_id` để nhận diện lượt quét, `card_id` để tra thẻ, `reader_id` để xác định đầu đọc và `scanned_at` để ghi thời điểm quét.
2. IoT Rule khớp topic và chuyển bản tin sang Lambda `attendance`. Lambda tra `card_id` trong DynamoDB để xác định nhân viên, rồi dùng `scanned_at` quy đổi sang giờ Việt Nam để tìm ca được phân công tại thời điểm quét.
3. Với lượt vào ca, Lambda tính hạn đến đúng giờ bằng giờ bắt đầu ca cộng thời gian cho phép theo quy định của nhóm. Lượt quét sau hạn được đánh dấu đi muộn. Lượt quét đúng hạn hoặc sớm hơn được đánh dấu đúng giờ.
4. Lambda ghi mã lượt quét, mã nhân viên, mã ca, mã đầu đọc, thời điểm quét và trạng thái chấm công vào DynamoDB. Nếu thẻ chưa đăng ký hoặc không xác định được ca, hàm dừng xử lý và ghi lý do vào nhật ký để kiểm tra.

Ví dụ, `reader-01` gửi lượt `scan-001` của thẻ `CARD-012` lúc `2026-11-17T01:07:00Z`, tương ứng 08:07 giờ Việt Nam. Lambda tra được nhân viên `NV012` và ca `SANG` bắt đầu lúc 08:00. Nếu thời gian cho phép là 5 phút, hạn đến đúng giờ là 08:05 và bản ghi được đánh dấu đi muộn. Mốc 5 phút dùng để minh họa quy tắc.

## Tra cứu chấm công

1. Quản trị viên chọn mã nhân viên và khoảng ngày trên trang quản trị. Trình duyệt gửi bộ lọc qua HTTPS đến API Gateway.
2. API Gateway chuyển yêu cầu sang Lambda `admin_api`. Hàm truy vấn các bản ghi tương ứng trong DynamoDB và trả JSON qua API Gateway để trình duyệt hiển thị.
3. Khi lọc `NV012` trong khoảng ngày có 17/11/2026, kết quả chứa lượt `scan-001` cùng ca `SANG` và trạng thái đi muộn trong ví dụ trên.

## Tạo và tải báo cáo CSV

1. Quản trị viên chọn tháng cần xuất trên trang quản trị. Trình duyệt gửi yêu cầu qua API Gateway, sau đó API Gateway gọi Lambda `monthly_report` với kỳ báo cáo đã chọn.
2. Lambda đọc bản ghi chấm công trong tháng từ DynamoDB và tạo CSV. Ví dụ, báo cáo kỳ `2026-11` chứa lượt `scan-001` và được lưu tại `reports/2026-11.csv` trong bucket S3 riêng tư.
3. Sau khi S3 xác nhận lưu thành công, Lambda tạo liên kết tải có thời hạn và trả về trang quản trị qua API Gateway. Quản trị viên dùng liên kết để tải CSV trực tiếp từ S3.

## Thông báo qua Amazon SNS

Trong thiết kế này, Lambda `monthly_report` gửi thông báo qua SNS khi S3 xác nhận đã lưu báo cáo thành công. Nội dung gồm kỳ báo cáo và tên tệp. SNS gửi email tới các địa chỉ quản trị viên đã xác nhận đăng ký chủ đề. Nếu lưu CSV thất bại, Lambda trả lỗi về trang quản trị và không gửi thông báo báo cáo đã sẵn sàng.
