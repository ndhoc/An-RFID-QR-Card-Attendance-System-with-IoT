# AI prompt tuần 3

Trong tuần 3, nhóm em sử dụng **Gemini Hydrogen** như công cụ hỗ trợ lập checklist, chuẩn bị payload kiểm thử, đối chiếu kết quả và tổng hợp tài liệu. Ba prompt dưới đây được biên soạn lại theo các nhóm công việc đã trao đổi; phần phản hồi là bản tóm lược.

## Prompt 1

### Công cụ AI

Gemini Hydrogen

### Phiên bản / model

Gemini Hydrogen

### Prompt đã dùng

> Dựa trên `docs/api.md`, giao diện admin và yêu cầu bảo vệ API bằng Cognito, hãy gợi ý checklist kiểm thử trang quản trị và hai API `GET /attendance`, `POST /reports/monthly` trên Learner Lab. Bao gồm đăng nhập đúng/sai, đăng xuất, tra cứu, lọc dữ liệu, tháng rỗng, xem trước và tải CSV. Với API, nêu kết quả mong đợi khi không có token, token sai, token hết hạn, token hợp lệ đủ scope và token thiếu scope. Gợi ý minh chứng cần lưu để đối chiếu với DynamoDB và S3.

### Nội dung AI tạo ra

AI gợi ý tách checklist giao diện và checklist gọi API trực tiếp bằng Postman:

| Nhóm kiểm tra | Kết quả mong đợi |
| --- | --- |
| Chưa đăng nhập hoặc đăng nhập sai | Không xem được dữ liệu quản trị; thông tin đăng nhập sai bị từ chối. |
| Đăng nhập đúng, đăng xuất | Đăng nhập đúng tải được dashboard; đăng xuất xóa trạng thái đăng nhập và dữ liệu đang hiển thị. |
| Tìm kiếm, lọc, tháng rỗng | Dữ liệu hiển thị đúng điều kiện; tháng rỗng có thông báo phù hợp. |
| Xuất, xem trước và tải CSV | Nội dung CSV khớp dữ liệu nguồn, đúng bảy cột và không lỗi CORS. |
| Thiếu, sai hoặc hết hạn token | Hai API trả `401 Unauthorized`. |
| Token hợp lệ, đủ scope | Hai API trả `200 OK`. |
| Token hợp lệ nhưng thiếu scope | API trả `403 Forbidden`. |

AI cũng hỗ trợ giải thích vai trò của JWT authorizer, scope và CORS, cùng cách liên kết ảnh giao diện với kết quả Postman, DynamoDB và CSV.

### Phần bạn đã sửa / hoàn thiện

Nhóm em phát triển API, giao diện và tích hợp Cognito, sau đó triển khai, đối chiếu cấu hình scope và kiểm thử trên Learner Lab của từng thành viên. Nhóm em dùng phản hồi API, dữ liệu DynamoDB, nội dung CSV và ảnh minh chứng để xác nhận kết quả. [Kết quả kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md) · [Hướng dẫn Cognito](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/cognito-tv1-setup.md) · [Minh chứng tuần 3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/tree/main/docs/evidence/week-3)

## Prompt 2

### Công cụ AI

Gemini Hydrogen

### Phiên bản / model

Gemini Hydrogen

### Prompt đã dùng

> Hãy hỗ trợ chuẩn bị các payload Lambda Test cho chức năng ngày lễ và các trường hợp biên của issue #57. Cấu hình `HOLIDAY_DATES=2027-01-01`; bao gồm ngày lễ đúng giờ, ngày lễ đi muộn, ngoài ca, chuyển ngày/tháng UTC+7, quét trùng sau 5 giây và các mốc trước/đúng 06:00, 12:00. Với mỗi ca, nêu trạng thái Lambda mong đợi, dữ liệu cần đối chiếu trên DynamoDB và việc gửi SNS. Gợi ý cách tra CloudWatch theo eventId và những ảnh AWS Console cần lưu.

### Nội dung AI tạo ra

AI hỗ trợ lập bộ 12 ca với payload UTC, thời gian Việt Nam và kết quả mong đợi:

- Ngày lễ hợp lệ trong ca trả `HOLIDAY`, không ghi công và không gửi SNS đi muộn; ngoài ca vẫn trả `OUTSIDE_SHIFT`.
- Chuyển ngày/tháng phải dựa trên giờ Việt Nam để xác định ngày và `monthKey`.
- Lượt quét đầu ghi mới; lượt sau 5 giây cùng nhân viên/ngày/ca trả `DUPLICATE`, giữ nguyên `eventId` và `checkIn` của bản ghi đầu.
- Trước giờ bắt đầu ca một giây trả `OUTSIDE_SHIFT`; đúng 06:00 và 12:00 trả `ON_TIME`.
- Ngày thường đi muộn trả `LATE`, có bản ghi DynamoDB và thông báo SNS tương ứng.

AI hỗ trợ chuẩn bị truy vấn CloudWatch, cách đối chiếu Request ID và quy tắc chọn ngày chưa có bản ghi để tránh `DUPLICATE` ngoài dự kiến. Khi rà PR #70, việc đối chiếu seed và payload cũng chỉ ra rằng bản ghi được nạp trước sẽ làm lượt kiểm thử cùng khóa trả `DUPLICATE`.

### Phần bạn đã sửa / hoàn thiện

Nhóm em bổ sung xử lý ngày lễ, unit test và payload mẫu; sử dụng minh chứng trực tiếp AWS Console, hoàn thành **12/12 ca bằng Lambda Test**, đối chiếu DynamoDB, CloudWatch và email SNS, rồi lưu kết quả vào tài liệu. Thời gian trong payload là thời gian mô phỏng. [Bộ kết quả và Request ID](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md#w3-08--issue-57-lambda-test-trên-aws-console-24122026) · [CloudWatch](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-08-console-cloudwatch-12-cases.jpg) · [DynamoDB chống trùng](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-08-console-dynamodb-duplicate.jpg) · [Email SNS](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-08-console-sns-email.jpg)

## Prompt 3

### Công cụ AI

Gemini Hydrogen

### Phiên bản / model

Gemini Hydrogen

### Prompt đã dùng

> Dựa trên các issue tuần 3 đã hoàn thành, PR đã merge, `docs/test-results.md` và ảnh minh chứng, hãy hỗ trợ tổng hợp worklog TV1/TV2, cập nhật README và viết báo cáo tuần 3. Báo cáo cần nêu kết quả triển khai, phần việc từng thành viên, thời lượng trong worklog, cách dùng AI để hỗ trợ công việc và kế hoạch tuần 4. Gắn liên kết tài liệu, minh chứng và phân biệt các phương pháp kiểm thử đã sử dụng.

### Nội dung AI tạo ra

AI hỗ trợ sắp xếp công việc theo W3-01 đến W3-09, liên kết từng kết quả với tài liệu hoặc PR, và tóm tắt phần việc của hai thành viên. AI đề xuất cập nhật các mô tả Lambda/SNS đã cũ, bổ sung Cognito và JWT authorizer vào README, đồng thời thêm liên kết worklog, bảng so sánh ca và minh chứng tuần 3.

AI cũng hỗ trợ rà liên kết, phân biệt kết quả unit test với kiểm thử trên AWS, và soạn tiêu đề, nội dung PR cho các thay đổi tài liệu. Thời lượng trong worklog được ghi rõ là **ước tính**, tổng 11 giờ cho mỗi thành viên.

### Phần bạn đã sửa / hoàn thiện

Nhóm em lựa chọn nội dung theo phạm vi công việc thực tế, yêu cầu chỉnh cách trình bày, tổng hợp phần việc TV2 theo các PR đã hoàn thành và đưa tài liệu qua quy trình Git/GitHub. Báo cáo dùng worklog làm nguồn cho bảng phân công và thời lượng; các kết quả kỹ thuật được dẫn tới minh chứng tương ứng. [Worklog tuần 3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-3.md) · [README](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/README.md) · Báo cáo tuần 3
