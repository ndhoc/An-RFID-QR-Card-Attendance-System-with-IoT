# Báo cáo tuần 1 — Hệ thống chấm công bằng thẻ RFID/QR và IoT

**Sinh viên:** Nguyễn Đức Học · **MSSV:** 24162039  
**Thành viên cùng nhóm:** Lê Đặng Hoàng Anh · **MSSV:** 24162006

Nhóm em chào thầy. Trong tuần 1, nhóm em tìm hiểu sáu dịch vụ AWS, chạy thử từng kết nối bằng dữ liệu mẫu trên AWS Academy Learner Lab và vẽ sơ đồ tổng thể của hệ thống. Nhóm em cũng kiểm tra môi trường AWS và chạy script do bạn Hoàng Anh viết để xác nhận cấu hình bucket S3. [README của dự án](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/README.md)

## 1. Tìm hiểu và chạy thử sáu dịch vụ AWS

Nhóm em ghi lại vai trò và dữ liệu vào, ra của từng dịch vụ. Bảng dưới đây là kết quả em chạy thử trên Learner Lab tại `us-east-1`. [Issue #1](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/1) · [Tài liệu và kết quả thử của em](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/services-tv1.md)

| Dịch vụ | Việc đã làm và kết quả | Minh chứng |
| --- | --- | --- |
| AWS IoT Core | Gửi sự kiện quét mẫu vào topic `attendance/scans`. IoT Rule chuyển được sự kiện sang Lambda. | [Cấu hình IoT Rule](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-iot-rule.png) · [Log Lambda nhận sự kiện](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-iot-lambda.png) |
| AWS Lambda | Chạy thử hàm `w1-attendance-test`, kiểm tra phản hồi `ok: true` và log trên CloudWatch. | [Kết quả chạy hàm](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-lambda-test.png) · [CloudWatch Logs](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-lambda-cloudwatch.png) |
| Amazon DynamoDB | Dùng Lambda ghi rồi truy vấn lại bản ghi mẫu của nhân viên `NV012`. | [Kết quả ghi và truy vấn](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-dynamodb-lambda.png) |
| Amazon API Gateway | Gọi route `GET /attendance-test` qua HTTPS và nhận JSON từ Lambda. | [Phản hồi API](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-api-gateway-lambda.png) |
| Amazon S3 | Dùng Lambda ghi tệp `reports/w1-test.csv` và kiểm tra tệp trong bucket. | [Kết quả ghi](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-s3-lambda.png) · [Tệp CSV trong S3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-s3-csv.png) |
| Amazon SNS | Gửi thông báo mẫu sau khi lưu CSV và kiểm tra email nhận được. | [Kết quả gửi](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-sns-lambda.png) · [Email nhận được](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-sns-email.png) |

Bạn Hoàng Anh cũng thử các kết nối trên Learner Lab. Nhóm em đối chiếu kết quả và thống nhất cách sử dụng sáu dịch vụ trong đồ án. [Issue #2](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/2) · [Issue #5](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/5) · [Bản tổng hợp](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/services-summary.md) · [Kết quả thử của bạn Hoàng Anh](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/services-tv2.md)

## 2. Thiết kế luồng xử lý và vẽ sơ đồ hệ thống

Em dùng draw.io để vẽ sơ đồ và đưa vào `docs/architecture.md`. Sơ đồ thể hiện ba luồng nhóm em đã thống nhất. [Issue #6](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/6) · [Issue #7](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/7) · [Tài liệu kiến trúc](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.md)

1. **Ghi nhận lượt quét.** Đầu đọc mô phỏng gửi sự kiện RFID/QR qua MQTT đến IoT Core. IoT Rule chuyển sự kiện sang Lambda để tra thẻ, xác định ca và trạng thái đi muộn, rồi ghi kết quả vào DynamoDB.
2. **Tra cứu chấm công.** Trang quản trị gửi yêu cầu qua API Gateway. Lambda đọc DynamoDB theo mã nhân viên và khoảng ngày, sau đó trả kết quả JSON về trang quản trị.
3. **Xuất báo cáo tháng.** Lambda đọc dữ liệu theo tháng, tạo CSV và lưu lên S3. Sau khi lưu thành công, hệ thống trả liên kết tải có thời hạn cho trang quản trị và gửi email qua SNS.

[Sơ đồ kiến trúc tổng thể của hệ thống chấm công RFID/QR](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.drawio.png)

[File draw.io để xem và chỉnh sửa](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.drawio) · [PR #32 — Tài liệu và sơ đồ kiến trúc](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/32)

## 3. Kiểm tra Learner Lab và cấu hình S3

Nhóm em kiểm tra môi trường ở `us-east-1` (N. Virginia). Default VPC có trạng thái `Available`, dải mạng `172.31.0.0/16`. Trong IAM, em kiểm tra `LabRole` có sẵn, bảy policy gắn với role và `LabInstanceProfile`. Nhóm em dùng role của lab cho phần thử Lambda. [Issue #3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/3) · [Tài liệu thiết lập AWS](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/aws-setup.md) · [Ảnh Default VPC](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-03-vpc.png) · [Ảnh LabRole](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-03-labrole.png)

Bạn Hoàng Anh viết script `setup_s3.py`. Em chạy lại script trên CloudShell ngày **10/12/2026**. Script dùng lại bucket `w1-attendance-test` tại `us-east-1` và trả `PASS`. Em kiểm tra thêm trong S3 Console để xác nhận **Block all public access** đang bật và hai tag có đúng giá trị `Project=RFID-QR-Attendance` và `Owner=cloud-attendance-team`. [Issue #4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/4) · [PR #33 — Script S3](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/33) · [Ảnh CloudShell và quyền truy cập](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-04-s3-tv1-permissions.png) · [Ảnh hai tag trên S3 Console](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-04-s3-tv1-tags.png)

## 4. Khó khăn

- **MQTT Test Client gặp lỗi WebSocket.** em chuyển sang gửi sự kiện bằng AWS CLI rồi mở log Lambda để xác nhận IoT Rule đã chuyển được bản tin. [Minh chứng Lambda nhận sự kiện](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-iot-lambda.png)
- **Lambda chạm timeout 3 giây khi thử DynamoDB.** em tăng timeout, chạy lại và kiểm tra bản ghi đã được ghi và truy vấn thành công. [Kết quả lần chạy lại](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-01-dynamodb-lambda.png)
- **Learner Lab giới hạn một số quyền IAM.** em xem được `LabRole` và các policy đang gắn với role. Thao tác `access-analyzer:ListPolicyGenerations` bị từ chối, nên em ghi lại giới hạn này trong tài liệu thiết lập AWS. [Ghi nhận trong tài liệu](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/aws-setup.md)

## 5. Phân công cho tuần tới

Em phụ trách thử sáu dịch vụ, kiểm tra Learner Lab, viết luồng xử lý, vẽ sơ đồ và xác nhận cấu hình S3 trên lab của em. Bạn Hoàng Anh thực hiện phần thử nghiệm của mình, viết script S3 và cập nhật README. Nhóm em đối chiếu nội dung của nhau. Nhật ký tuần 1 của em ghi tổng cộng 8 giờ, trong đó 0,5 giờ dành cho lần kiểm tra lại cấu hình S3 (W1-04). Nhật ký công việc tuần 1 của bạn Hoàng Anh ghi năm mục từ 08/12/2026 đến 10/12/2026. [Worklog TV1](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-1.md#worklog-tuần-1--tv1) · [Worklog TV2](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/worklog/worklog-week-1.md#worklog-tuần-1--tv2) · [Issue #8](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/8) · [Issue #9](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/9)

Em dùng AI để đối chiếu sơ đồ với yêu cầu issue #7 và rà xem ảnh minh chứng S3 có đủ thông tin theo issue #4 hay không. Em tự vẽ sơ đồ, chạy script và chụp kết quả trên Learner Lab.

Đến cuối tuần 1, nhóm em đã có sơ đồ, tài liệu thiết kế và kết quả thử từng kết nối bằng dữ liệu mẫu. Sang tuần 2, nhóm em sẽ làm đầu đọc RFID/QR mô phỏng, chuẩn bị dữ liệu nhân viên trong DynamoDB và tích hợp luồng chấm công từ MQTT đến bản ghi trong DynamoDB. [Kế hoạch tuần 2](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/README.md#kế-hoạch-tuần-2)
