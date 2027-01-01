# Hệ thống chấm công bằng thẻ RFID/QR và IoT

Đồ án cuối kỳ học phần **Điện toán đám mây**, xây dựng hệ thống chấm công tập trung theo kiến trúc serverless trên Amazon Web Services (AWS). Đầu đọc RFID/QR được mô phỏng bằng Python; dữ liệu được gửi qua MQTT đến AWS để xử lý, lưu trữ, tra cứu, xuất báo cáo và gửi cảnh báo.

**Trạng thái: Đã hoàn thành dự án.** Hệ thống đã được triển khai và kiểm thử trên AWS Academy Learner Lab. Ngày **31/12/2026**, nhóm đã sao lưu và dọn tài nguyên dự án; các endpoint demo cũ không còn hoạt động. Có thể xem video hoặc triển khai lại theo hướng dẫn bên dưới.

## Video demo và báo cáo

- **Video:** [Xem demo trên Google Drive](https://drive.google.com/file/d/1XJxug_MZ_UlNXx6vouzSH7-3xnJ5-8LZ/view?usp=drive_link).
- **Thông tin video:** [report/demo-video-link.md](report/demo-video-link.md).
- **Báo cáo cuối kỳ:** [Hệ thống chấm công bằng thẻ RFID/QR và IoT](report/Hệ%20thống%20chấm%20công%20bằng%20thẻ%20RFIDQR%20và%20IoT.docx).
- **Kết quả kiểm thử và minh chứng:** [Tổng hợp kiểm thử](docs/test-results.md) · [Minh chứng tuần 4](docs/evidence/week-4/README.md).

## Thành viên

| Thành viên | Họ và tên | MSSV |
| --- | --- | --- |
| TV1 | Nguyễn Đức Học | 24162039 |
| TV2 | Lê Đặng Hoàng Anh | 24162006 |

Chi tiết công việc và đóng góp được ghi trong [worklog](docs/worklog/) và các pull request của repository.

<a id="kế-hoạch-tuần-2"></a>
<a id="phần-triển-khai-tiếp-theo"></a>

## Chức năng đã hoàn thành

- **Mô phỏng đầu đọc RFID/QR:** Gửi lượt quét bằng dòng lệnh hoặc giao diện web cục bộ; mỗi sự kiện có mã định danh để đối chiếu kết quả trên AWS.
- **Chấm công theo ca:** Xác định ca sáng/chiều và trạng thái đúng giờ, đi muộn theo múi giờ Việt Nam (UTC+7).
- **Xử lý trường hợp đặc biệt:** Từ chối dữ liệu không hợp lệ, thẻ không tồn tại hoặc bị vô hiệu hóa; xử lý ngoài ca, ngày lễ và chống ghi nhận trùng trong cùng ngày/ca, kể cả đổi RFID sang QR của cùng nhân viên.
- **Quản trị có xác thực:** Đăng nhập/đăng xuất qua Cognito; API được bảo vệ bằng JWT và scope tương ứng.
- **Tra cứu chấm công:** Chọn tháng, tìm nhân viên, lọc trạng thái và phương thức RFID/QR trên dashboard.
- **Báo cáo tháng:** Tạo, xem trước và tải CSV 7 cột từ S3 riêng tư qua liên kết có hiệu lực 5 phút; hỗ trợ tháng không có dữ liệu.
- **Cảnh báo email:** Gửi SNS khi có bản ghi đi muộn mới hoặc phát hiện thẻ không tồn tại/bị vô hiệu hóa.
- **Theo dõi xử lý:** Ghi log JSON trên CloudWatch để đối chiếu sự kiện, bản ghi, thông báo và báo cáo.

## Kiến trúc hệ thống

![Kiến trúc hệ thống chấm công RFID/QR trên AWS](docs/architecture.drawio.png)

**Luồng chấm công:** Đầu đọc mô phỏng → MQTT trên TLS → IoT Core → IoT Rule → Lambda chấm công → DynamoDB; các trường hợp cần cảnh báo được gửi qua SNS.

**Luồng quản trị:** Trình duyệt → Cognito → API Gateway với JWT Authorizer → Lambda quản trị → DynamoDB hoặc Lambda báo cáo → S3. Trang đăng nhập được tải qua `GET /admin`; hai API dữ liệu yêu cầu access token và scope.

| Dịch vụ | Vai trò |
| --- | --- |
| AWS IoT Core | Nhận bản tin JSON trên topic `attendance/scans` và chuyển đến Lambda qua IoT Rule. |
| AWS Lambda | Chạy ba hàm: `attendance`, `admin_api` và `monthly_report`. |
| Amazon DynamoDB | Lưu thông tin nhân viên/thẻ trong `AttendanceCredentials` và lượt chấm công trong `AttendanceRecords`. |
| Amazon API Gateway | Cung cấp HTTP API cho giao diện quản trị, tra cứu và xuất báo cáo; kiểm soát truy cập bằng JWT Authorizer. |
| Amazon Cognito | Xác thực quản trị viên qua Authorization Code + PKCE, cung cấp token cho dashboard. |
| Amazon S3 | Lưu tệp HTML quản trị và CSV trong bucket riêng tư. Lambda trả HTML qua API; không sử dụng S3 website hosting. |
| Amazon SNS | Gửi email cảnh báo đi muộn và thẻ không hợp lệ. |
| Amazon CloudWatch | Lưu nhật ký và hỗ trợ kiểm tra luồng xử lý. |

Hệ thống sử dụng sáu dịch vụ cốt lõi ban đầu (IoT Core, Lambda, DynamoDB, API Gateway, S3, SNS), bổ sung Cognito cho xác thực và CloudWatch cho nhật ký. Xem [thiết kế kiến trúc](docs/architecture.md) và [sơ đồ draw.io](docs/architecture.drawio).

## Quy tắc chấm công và API

| Ca làm | Khoảng nhận chấm công (UTC+7) | Hạn đúng giờ |
| --- | --- | --- |
| Sáng | Từ 06:00 đến trước 11:00 | Đến hết thời điểm 07:05:00 |
| Chiều | Từ 12:00 đến trước 17:00 | Đến hết thời điểm 13:05:00 |

Sau hạn đúng giờ và còn trong ca, lượt quét được phân loại `LATE`. Mỗi nhân viên có một bản ghi cho mỗi ngày/ca; lượt trùng trả `DUPLICATE` và giữ nguyên bản ghi đầu tiên. Ngày lễ được cấu hình bằng `HOLIDAY_DATES`; lượt quét hợp lệ trong ca vào ngày lễ trả `HOLIDAY`, không ghi công và không gửi SNS đi muộn.

| Route | Chức năng | Bảo vệ |
| --- | --- | --- |
| `GET /admin` | Tải giao diện đăng nhập/quản trị | Công khai để tải HTML; dữ liệu được lấy qua API có xác thực. |
| `GET /attendance?month=YYYY-MM` | Tra cứu bản ghi theo tháng | JWT và scope `attendance-api/attendance.read`. |
| `POST /reports/monthly` | Tạo báo cáo CSV và lấy liên kết tải | JWT và scope `attendance-api/reports.write`. |

Chi tiết: [Thiết kế dữ liệu](docs/data-design.md) · [Quy tắc ca làm và ngày lễ](docs/shift-comparison.md) · [Đặc tả API](docs/api.md).

## Kết quả kiểm thử

Các kết quả dưới đây là những lần kiểm thử đã lưu trong hồ sơ dự án, trước khi dọn tài nguyên:

| Phạm vi | Kết quả và minh chứng |
| --- | --- |
| Kiểm thử tự động cục bộ | 51 test và 19 subtest đạt tại commit được ghi trong [kết quả hồi quy W4-01](docs/evidence/week-4/tv1-w4-01-test-results.md). |
| Hồi quy qua MQTT trên AWS | 18/18 ca đạt, gồm ca biên, ngày lễ, quét trùng, thiếu trường và chuyển ngày/tháng. Trường thời gian nghiệp vụ trong các payload này được mô phỏng. |
| Đầu đọc theo giờ thực | 6 lượt RFID/QR và CLI ngày 28/12/2026, đối chiếu CloudWatch và DynamoDB; có ảnh email thực nhận cho ca đi muộn và thẻ bị khóa. Xem [kiểm thử đầu đọc](docs/evidence/week-4/tv1-w4-07-test-results.md). |
| API và xác thực | Kiểm tra token hợp lệ đủ scope trả `200`; thiếu/sai/hết hạn token trả `401`; thiếu scope trả `403`. Xem [kết quả kiểm thử](docs/test-results.md). |
| Dashboard và CSV | Kiểm tra tìm kiếm, bộ lọc, tháng rỗng, xem trước/tải CSV và đối chiếu dữ liệu nguồn. Xem [minh chứng tuần 3](docs/evidence/week-3/). |
| Dọn tài nguyên | Xác nhận 23 tài nguyên trong danh sách kiểm tra không còn tồn tại; giữ tài nguyên dùng chung của Lab. Xem [nhật ký và ảnh sau dọn](docs/evidence/week-4/cleanup-20261231/README.md). |

Các kết quả phân biệt kiểm thử offline, Lambda Test, MQTT có thời gian mô phỏng và lượt quét theo đồng hồ thật. Không coi thông báo gửi MQTT thành công là bằng chứng Lambda đã ghi nhận chấm công.

## Triển khai lại và chạy thử

Môi trường sử dụng **Python 3.12**, AWS Academy Learner Lab tại **`us-east-1`** và IAM Role có sẵn **`LabRole`**. Do tài nguyên cũ đã được xóa, cần tạo lại tài nguyên và cập nhật endpoint, certificate, tên bucket, API và cấu hình Cognito trước khi chạy.

1. Làm theo [hướng dẫn triển khai toàn hệ thống](infra/README.md): credentials → S3/DynamoDB → SNS → Lambda chấm công → IoT Core → API Gateway/Cognito → giao diện và báo cáo.
2. Cấu hình đầu đọc theo [reader/README.md](reader/README.md), cập nhật thông tin thiết bị và chứng chỉ mới. Chạy từ thư mục gốc dự án:

   ```powershell
   .\.venv\Scripts\python.exe -X utf8 reader/local_server.py
   ```

3. Mở `http://127.0.0.1:8765`, chọn nhân viên và phương thức RFID/QR để gửi lượt quét. Đối chiếu `eventId` với CloudWatch/DynamoDB, sau đó đăng nhập trang quản trị ở URL của lần triển khai mới để tra cứu hoặc xuất CSV.

Giao diện local dùng giờ hiện tại của máy và chỉ xác nhận việc gửi MQTT; kết quả nghiệp vụ được xử lý trên AWS. Credentials, private key và mật khẩu phải được lưu riêng, không đưa vào Git.

## Cấu trúc repository

| Thư mục | Nội dung |
| --- | --- |
| [reader/](reader/) | Chương trình đầu đọc mô phỏng, web local và MQTT client. |
| [lambda/](lambda/) | Các hàm chấm công, API quản trị và báo cáo tháng. |
| [admin/](admin/) | Giao diện quản trị tích hợp Cognito. |
| [infra/](infra/) | Script và hướng dẫn triển khai, dữ liệu thử, công cụ kiểm tra AWS. |
| [tests/](tests/) | Kiểm thử tự động cho nghiệp vụ, báo cáo, cấu hình triển khai và reader local. |
| [docs/](docs/) | Kiến trúc, API, thiết kế dữ liệu, worklog và minh chứng. |
| [report/](report/) | Báo cáo cuối kỳ và liên kết video demo. |

## Phạm vi và hướng phát triển

Dự án sử dụng đầu đọc mô phỏng và dữ liệu thử, chưa tích hợp thiết bị RFID/camera QR vật lý, tính lương hoặc đầy đủ nghiệp vụ giờ vào/giờ ra. Việc tra thẻ hiện dùng DynamoDB Scan, phù hợp bộ dữ liệu mẫu; cần tối ưu cấu trúc tra cứu khi mở rộng. Kết quả kiểm thử hiện có chưa đánh giá tải lớn hoặc vận hành liên tục trong doanh nghiệp.

Hướng phát triển gồm tích hợp đầu đọc thực tế, lưu tạm và gửi lại khi mất kết nối, bổ sung chấm công giờ ra, quản lý nghỉ phép và kiểm thử nhiều thiết bị đồng thời.

## Tài liệu bổ sung

- [Kiến trúc hệ thống](docs/architecture.md) · [API và xác thực](docs/api.md) · [Thiết kế dữ liệu](docs/data-design.md).
- [Hướng dẫn triển khai](infra/README.md) · [Hướng dẫn reader](reader/README.md) · [Chi phí và dọn tài nguyên](docs/cost-cleanup.md).
- [Worklog tuần 1](docs/worklog/worklog-week-1.md) · [Tuần 2](docs/worklog/worklog-week-2.md) · [Tuần 3](docs/worklog/worklog-week-3.md) · [Tuần 4](docs/worklog/worklog-week-4.md).
- [Báo cáo tuần 4](docs/report-week-4.md) · [AI prompt tuần 4](docs/ai-prompt-week-4.md).
- [Minh chứng tuần 1](docs/evidence/week-1/) · [Tuần 2](docs/evidence/week-2/) · [Tuần 3](docs/evidence/week-3/) · [Tuần 4](docs/evidence/week-4/README.md).
