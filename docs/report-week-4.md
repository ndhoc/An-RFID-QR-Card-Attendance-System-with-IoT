# Báo cáo tuần 4 — Hệ thống chấm công bằng thẻ RFID/QR và IoT

**Sinh viên:** Nguyễn Đức Học · **MSSV:** 24162039  
**Thành viên cùng nhóm:** Lê Đặng Hoàng Anh · **MSSV:** 24162006  
**Giai đoạn tổng kết:** 27/12/2026–01/01/2027.

Nhóm em chào thầy. Trong tuần 4, nhóm em hoàn thiện giao diện mô phỏng đầu đọc, kiểm thử hồi quy luồng chấm công và kiểm tra lại trang quản trị, đăng nhập, tra cứu, xuất CSV. Nhóm cũng tổng hợp chi phí, sao lưu và dọn tài nguyên AWS, hoàn thiện báo cáo cuối kỳ, video demo và hồ sơ bàn giao. Báo cáo Word cuối kỳ sẽ được đính kèm riêng trên hệ thống nộp bài của trường.

[README dự án](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/README.md) · [Kết quả kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md) · [Worklog tuần 4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-4.md) · [Video demo](https://drive.google.com/file/d/1XJxug_MZ_UlNXx6vouzSH7-3xnJ5-8LZ/view?usp=drive_link)

## 1. Hoàn thiện giao diện mô phỏng đầu đọc RFID/QR

Em bổ sung giao diện điểm danh chạy trên localhost để thuận tiện thao tác và trình diễn. Giao diện cho phép chọn nhân viên từ DynamoDB, chọn RFID hoặc QR và nhập mã thủ công. Python gọi chương trình reader để gửi sự kiện MQTT bằng chứng chỉ thiết bị; trình duyệt không chứa private key hoặc AWS credentials. [Giao diện](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/reader/index.html) · [Server local](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/reader/local_server.py) · [Hướng dẫn chạy](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/reader/README.md).

Ngày 28/12/2026, nhóm kiểm thử sáu lượt theo đồng hồ thật, gồm RFID/QR đi muộn, quét trùng sau 5 giây, thẻ bị khóa, mã không tồn tại và reader CLI. Kết quả trên CloudWatch và DynamoDB khớp eventId; có đúng hai bản ghi chấm công mới của hai nhân viên. Các lượt trùng và thẻ lỗi không tạo thêm bản ghi. Nhóm lưu ảnh email thực nhận cho trường hợp emp-001 đi muộn và thẻ bị khóa. [Kết quả kiểm thử đầu đọc](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-07-test-results.md) · [Dashboard đối chiếu](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-07-admin.jpg) · [DynamoDB](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-07-dynamodb.jpg).

Giao diện local chỉ xác nhận đã gửi MQTT. Nhóm dùng eventId để kiểm tra kết quả nghiệp vụ trên AWS, không suy diễn thông báo gửi thành công là đã chấm công thành công.

## 2. Kiểm thử hồi quy luồng chấm công

Em thực hiện hồi quy trên Lab chính TV1 tại `us-east-1`, đối chiếu mã Lambda với commit `45d4623` và kiểm tra các ca biên, ngày lễ, quét trùng, chuyển ngày/tháng và dữ liệu thiếu trường.

| Phương pháp | Phạm vi và kết quả |
| --- | --- |
| Kiểm thử offline, AWS được mô phỏng trong test | 51 test và 19 subtest đạt tại phiên bản được ghi trong hồ sơ hồi quy. |
| Gửi bản tin MQTT mới đến AWS | 18/18 ca đạt; trường `scannedAt` dùng thời gian nghiệp vụ mô phỏng. |
| Đối chiếu lượt theo giờ thật | Dẫn lại sáu lượt ngày 28/12 của W4-07, không tính thành sáu lượt chạy mới. |

Các ca mới ghi đúng chín bản ghi thử cho emp-004. Quét trùng giữ nguyên bản ghi đầu; ngoài ca, ngày lễ và dữ liệu thiếu trường không tạo bản ghi mới. Bốn ca đi muộn có mã SNS nhận bản tin; nhóm chưa đối chiếu riêng email của bốn lượt này nên không ghi nhận chúng là email đã thực nhận. Không phát hiện lỗi chặn demo trong phạm vi các ca đã thử. [Ma trận expected/actual](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-01-test-results.md) · [JSON kết quả AWS](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-01-regression.json) · [Kết quả offline](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-01-offline-tests.txt).

## 3. Kiểm thử API, Cognito, trang quản trị và CSV

Bạn Hoàng Anh kiểm tra lại giao diện và các chức năng quản trị trên môi trường triển khai của TV2, đồng thời bổ sung bộ 12 ảnh trong commit `0d5eecf`, được tích hợp qua PR #79.

| Nhóm kiểm tra | Kết quả và minh chứng |
| --- | --- |
| Chưa đăng nhập, mật khẩu sai, đăng nhập thành công | Có ảnh các trạng thái tương ứng. [Chưa đăng nhập](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-not-logged-in.png) · [Mật khẩu sai](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-wrong-password.png) · [Đăng nhập thành công](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-logged-in.png). |
| Đăng xuất | Giao diện trở về trạng thái yêu cầu đăng nhập. [Sau đăng xuất](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-after-log-out.png). |
| Tra cứu dữ liệu và tháng rỗng | Lưu kết quả có dữ liệu và kết quả không có bản ghi. [Tra cứu](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-get-attendance.png) · [Tháng rỗng](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-get-empty-attendance.png). |
| Xuất, tải và mở CSV | Lưu ảnh tạo báo cáo, tải và mở tệp. [Xuất CSV](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-export-csv.png) · [Mở CSV](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-open-downloaded-csv.png). |
| Liên kết tải hết hạn | Kiểm tra kết quả khi truy cập presigned URL đã hết hiệu lực. [Ảnh đối chiếu](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-download-csv-out-of-time.png). |
| Phiên đăng nhập và token | Lưu ảnh thông tin token phía trình duyệt và thao tác thu hồi phiên. [Token](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-the-stateless-token.png) · [Thu hồi phiên](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv2-w4-02-revoke-session-tokens.png). |

Kết quả kiểm thử quyền truy cập API bằng Postman từ bộ nghiệm thu trước đó được dẫn lại trong [tài liệu kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md): token hợp lệ đủ scope trả `200`, thiếu/sai/hết hạn token trả `401`, thiếu scope trả `403`. Nhóm không tính các kết quả này thành lượt kiểm thử mới chỉ vì đưa lại vào báo cáo tuần 4. Việc đăng xuất hoặc thu hồi phiên cũng không được dùng riêng làm bằng chứng mọi JWT đã phát hành đều mất hiệu lực ngay tại API Gateway.

## 4. Chi phí, sao lưu và dọn tài nguyên AWS

Ngày 28/12/2026, em kiểm kê tài nguyên, kiểm tra tag, lưu dữ liệu và chụp Cost Explorer cùng ngân sách Learner Lab. Cost Explorer ghi nhận tổng `UnblendedCost` là **0,0125872908 USD**, cờ `Estimated=true`, trong kỳ từ 01/12 đến trước 29/12/2026. Đây là số liệu toàn tài khoản tại thời điểm kiểm tra, chưa phân bổ riêng cho dự án và không phải hóa đơn cuối kỳ. [Hồ sơ chi phí](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/cost-cleanup.md) · [Ảnh Cost Explorer](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/tv1-w4-03-cost-explorer.jpg).

Ngày 31/12/2026, nhóm hoàn tất sao lưu và dọn tài nguyên bằng Boto3 có AI hỗ trợ. Bản sao gồm dữ liệu DynamoDB, đối tượng S3, mã Lambda, cấu hình và log; bản sao thứ hai được kiểm tra SHA-256 trên cùng máy. Kiểm tra sau dọn xác nhận **23 tài nguyên trong danh sách không còn tồn tại**, giữ nguyên `LabRole`, Default VPC và tài nguyên dùng chung của Lab. [Nhật ký và ảnh minh chứng](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/cleanup-20261231/README.md) · [Kết quả xác minh](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/cleanup-20261231/verification.json).

Các endpoint demo cũ hiện không còn hoạt động. Việc xem lại dự án sử dụng video và minh chứng đã lưu; nếu cần chạy lại hệ thống, nhóm thực hiện theo [hướng dẫn triển khai](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/infra/README.md).

## 5. Báo cáo cuối kỳ và video demo

Em và bạn Hoàng Anh hoàn thiện báo cáo Word, tổng hợp phần tổng quan, kiến trúc, triển khai, bảo mật, kiểm thử, chi phí, dọn tài nguyên, phân công, khai báo AI và hướng phát triển. Bản cập nhật của TV1 được ghi trong PR #78; TV2 tiếp tục hoàn thiện báo cáo trong commit `6366293`, PR #80. [Báo cáo Word trong repository](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/report/H%E1%BB%87%20th%E1%BB%91ng%20ch%E1%BA%A5m%20c%C3%B4ng%20b%E1%BA%B1ng%20th%E1%BA%BB%20RFIDQR%20v%C3%A0%20IoT.docx).

**Báo cáo Word cuối kỳ sẽ được nhóm đính kèm trực tiếp trên hệ thống nộp bài của trường**, cùng nội dung báo cáo tuần 4 và hồ sơ AI prompt. Video được bàn giao bằng liên kết Google Drive và lưu trong repository tại [report/demo-video-link.md](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/report/demo-video-link.md).

**Video demo:** [Xem hệ thống chấm công RFID/QR và IoT](https://drive.google.com/file/d/1XJxug_MZ_UlNXx6vouzSH7-3xnJ5-8LZ/view?usp=drive_link).

Đầu đọc trong dự án được mô phỏng bằng chương trình, các thành phần đám mây được triển khai và kiểm thử trên AWS. Các ca sử dụng thời gian mô phỏng được phân biệt trong tài liệu. README chính đã được cập nhật thành bản tổng kết, có liên kết báo cáo, video, minh chứng và hướng dẫn triển khai lại.

## 6. Nội dung worklog và phân công

Các bảng dưới đây tổng hợp từ [worklog tuần 4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-4.md). Tổng thời lượng theo bảng là **TV1: 11 giờ**, **TV2: 8 giờ**, cả nhóm **19 giờ**. Các khung giờ trong worklog được phân bổ khi biên soạn bản nháp và cần đối chiếu với thời gian làm việc trước khi nộp.

### TV1 — Nguyễn Đức Học

| Ngày | Bắt đầu | Kết thúc | Nội dung công việc | Kết quả chính | Tổng giờ |
| --- | --- | --- | --- | --- | ---: |
| 27/12/2026 | 19:00 | 21:00 | W4-07: xây dựng giao diện mô phỏng đầu đọc trên localhost. | Chọn nhân viên, RFID/QR, nhập mã và gửi MQTT qua Python. | 2 |
| 28/12/2026 | 07:30 | 09:00 | W4-07: kiểm thử đầu đọc theo giờ thực và đối chiếu AWS. | Sáu lượt có eventId; đối chiếu CloudWatch, DynamoDB, dashboard và hai email thực nhận. | 1,5 |
| 28/12/2026 | 09:00 | 10:30 | W4-01: hồi quy luồng chấm công và các ca biên. | 18/18 ca MQTT mới đạt; bộ test offline đạt 51 test và 19 subtest. | 1,5 |
| 28/12/2026 | 10:30 | 11:30 | W4-03: kiểm kê, chi phí và lưu minh chứng. | Có inventory, bản sao dữ liệu, manifest và ảnh chi phí/ngân sách. | 1 |
| 28/12/2026 | 14:00 | 15:30 | W4-04: biên soạn và cập nhật báo cáo cuối kỳ. | Tổng hợp kiến trúc, triển khai và minh chứng vào báo cáo Word. | 1,5 |
| Tuần 4 — ngày quay cần xác nhận | 19:00 | 20:30 | W4-06: chuẩn bị và hoàn thiện video demo. | Có liên kết video bàn giao; ngày thêm liên kết không được dùng làm ngày quay. | 1,5 |
| 31/12/2026 | 20:45 | 21:45 | W4-03: sao lưu, dọn tài nguyên và lưu ảnh kết quả. | Xác minh 23 tài nguyên không còn; giữ tài nguyên dùng chung. | 1 |
| 01/01/2027 | 08:00 | 09:00 | W4-05/W4-06: README tổng kết, liên kết video và worklog. | Cập nhật hồ sơ bàn giao và worklog hai thành viên. | 1 |
| | | | **Tổng giờ TV1** | | **11** |

### TV2 — Lê Đặng Hoàng Anh

| Ngày | Bắt đầu | Kết thúc | Nội dung công việc | Kết quả chính | Tổng giờ |
| --- | --- | --- | --- | --- | ---: |
| 29/12/2026 | 08:00 | 09:30 | W4-02: kiểm thử đăng nhập và đăng xuất. | Lưu ảnh chưa đăng nhập, mật khẩu sai, đăng nhập đúng và sau đăng xuất. | 1,5 |
| 29/12/2026 | 09:30 | 10:30 | W4-02: kiểm thử tra cứu và tháng không có dữ liệu. | Có ảnh dữ liệu chấm công và tháng rỗng. | 1 |
| 29/12/2026 | 10:30 | 12:00 | W4-02: kiểm thử CSV và liên kết hết hạn. | Lưu ảnh tạo, tải, mở CSV và URL hết hiệu lực. | 1,5 |
| 29/12/2026 | 13:30 | 14:30 | W4-02: kiểm tra phiên/token và tổng hợp minh chứng. | Hoàn thiện bộ 12 ảnh trong PR #79. | 1 |
| 01/01/2027 | 09:00 | 12:00 | W4-05: hoàn thiện nội dung và trình bày báo cáo cuối kỳ. | Cập nhật báo cáo Word, tích hợp qua PR #80. | 3 |
| | | | **Tổng giờ TV2** | | **8** |

Nhóm sử dụng Python/Boto3, pytest, MQTT, AWS Console, Postman, Git/GitHub và Word để triển khai, kiểm thử và hoàn thiện hồ sơ. Ngày 29/12 của phần TV2 được tổng hợp theo ngày commit bộ ảnh; ngày quay video cần đối chiếu với nhật ký quay.

## 7. Sử dụng AI để hỗ trợ công việc

**Công cụ và model theo khai báo của nhóm: Gemini Hydrogen.** Nội dung trao đổi được biên soạn lại thành ba nhóm prompt trong [AI prompt tuần 4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/ai-prompt-week-4.md), theo cấu trúc của tuần 3.

| Nhóm prompt | AI hỗ trợ | Cách nhóm kiểm tra và hoàn thiện |
| --- | --- | --- |
| Prompt 1: đầu đọc local và hồi quy chấm công | Hỗ trợ cấu trúc giao diện, checklist, payload ca biên và cách đối chiếu sự kiện. | Đối chiếu chương trình reader, kết quả test, log AWS, DynamoDB và ảnh email của các ca tương ứng. |
| Prompt 2: API, Cognito và CSV | Gợi ý kiểm thử đăng nhập, tra cứu, xuất CSV, token và URL hết hạn. | Kiểm tra trên môi trường từng thành viên, lưu phản hồi và ảnh; phân biệt kết quả mới với minh chứng từ tuần 3. |
| Prompt 3: chi phí, dọn tài nguyên và hồ sơ tổng kết | Hỗ trợ tổng hợp tài nguyên, tự động hóa sao lưu/dọn, sắp xếp ảnh, worklog, README và nội dung báo cáo. | Kiểm tra danh sách tài nguyên, bản sao và phản hồi AWS; giữ tài nguyên dùng chung; rà soát báo cáo với mã nguồn và minh chứng. |

Nhóm phân biệt phần AI hỗ trợ soạn thảo, tự động hóa với phần sinh viên kiểm tra và quyết định sử dụng. Các kết quả kỹ thuật được dẫn tới hồ sơ thực nghiệm; không dùng nội dung AI tạo ra làm bằng chứng hệ thống đã hoạt động hoặc video đã được kiểm tra quyền truy cập. Nhóm chịu trách nhiệm rà soát nội dung trước khi nộp.

## 8. Hồ sơ bàn giao và nội dung nộp bài

| Hồ sơ | Hình thức bàn giao |
| --- | --- |
| Báo cáo tuần 4 | Nội dung báo cáo này, có kết quả, worklog và khai báo AI. |
| Báo cáo tổng kết đồ án | Đính kèm file Word trực tiếp trên hệ thống nộp bài của trường. |
| AI prompt tuần 4 | [docs/ai-prompt-week-4.md](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/ai-prompt-week-4.md), gồm prompt, nội dung AI hỗ trợ và phần nhóm hoàn thiện. |
| Video demo | [Google Drive](https://drive.google.com/file/d/1XJxug_MZ_UlNXx6vouzSH7-3xnJ5-8LZ/view?usp=drive_link). |
| Mã nguồn và hướng dẫn | [Repository GitHub](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT), README và tài liệu triển khai. |
| Minh chứng kiểm thử, chi phí và dọn tài nguyên | [Danh mục tuần 4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/README.md), [bộ minh chứng sau dọn](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-4/cleanup-20261231/README.md). |

Qua tuần 4, nhóm đã hoàn thành các chức năng trong phạm vi đề tài, lưu kết quả kiểm thử và hoàn thiện hồ sơ tổng kết. Hệ thống hiện sử dụng đầu đọc mô phỏng và dữ liệu thử, chưa đánh giá tải lớn hoặc tích hợp thiết bị vật lý. Hướng phát triển tiếp theo là đầu đọc thực tế, lưu tạm khi mất kết nối, bổ sung giờ ra và mở rộng nghiệp vụ quản lý nhân sự.
