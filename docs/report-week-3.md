# Báo cáo tuần 3 — Hệ thống chấm công bằng thẻ RFID/QR và IoT

**Sinh viên:** Nguyễn Đức Học · **MSSV:** 24162039  
**Thành viên cùng nhóm:** Lê Đặng Hoàng Anh · **MSSV:** 24162006

Nhóm em chào thầy. Trong tuần 3, nhóm em hoàn thiện API và trang quản trị, tích hợp đăng nhập Cognito, bảo vệ API bằng JWT authorizer, bổ sung cảnh báo SNS và theo dõi xử lý trên CloudWatch. Nhóm cũng bổ sung xử lý ngày lễ, kiểm thử các mốc thời gian biên, cập nhật sơ đồ kiến trúc và hướng dẫn triển khai lại trên AWS Academy Learner Lab. [README dự án](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/README.md) · [Kết quả kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md) · [Worklog tuần 3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-3.md)

## 1. API quản trị, giao diện và báo cáo CSV

Bạn Hoàng Anh phát triển Lambda `admin_api`, script triển khai và giao diện `admin/index.html`. API gồm `GET /admin` để tải giao diện, `GET /attendance?month=YYYY-MM` để truy vấn DynamoDB và `POST /reports/monthly` để tạo báo cáo. Lambda `monthly_report` tạo CSV trên S3 riêng tư; `admin_api` trả presigned URL có hiệu lực 5 phút cho trang quản trị. [Đặc tả API](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/api.md) · [Hướng dẫn triển khai](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/infra/README.md)

Em triển khai và kiểm thử tìm kiếm nhân viên, lọc trạng thái, phương thức RFID/QR, kết hợp bộ lọc và tháng không có dữ liệu. Nhóm đối chiếu nội dung xem trước, tệp CSV tải về và dữ liệu DynamoDB. CSV có bảy cột: `employee_id`, `date`, `shift`, `check_in_time_vn`, `status`, `credential_type`, `device_id`. [Dashboard](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/w3-03-tv1-01-dashboard.jpg) · [Xem trước CSV](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/w3-03-tv1-13-csv-preview.jpg) · [CSV đối chiếu](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/w3-03-tv1-attendance-2026-12.csv)

## 2. Đăng nhập Cognito và bảo vệ API

Nhóm bổ sung **Amazon Cognito** bên cạnh sáu dịch vụ AWS ban đầu. Trang quản trị sử dụng Authorization Code + PKCE và gửi access token khi gọi API. Route `GET /admin` được giữ công khai để tải giao diện; hai route dữ liệu được bảo vệ tại API Gateway bằng JWT authorizer và scope tương ứng.

| Trường hợp kiểm thử hai API | Kết quả thực tế |
| --- | --- |
| Token hợp lệ và đủ scope | `200 OK` |
| Không gửi token | `401 Unauthorized` |
| Token sai hoặc hết hạn | `401 Unauthorized` |
| Token hợp lệ nhưng thiếu scope | `403 Forbidden` |

Bạn Hoàng Anh tích hợp Cognito, đăng nhập/đăng xuất và cập nhật script triển khai. Em hoàn thiện cấu hình scope, kiểm thử giao diện và gọi trực tiếp hai API bằng Postman. Script triển khai lại giữ JWT authorizer hiện có. [Hướng dẫn và ma trận kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/cognito-tv1-setup.md) · [Đăng nhập thành công](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-04-login-success-dashboard.png) · [Token hợp lệ](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-04-attendance-valid-token-200.png) · [Thiếu scope](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-04-attendance-missing-scope-403.png) · [Triển khai lại](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-04-redeploy-preserves-auth.png)

## 3. Cảnh báo SNS và theo dõi CloudWatch

Lambda chấm công gửi email SNS khi ghi mới một lượt `LATE`, khi mã thẻ không tồn tại (`UNKNOWN_CREDENTIAL`) hoặc thẻ bị vô hiệu hóa (`INACTIVE_CREDENTIAL`). Các lượt thẻ lỗi không được ghi vào bảng chấm công. Nhóm đối chiếu thông báo với trạng thái, nhân viên, ca, thời gian và mã sự kiện hoặc khóa bản ghi. [Kết quả SNS đi muộn](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/issue-16-late-alerts.md) · [Email RFID không tồn tại](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-07-unknown-rfid-email.png) · [Email QR không tồn tại](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-07-unknown-qr-email.png) · [Email thẻ inactive](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-07-inactive-email.png)

CloudWatch ghi log JSON với eventId, deviceId, Request ID và trạng thái xử lý. Với W3-05, reader chạy giờ thực ngoài ca trả `OUTSIDE_SHIFT`; lượt đi muộn dùng payload thời gian mô phỏng gửi qua MQTT test client. Nhóm đối chiếu lượt mô phỏng này xuyên suốt CloudWatch, DynamoDB, email SNS và dòng CSV. [Log thành công](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-05-cloudwatch-success.png) · [DynamoDB](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-05-dynamodb-record.png) · [CSV](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-05-attendance-2026-12.csv)

## 4. Xử lý ngày lễ và các trường hợp biên

Bạn Hoàng Anh bổ sung biến môi trường `HOLIDAY_DATES`, unit test và payload mẫu. Em triển khai với `HOLIDAY_DATES=2027-01-01`, chạy bộ 12 ca trực tiếp bằng Lambda Test trên AWS Console và lưu ảnh kết quả.

| Nhóm ca | Kết quả kiểm thử |
| --- | --- |
| Ngày lễ đúng giờ, đi muộn | `HOLIDAY`; không có bản ghi chấm công cho hai ca ngày lễ. |
| Ngoài ca vào ngày lễ | `OUTSIDE_SHIFT`. |
| Chuyển ngày/tháng UTC+7 | Xác định đúng ngày Việt Nam, `monthKey` và `recordKey`. |
| Quét lại sau 5 giây | `DUPLICATE`; DynamoDB giữ `eventId` và `checkIn` của lượt đầu. |
| Trước 06:00 và 12:00 một giây | `OUTSIDE_SHIFT`. |
| Đúng 06:00 và 12:00 | `ON_TIME`. |
| Đi muộn ngày thường | `LATE`, có bản ghi mới và nhận email SNS tương ứng. |

Bộ Console đạt **12/12 ca PASS**, có Request ID và ảnh minh chứng cho từng ca. Bộ test trên commit `8fecebe` đạt **39 passed, 19 subtests passed**. Khi kiểm tra lại sau khi mở phiên Learner Lab mới, cấu hình Lambda, dữ liệu DynamoDB và log các ca Console vẫn còn đúng. [Chi tiết các ca](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md#w3-08--issue-57-lambda-test-trên-aws-console-24122026) · [CloudWatch đủ 12 kết quả](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-08-console-cloudwatch-12-cases.jpg) · [Bản ghi đầu được giữ nguyên](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-08-console-dynamodb-duplicate.jpg) · [Email SNS nhận thực tế](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-3/tv1-w3-08-console-sns-email.jpg)

Nhóm bổ sung [bảng so sánh logic tính ca](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/shift-comparison.md), cập nhật [tài liệu kiến trúc](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.md), [sơ đồ draw.io](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.drawio) và [ảnh sơ đồ](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.drawio.png) để thể hiện các chức năng tuần 3, bao gồm Cognito và JWT authorizer. TV1 và TV2 thực hành trên Learner Lab riêng; minh chứng được ghi theo từng thành viên.

## 5. Nội dung worklog và phân công

Các bảng sau tổng hợp nội dung từ [worklog tuần 3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-3.md). Thời lượng là **ước tính theo khối lượng công việc**; tổng TV1 là **11 giờ**, TV2 là **11 giờ**, cả nhóm là **22 giờ**.

### TV1 — Nguyễn Đức Học

| Ngày | Nội dung công việc | Kết quả chính | Giờ ước tính |
| --- | --- | --- | ---: |
| 19/12/2026 | W3-01: cấu hình SNS, triển khai thông báo đi muộn và kiểm tra quét trùng. | Có email cho lượt `LATE` mới; quét trùng không ghi đè và không gửi thêm email. | 1 |
| 22/12/2026 | W3-02: triển khai API quản trị và báo cáo trên Learner Lab. | API đọc được DynamoDB, tạo và tải được CSV từ S3. | 1 |
| 24/12/2026 | W3-03: kiểm thử dashboard, bộ lọc, tháng rỗng và CSV. | Dữ liệu giao diện, phần xem trước và CSV khớp nguồn. | 1.5 |
| 24/12/2026 | W3-04: hoàn thiện scope, kiểm thử Cognito và hai API bằng Postman. | Kiểm tra đăng nhập/đăng xuất, các mã 200/401/403 và triển khai lại. | 2 |
| 24/12/2026 | W3-05: bổ sung log, kiểm thử tích hợp và đối chiếu các dịch vụ. | Tra được eventId/Request ID, bản ghi DynamoDB, email và dòng CSV. | 1.5 |
| 24/12/2026 | W3-06: hoàn thiện hướng dẫn triển khai lại hệ thống. | Có hướng dẫn tài nguyên, biến môi trường, quyền, Cognito và reader. | 1 |
| 24/12/2026 | W3-07: bổ sung và kiểm thử SNS cảnh báo thẻ lỗi. | RFID/QR không tồn tại và thẻ inactive gửi cảnh báo, không ghi công. | 1 |
| 24/12/2026 | W3-08: triển khai ngày lễ, chạy Lambda Test và lưu minh chứng. | 12/12 ca PASS; đối chiếu Lambda, DynamoDB, CloudWatch và SNS. | 1.5 |
| 25/12/2026 | Kiểm tra lại Lab và chạy kiểm thử hồi quy. | Cấu hình/dữ liệu còn đúng; bộ test đạt 39 passed, 19 subtests passed. | 0.5 |
| | **Tổng TV1** | | **11** |

### TV2 — Lê Đặng Hoàng Anh

| Ngày | Nội dung công việc | Kết quả chính | Giờ ước tính |
| --- | --- | --- | ---: |
| 22/12/2026 | W3-02: viết Lambda API và script triển khai. | Có ba route quản trị, tra cứu và báo cáo, cùng script cấu hình tài nguyên. | 3 |
| 24/12/2026 | W3-03: xây dựng dashboard và tích hợp CSV. | Có tìm kiếm, bộ lọc, xuất, xem trước và tải CSV. | 2 |
| 24/12/2026 | W3-04: tích hợp Cognito, JWT authorizer và cập nhật script. | Dashboard đăng nhập/đăng xuất, gửi access token và gọi API được bảo vệ. | 2 |
| 24/12/2026 | W3-08: xử lý ngày lễ, bổ sung unit test và payload mẫu. | Có nhánh `HOLIDAY` và test ngày lễ, UTC+7, chống trùng, bắt đầu ca. | 1.5 |
| 25/12/2026 | W3-09: lập bảng so sánh, chuẩn bị dữ liệu/payload và minh chứng trên Lab riêng. | Có bảng UTC/UTC+7, kết quả đối chiếu, ảnh và payload các mốc biên. | 1.5 |
| 25/12/2026 | W3-09: cập nhật README, tài liệu và sơ đồ kiến trúc. | Bổ sung Cognito/JWT authorizer và các chức năng tuần 3. | 1 |
| | **Tổng TV2** | | **11** |

Nhóm dùng AWS Console, Python/Boto3, pytest, Postman, Git/GitHub và draw.io cho công việc triển khai, kiểm thử và tài liệu. Ngày của các mục TV2 được tổng hợp theo mốc hoàn tất PR như trong worklog.

## 6. Sử dụng AI để hỗ trợ công việc

Trong phiên hỗ trợ tuần 3, em sử dụng **Gemini Hydrogen** để hỗ trợ chuẩn bị công việc và tổng hợp kết quả. Ba nhóm prompt được ghi trong AI prompt tuần 3:

| Nhóm prompt | AI hỗ trợ | Cách nhóm hoàn thiện |
| --- | --- | --- |
| Prompt 1: API, dashboard và Cognito | Gợi ý checklist giao diện, trường hợp token/scope và cách đối chiếu CSV. | Dùng phản hồi Postman, dữ liệu DynamoDB/S3 và ảnh giao diện để ghi kết quả thực tế. |
| Prompt 2: ngày lễ và ca biên | Hỗ trợ chuẩn bị payload UTC, kết quả mong đợi, truy vấn log và danh sách ảnh. | Hoàn thành bộ 12 ca bằng Lambda Test, đối chiếu dữ liệu và email, lưu ảnh trực tiếp từ AWS Console. |
| Prompt 3: worklog, README và báo cáo | Hỗ trợ phân nhóm công việc, tổng hợp thời lượng ước tính, rà liên kết và soạn nội dung tài liệu/PR. | Chọn nội dung theo issue, mã nguồn, PR đã hoàn thành và minh chứng của hai thành viên. |

Các gợi ý của AI được đối chiếu với trạng thái thực tế trên AWS và dữ liệu trong repository. Khi tổng hợp minh chứng ngày lễ, em yêu cầu dùng ảnh AWS Console thay cho bảng kết quả local. Khi rà kịch bản seed, nhóm phân biệt kết quả `DUPLICATE` do bản ghi đã có với lỗi tính ca của Lambda. Nội dung AI được dùng để hỗ trợ chuẩn bị, đối chiếu và trình bày; kết quả nghiệm thu trong báo cáo dẫn tới các minh chứng tương ứng.

## 7. Khó khăn và kế hoạch tuần 4

Credentials của Learner Lab hết hạn theo phiên nên việc kiểm tra lại bắt đầu bằng cập nhật credentials và xác nhận tài khoản, region. Dữ liệu thử cũng có thể đã tồn tại ở cùng nhân viên/ngày/ca, làm Lambda trả `DUPLICATE`; vì vậy bộ nghiệm thu TV1 dùng ngày chưa có bản ghi cho các ca cần ghi mới. Các lượt dùng thời gian mô phỏng được ghi rõ trong tài liệu kiểm thử.

Trong tuần 4, nhóm dự kiến kiểm thử và sửa lỗi luồng reader–IoT–Lambda–SNS, kiểm thử hồi quy API/admin/CSV, kiểm tra chi phí và tài nguyên AWS, hoàn thiện báo cáo cuối kỳ và quay video demo. Kết quả tuần 3, worklog và minh chứng là cơ sở chuẩn bị cho các công việc này.

## 8. Minh chứng đính kèm trên hệ thống nộp bài

Nhóm em đính kèm 9 ảnh tiêu biểu cùng nội dung báo cáo tuần 3. Các ảnh được đánh số để thuận tiện đối chiếu; liên kết GitHub trong báo cáo cung cấp tài liệu và minh chứng chi tiết hơn.

| STT | Tên file đính kèm | Nội dung và kết quả |
| --- | --- | --- |
| 01 | `01-dashboard-dang-nhap.png` | Trang quản trị hiển thị dữ liệu sau khi đăng nhập Cognito thành công. |
| 02 | `02-xem-truoc-csv.jpg` | Xem trước nội dung báo cáo CSV trên giao diện quản trị. |
| 03 | `03-api-thieu-token-401.png` | API từ chối yêu cầu không có token với HTTP `401 Unauthorized`. |
| 04 | `04-api-thieu-scope-403.png` | API từ chối token thiếu scope với HTTP `403 Forbidden`. |
| 05 | `05-lambda-ngay-le-holiday.jpg` | Lambda Test trả `HOLIDAY` cho lượt quét hợp lệ vào ngày lễ. |
| 06 | `06-dynamodb-giu-ban-ghi-dau.jpg` | DynamoDB giữ nguyên eventId và checkIn của lượt đầu sau khi quét trùng. |
| 07 | `07-cloudwatch-12-ca-kiem-thu.jpg` | CloudWatch hiển thị đủ 12 kết quả của bộ kiểm thử ngày lễ và ca biên. |
| 08 | `08-email-canh-bao-the-loi.png` | Email SNS cảnh báo lượt quét RFID không tồn tại. |
| 09 | `09-email-thong-bao-di-muon.jpg` | Email SNS đi muộn khớp nhân viên, ca, checkIn và recordKey của ca thử. |
