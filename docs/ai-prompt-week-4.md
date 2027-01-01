# AI prompt tuần 4

**Công cụ và phiên bản/model theo khai báo của nhóm: Gemini Hydrogen.** Ba prompt dưới đây được biên soạn lại theo nhóm công việc tuần 4; phần phản hồi là bản tóm lược để nhóm đối chiếu với lịch sử sử dụng thực tế, không phải bản xuất nguyên văn từ công cụ.

## Prompt 1

### Công cụ AI

Gemini Hydrogen

### Phiên bản / model

Gemini Hydrogen

### Prompt đã dùng

> Dựa trên chương trình reader RFID/QR và kiến trúc AWS hiện có, hãy hỗ trợ xây dựng giao diện localhost để chọn nhân viên, RFID/QR hoặc nhập mã thủ công rồi gọi Python gửi MQTT. Không đưa private key hoặc AWS credentials vào HTML. Chuẩn bị checklist kiểm thử theo giờ thật và payload hồi quy cho các ca đúng giờ, đi muộn, quét trùng, thẻ lỗi, ngoài ca, ngày lễ, chuyển ngày/tháng UTC+7 và dữ liệu thiếu trường. Hướng dẫn đối chiếu eventId giữa CloudWatch, DynamoDB, SNS và trang quản trị; phân biệt thời gian mô phỏng với thời gian gửi thật.

### Nội dung AI tạo ra

AI hỗ trợ đề xuất cấu trúc giao diện, server Python và checklist kiểm thử:

| Hạng mục | Nội dung hỗ trợ |
| --- | --- |
| Giao diện local | Chọn nhân viên/phương thức, nhập mã, khóa nút khi đang gửi và hiển thị eventId. |
| Kết nối MQTT | Python gọi reader hiện có; certificate và private key được giữ phía máy chạy server. |
| Hồi quy nghiệp vụ | Chuẩn bị payload tại mốc bắt đầu/kết thúc ca, hạn đúng giờ, ngày lễ, chuyển ngày/tháng và quét trùng. |
| Đối chiếu kết quả | Dùng eventId, Request ID, recordKey và mã SNS để kiểm tra từng bước thay vì chỉ dựa vào thông báo Published. |

AI cũng hỗ trợ phân biệt kiểm thử offline với kiểm thử trên AWS, lượt quét theo đồng hồ thật với trường `scannedAt` được mô phỏng. Các ca đã chạy trước đó cần được dẫn lại, không tính lại thành lượt mới.

### Phần bạn đã sửa / hoàn thiện

Nhóm em hoàn thiện giao diện và server local, cấu hình kết nối đầu đọc và thực hiện kiểm thử trên Lab. Sáu lượt theo giờ thật ngày 28/12 được đối chiếu với CloudWatch và DynamoDB; ảnh email thực nhận được lưu cho ca đi muộn emp-001 và thẻ bị khóa. Bộ hồi quy mới qua MQTT đạt 18/18 ca, có JSON kết quả và minh chứng. Bộ kiểm thử offline tại commit ghi trong hồ sơ đạt 51 test và 19 subtest.

Nhóm phân biệt mã SNS xác nhận dịch vụ nhận bản tin với bằng chứng email đến hộp thư; không dùng email của ca cũ để chứng minh ca mới. [Hướng dẫn reader](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/reader/README.md) · [Kiểm thử giờ thật](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-07-test-results.md) · [Hồi quy MQTT](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-01-test-results.md) · [JSON AWS](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-01-regression.json).

## Prompt 2

### Công cụ AI

Gemini Hydrogen

### Phiên bản / model

Gemini Hydrogen

### Prompt đã dùng

> Hãy hỗ trợ lập checklist nghiệm thu cuối cho trang quản trị và API chấm công sử dụng Cognito. Bao gồm chưa đăng nhập, mật khẩu sai, đăng nhập/đăng xuất, tra cứu tháng có dữ liệu và tháng rỗng, xuất/tải/mở CSV, liên kết S3 hết hạn và kiểm tra thông tin phiên/token. Gợi ý kết quả mong đợi và ảnh cần lưu; phân biệt xóa trạng thái đăng nhập phía trình duyệt với việc JWT mất hiệu lực tại API Gateway. Đối chiếu với các kết quả Postman về token và scope đã có từ tuần 3.

### Nội dung AI tạo ra

AI hỗ trợ sắp xếp các ca kiểm thử theo chức năng:

| Nhóm kiểm tra | Nội dung hỗ trợ |
| --- | --- |
| Cognito và giao diện | Kiểm tra trạng thái chưa đăng nhập, thông tin sai, đăng nhập thành công và sau đăng xuất. |
| Tra cứu | Đối chiếu kết quả tháng có bản ghi và thông báo tháng không có dữ liệu. |
| Báo cáo | Kiểm tra tạo, tải, mở CSV và phản hồi của liên kết đã hết thời hạn. |
| Token và scope | Rà lại các trường hợp `200`, `401`, `403`; phân biệt kết quả đã có với lượt kiểm thử mới. |

AI hỗ trợ giải thích rằng đăng xuất hoặc thu hồi phiên không tự chứng minh mọi access token đã phát hành đều bị JWT Authorizer từ chối ngay. Kết quả cần dựa vào cấu hình và phản hồi API của từng trường hợp.

### Phần bạn đã sửa / hoàn thiện

Bạn Hoàng Anh kiểm tra các chức năng trên môi trường triển khai của TV2, lưu 12 ảnh trong commit `0d5eecf` và đưa vào PR #79. Bộ ảnh gồm các trạng thái đăng nhập, tra cứu có dữ liệu/tháng rỗng, tạo/tải/mở CSV, URL hết hạn và thông tin phiên/token. Nhóm giữ các kết quả Postman tuần 3 dưới dạng minh chứng dẫn lại, không ghi thành lượt chạy mới trong tuần 4.

[Chưa đăng nhập](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-not-logged-in.png) · [Đăng nhập](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-logged-in.png) · [Tháng rỗng](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-get-empty-attendance.png) · [Xuất CSV](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-export-csv.png) · [CSV hết hạn](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-download-csv-out-of-time.png) · [Tài liệu kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md).

## Prompt 3

### Công cụ AI

Gemini Hydrogen

### Phiên bản / model

Gemini Hydrogen

### Prompt đã dùng

> Dựa trên issue tuần 4, commit/PR, báo cáo Word và minh chứng đã có, hãy hỗ trợ kiểm kê chi phí và tài nguyên AWS, sao lưu dữ liệu trước khi dọn, rồi kiểm tra kết quả theo đúng danh sách dự án, giữ nguyên LabRole và Default VPC. Chuẩn bị ảnh Console không dính con trỏ và caption cho phần dọn tài nguyên. Cập nhật README tổng kết, lưu link video, tổng hợp worklog TV1/TV2 và viết report tuần 4 theo form tuần 3, có phần khai báo AI. Báo cáo Word cuối kỳ sẽ được đính kèm riêng trên hệ thống nộp bài; không tự bịa số liệu, thời gian quay hay quyền truy cập video.

### Nội dung AI tạo ra

AI hỗ trợ phân nhóm tài nguyên hệ thống chính và thử nghiệm tuần 1, chuẩn bị quy trình sao lưu/dọn bằng Boto3 và kiểm tra trạng thái sau xử lý. Phần chi phí phân biệt số Cost Explorer với ngân sách hiển thị trên Lab, đồng thời ghi rõ kỳ thống kê và phạm vi toàn tài khoản.

Đối với hồ sơ bàn giao, AI hỗ trợ:

- Sắp xếp ảnh DynamoDB, S3, Lambda và các dịch vụ còn lại, viết caption theo kết quả thực tế.
- Chuyển README từ tiến độ từng tuần thành giới thiệu dự án đã hoàn thành, kèm video, báo cáo, kiểm thử và hướng dẫn triển khai lại.
- Tổng hợp công việc của hai thành viên theo commit, PR và minh chứng; phân bổ khung giờ cho bản nháp worklog để nhóm đối chiếu.
- Biên soạn report tuần 4 và AI prompt theo bố cục tuần 3, nêu rõ báo cáo Word được đính kèm riêng khi nộp bài.

### Phần bạn đã sửa / hoàn thiện

TV1 yêu cầu và theo dõi việc sao lưu/dọn theo phạm vi dự án. Các bước AWS được thực hiện bằng Boto3 có AI hỗ trợ; ảnh được chụp từ Console trên Brave. Trước khi xóa có bản sao dữ liệu, mã Lambda, cấu hình và log, cùng bản sao thứ hai trên máy được kiểm tra SHA-256. Hồ sơ xác minh sau dọn ghi 23 tài nguyên trong danh sách không còn, đồng thời xác nhận LabRole và Default VPC vẫn hiện diện. Nhóm không mô tả các bước tự động là thao tác tay.

TV1 và TV2 hoàn thiện báo cáo Word qua các phần việc được ghi trong PR #78 và #80. TV1 cung cấp liên kết video; liên kết được lưu tại `report/demo-video-link.md`. Nội dung README và báo cáo được rà theo chức năng đã triển khai, trạng thái tài nguyên đã dọn và minh chứng hiện có. Các mốc giờ worklog là phần phân bổ khi biên soạn, cần đối chiếu trước khi dùng làm nhật ký thực tế.

[Chi phí và hồ sơ kiểm kê](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/cost-cleanup.md) · [Minh chứng dọn tài nguyên](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/cleanup-20261231/README.md) · [Worklog tuần 4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-4.md) · [Report tuần 4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/report-week-4.md) · [Báo cáo Word](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/report/H%E1%BB%87%20th%E1%BB%91ng%20ch%E1%BA%A5m%20c%C3%B4ng%20b%E1%BA%B1ng%20th%E1%BA%BB%20RFIDQR%20v%C3%A0%20IoT.docx) · [Thông tin video](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/report/demo-video-link.md).
