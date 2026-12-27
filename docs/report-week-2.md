# Báo cáo tuần 2 — Hệ thống chấm công bằng thẻ RFID/QR và IoT

**Sinh viên:** Nguyễn Đức Học · **MSSV:** 24162039  
**Thành viên cùng nhóm:** Lê Đặng Hoàng Anh · **MSSV:** 24162006

Nhóm em chào thầy. Trong tuần 2, nhóm em chuyển từ bản thiết kế sang luồng chấm công có thể chạy thử trên AWS Academy Learner Lab. Đầu đọc mô phỏng gửi sự kiện RFID/QR qua MQTT, IoT Rule gọi Lambda, Lambda tra mã và ghi kết quả vào DynamoDB. Nhóm cũng tạo báo cáo CSV tháng trên S3 và kiểm thử các trường hợp đúng giờ, đi muộn, quét trùng, mã sai, ngoài ca và thẻ vô hiệu hóa. [README dự án](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/README.md) · [Kết quả kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md)

## 1. Triển khai luồng chấm công

Nhóm tạo hai bảng `AttendanceCredentials` và `AttendanceRecords`, sau đó nạp dữ liệu mẫu cho năm nhân viên. Bảng bản ghi dùng `monthKey` làm partition key và `recordKey` làm sort key. Cách đặt khóa này cho phép truy vấn các lượt chấm công theo tháng và nhận diện lượt quét trùng trong cùng ngày, cùng ca. [Thiết kế dữ liệu](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/data-design.md) · [Script hạ tầng](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/infra/README.md)

Đầu đọc mô phỏng trong `reader/reader.py` gửi payload gồm `eventId`, `deviceId`, `credentialType`, `credentialId` và `scannedAt` tới topic `attendance/scans`. Rule `attendance_scans_to_lambda` chuyển bản tin sang Lambda `rfid-qr-attendance-processor`. Lambda tra `AttendanceCredentials`, đổi thời gian UTC sang giờ Việt Nam, xác định ca và trạng thái rồi ghi vào `AttendanceRecords`. [Hướng dẫn đầu đọc](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/reader/README.md) · [Hướng dẫn Lambda](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/lambda/README.md) · [Cấu hình IoT Rule](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/infra/iot-rule.json)

Trên Learner Lab của em, rule ở trạng thái Active. Em nhập bản tin RFID vào MQTT test client, sau đó truy vấn được bản ghi `emp-001#2026-12-19#MORNING` trong DynamoDB. [Ảnh rule](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/tv1-mqtt-iot-rule.png) · [Payload MQTT](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/tv1-mqtt-publish.png) · [Bản ghi DynamoDB](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/tv1-mqtt-dynamodb-record.png)

## 2. Báo cáo CSV tháng

Bạn Hoàng Anh viết `lambda/monthly_report.py` và unit test. Hàm truy vấn `AttendanceRecords` theo `monthKey`, tạo CSV gồm bảy cột và ghi vào `reports/YYYY-MM/attendance.csv`. Em triển khai hàm `rfid-qr-monthly-report` trên Learner Lab với bucket riêng tư `rfid-qr-attendance-reports`, rồi chạy hai trường hợp tháng có dữ liệu và tháng rỗng. [Mã nguồn](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/lambda/monthly_report.py) · [Hướng dẫn kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/lambda/README.md)

| Tháng | Dữ liệu DynamoDB | Kết quả Lambda | Nội dung CSV | Minh chứng |
| --- | --- | --- | --- | --- |
| `2026-12` | 11 bản ghi tại thời điểm xuất báo cáo | `status=OK`, `recordCount=11` | Bảy cột và 11 dòng dữ liệu | [Lambda](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/tv1-tc07-monthly-report.png) · [S3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/tv1-tc07-s3.png) · [CSV](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/tv1-tc07-csv.png) |
| `2026-01` | Không có bản ghi | `status=OK`, `recordCount=0` | Chỉ có hàng tiêu đề bảy cột | [DynamoDB](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/dynamodb-2026-01-empty.png) · [Lambda](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/lambda-report-2026-01-empty.png) · [S3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/s3-2026-01-attendance.png) · [CSV](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-2/csv-2026-01-header-only.png) |

## 3. Kiểm thử từng thành phần

Bạn Hoàng Anh chuẩn bị các ca thử và bảng kết quả mong đợi. Em chạy lại trên Learner Lab của mình. TC-01 trả `ON_TIME` và ghi bản ghi ca sáng cho `emp-001`. TC-02 trả `LATE` và ghi bản ghi ca chiều cho `emp-002`. TC-03 trả `DUPLICATE`. TC-04, TC-05 và TC-06 lần lượt trả `UNKNOWN_CREDENTIAL`, `OUTSIDE_SHIFT` và `INACTIVE_CREDENTIAL`. TC-07 và TC-08 kiểm tra báo cáo CSV tháng có dữ liệu và tháng rỗng. [Bảng kết quả TC-01 đến TC-08](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md) · [Ảnh minh chứng tuần 2](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/tree/main/docs/evidence/week-2)

## 4. Phân công, thời gian và công cụ sử dụng

| Thành viên | Phần việc chính trong tuần 2 | Tổng giờ ghi trong worklog |
| --- | --- | ---: |
| Nguyễn Đức Học, TV1 | Kiểm tra Learner Lab, chạy ca thử Lambda và DynamoDB, kiểm tra MQTT qua IoT Rule, xuất CSV và lưu minh chứng. | 8 giờ |
| Lê Đặng Hoàng Anh, TV2 | Viết module báo cáo tháng và unit test, chuẩn bị ca thử, đối chiếu kết quả và cập nhật tài liệu kiểm thử. | 8 giờ |

Nhóm dùng **AWS Academy Learner Lab** và AWS Console để triển khai, chạy thử và chụp minh chứng. Mã nguồn được quản lý bằng Git và GitHub. Bạn Hoàng Anh dùng Python với `boto3` và `pytest` cho Lambda và unit test. Em dùng **Gemini Hydrogen** để hỗ trợ lập checklist kiểm thử, rà kết quả và sắp xếp minh chứng. Em kiểm tra lại các đề xuất của công cụ bằng kết quả trên Learner Lab trước khi đưa vào báo cáo. Chi tiết thời gian từng việc nằm trong [worklog tuần 2](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-2.md).

## 5. Khó khăn và kế hoạch tiếp theo

Các ca thử chạy trực tiếp trên Lambda cần được tách khỏi minh chứng gửi bản tin MQTT. Nhóm lưu ảnh IoT Rule, MQTT test client và bản ghi DynamoDB để trình bày luồng xử lý. Tháng rỗng cũng cần có tệp CSV với hàng tiêu đề, nên nhóm kiểm tra cả phản hồi Lambda lẫn nội dung tệp trên S3.

Đến cuối tuần 2, luồng chấm công và báo cáo tháng đã có mã nguồn cùng kết quả thử trên Learner Lab. Giao diện quản trị, Lambda API quản trị, API Gateway và thông báo SNS vẫn thuộc phần triển khai tiếp theo. [Trạng thái dự án](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/README.md#phần-triển-khai-tiếp-theo)
