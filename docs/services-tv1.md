# Báo cáo tuần 1 — Tìm hiểu các dịch vụ AWS cho hệ thống chấm công

Báo cáo tuần đầu trình bày sáu dịch vụ AWS dự kiến dùng trong hệ thống chấm công bằng đầu đọc RFID hoặc QR mô phỏng. Dữ liệu giả lập được dùng để minh họa ba nghiệp vụ của đồ án gồm ghi nhận lượt quét theo ca, tra cứu chấm công và xuất báo cáo tháng.

## 1. AWS IoT Core

- **Vai trò.** AWS IoT Core tiếp nhận lượt quét. Đầu đọc mô phỏng kết nối bằng MQTT qua TLS và gửi sự kiện lên một topic. IoT Rule chọn các thông điệp trên topic đó để gọi Lambda xử lý chấm công.
- **Dữ liệu nhận.** Thông điệp JSON chứa mã lượt quét `event_id`, mã thẻ `card_id`, mã đầu đọc `reader_id` và thời điểm quét `scanned_at`.
- **Dữ liệu gửi.** IoT Rule chuyển các trường của lượt quét sang Lambda `attendance` dưới dạng sự kiện JSON.

Tham khảo [AWS IoT Rules](https://docs.aws.amazon.com/iot/latest/developerguide/iot-rules.html) và [gửi thông điệp tới AWS IoT Core](https://docs.aws.amazon.com/iot/latest/developerguide/view-mqtt-messages.html).

## 2. AWS Lambda

Thiết kế dự kiến dùng ba hàm Lambda, mỗi hàm xử lý một nghiệp vụ trong hệ thống.

| Hàm dự kiến | Dữ liệu nhận | Dữ liệu gửi |
| --- | --- | --- |
| `attendance` | Sự kiện lượt quét từ IoT Rule và dữ liệu tra cứu từ DynamoDB | Bản ghi chấm công gắn với nhân viên và ca làm để ghi vào DynamoDB |
| `admin_api` | Yêu cầu từ API Gateway, ví dụ khoảng ngày và mã nhân viên | Kết quả tra cứu từ DynamoDB dưới dạng JSON hoặc phản hồi lỗi cho API Gateway |
| `monthly_report` | Kỳ báo cáo và các bản ghi trong kỳ đọc từ DynamoDB | Tệp CSV gửi đến S3 và thông báo báo cáo đã sẵn sàng gửi đến SNS sau khi lưu thành công |

Tham khảo [gọi Lambda từ các dịch vụ AWS](https://docs.aws.amazon.com/lambda/latest/dg/lambda-services.html) và [Lambda execution role](https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html).

## 3. Amazon DynamoDB

- **Vai trò.** Lưu dữ liệu nghiệp vụ cho chấm công, gồm thông tin ánh xạ thẻ với nhân viên, dữ liệu ca làm cần tra cứu và các bản ghi chấm công. Lambda sử dụng các bản ghi này để trả kết quả cho trang quản trị và tổng hợp báo cáo.
- **Dữ liệu nhận.** Yêu cầu tra cứu theo mã thẻ hoặc kỳ chấm công, cùng các bản ghi do Lambda ghi vào. Ví dụ, một bản ghi có mã lượt quét, mã nhân viên, thời điểm quét và mã ca.
- **Dữ liệu gửi.** Thông tin nhân viên và ca cho hàm `attendance`, các bản ghi theo bộ lọc cho `admin_api` và các bản ghi trong tháng cho `monthly_report`.

Thiết kế dự kiến dùng mã nhân viên làm khóa phân vùng và thời điểm quét trong khóa sắp xếp để truy vấn theo khoảng ngày. Báo cáo toàn bộ nhân viên có thể dùng thêm chỉ mục theo tháng. [Điều kiện khóa của DynamoDB Query](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html)

## 4. Amazon S3

- **Vai trò.** Lưu tệp báo cáo tháng do Lambda tạo trong bucket riêng tư để người có quyền có thể tải về.
- **Dữ liệu nhận.** Nội dung CSV và khóa đối tượng do `monthly_report` gửi. Ví dụ, `reports/2026-11.csv` có thể chứa tổng hợp chấm công của từng nhân viên trong tháng 11.
- **Dữ liệu gửi.** Trạng thái ghi đối tượng trả về cho Lambda và nội dung tệp khi có yêu cầu tải xuống hợp lệ.

Tham khảo [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html).

## 5. Amazon API Gateway

- **Vai trò.** Cung cấp endpoint HTTPS để trang quản trị gọi hàm Lambda tra cứu chấm công.
- **Dữ liệu nhận.** Yêu cầu HTTP từ trang quản trị, ví dụ yêu cầu xem chấm công theo mã nhân viên và khoảng ngày.
- **Dữ liệu gửi.** Chuyển thông tin yêu cầu sang Lambda `admin_api` và trả mã trạng thái HTTP cùng nội dung JSON về trình duyệt.

Tham khảo [Amazon API Gateway](https://docs.aws.amazon.com/apigateway/latest/developerguide/welcome.html).

## 6. Amazon SNS

- **Vai trò.** Thông báo cho quản trị viên khi báo cáo tháng đã được lưu thành công vào S3. Lambda gửi thông báo đến một SNS topic có đăng ký nhận qua email.
- **Dữ liệu nhận.** Thông điệp từ `monthly_report` chứa kỳ báo cáo, trạng thái và tên tệp báo cáo.
- **Dữ liệu gửi.** Email thông báo đến các địa chỉ đã xác nhận đăng ký topic. Tệp báo cáo được tải riêng từ S3 bằng quyền truy cập phù hợp.

Tham khảo [Amazon SNS](https://docs.aws.amazon.com/sns/latest/dg/welcome.html).

## Luồng hệ thống

```mermaid
flowchart LR
    Reader[Đầu đọc mô phỏng] -->|Lượt quét qua MQTT| IoT[AWS IoT Core]
    IoT -->|IoT Rule chuyển sự kiện| Attendance[Lambda attendance]
    Attendance <-->|Tra cứu thẻ, ca và ghi chấm công| DB[(DynamoDB)]
    Admin[Trang quản trị] <-->|Yêu cầu HTTPS và kết quả JSON| API[API Gateway]
    API <-->|Yêu cầu và kết quả tra cứu| AdminLambda[Lambda admin_api]
    AdminLambda <-->|Truy vấn chấm công| DB
    Report[Lambda monthly_report] <-->|Đọc chấm công theo kỳ| DB
    Report -->|Lưu tệp CSV| S3[(Amazon S3)]
    Report -->|Thông báo sau khi lưu thành công| SNS[Amazon SNS]
    SNS -->|Email| Subscriber[Quản trị viên]
```

### Ví dụ từ lượt quét đến báo cáo

Trong ví dụ này, đầu đọc `reader-01` gửi một lượt quét giả lập lúc 08:00 theo giờ Việt Nam lên topic MQTT `attendance/scans`.

```json
{
  "event_id": "scan-001",
  "card_id": "CARD-012",
  "reader_id": "reader-01",
  "scanned_at": "2026-11-17T01:00:00Z"
}
```

1. **Ghi nhận.** IoT Rule gọi `attendance`. Hàm tra thẻ `CARD-012`, xác định nhân viên `NV012` và ca `SANG`, rồi lưu bản ghi `scan-001` vào DynamoDB.
2. **Tra cứu.** Trang quản trị gửi mã nhân viên và khoảng ngày qua API Gateway. Hàm `admin_api` đọc DynamoDB và trả bản ghi `scan-001` dưới dạng JSON.
3. **Báo cáo tháng.** Hàm `monthly_report` tổng hợp lượt quét trong kỳ `2026-11`, lưu CSV vào S3 và gửi thông báo qua SNS sau khi lưu thành công.

## Kiểm tra trên Learner Lab

| Dịch vụ | Kết quả |
| --- | --- |
| AWS IoT Core | Rule `w1_attendance_test` chuyển sự kiện `iot-001` từ topic `attendance/scans` đến Lambda. Sự kiện được gửi bằng AWS CLI sau khi MQTT test client gặp lỗi WebSocket. [Cấu hình rule](evidence/week-1/w1-01-iot-rule.png) · [Log nhận sự kiện](evidence/week-1/w1-01-iot-lambda.png) |
| AWS Lambda | Hàm `w1-attendance-test` trả `ok: true` và ghi sự kiện `lambda-001` vào CloudWatch Logs. [Kết quả chạy hàm](evidence/week-1/w1-01-lambda-test.png) · [Log CloudWatch](evidence/week-1/w1-01-lambda-cloudwatch.png) |
| Amazon DynamoDB | Lambda ghi và truy vấn được bản ghi `NV012` / `scan-001`. Lần chạy đầu chạm timeout 3 giây. Phép thử thành công sau khi tăng timeout. [Kết quả DynamoDB](evidence/week-1/w1-01-dynamodb-lambda.png) |
| Amazon S3 | Lambda ghi `reports/w1-test.csv` vào bucket `w1-attendance-test`. [Kết quả ghi CSV](evidence/week-1/w1-01-s3-lambda.png) · [Tệp trên S3](evidence/week-1/w1-01-s3-csv.png) |
| Amazon API Gateway | Route `GET /attendance-test` gọi Lambda và trả về JSON có `ok: true`. [Phản hồi API](evidence/week-1/w1-01-api-gateway-lambda.png) |
| Amazon SNS | Sau khi ghi CSV lên S3, Lambda gửi thông báo đến topic `w1-attendance-report`. SNS trả về `message_id` và hộp thư đã nhận được thông báo. [Kết quả gửi](evidence/week-1/w1-01-sns-lambda.png) · [Email nhận được](evidence/week-1/w1-01-sns-email.png) |
