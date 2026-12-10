# Tìm hiểu 6 dịch vụ AWS — TV2


### 1 AWS IoT Core

1. **Vai trò trong đồ án**
   - Đóng vai trò cổng tiếp nhận dữ liệu IoT từ thiết bị đọc thẻ mô phỏng (`reader/reader.py`).
   - Xác thực thiết bị bằng chứng chỉ X.509 (Device Certificate) và IoT Policy.
   - Dùng IoT Rule lắng nghe topic MQTT để chuyển tiếp sự kiện quẹt thẻ sang `lambda/attendance.py`.

2. **Dữ liệu nhận vào (Input) & gửi ra (Output)**
   - **Input:** Bản tin MQTT (JSON) gửi lên topic (ví dụ: `attendance/scan`) qua TLS (port `8883` hoặc WebSocket `443`).
   - **Output:** IoT Rule trích xuất payload (ví dụ `SELECT * FROM 'attendance/scan'`) và gọi (invoke) hàm Lambda `attendance.py` kèm dữ liệu sự kiện.

Tham khảo [AWS IoT Rules](https://docs.aws.amazon.com/iot/latest/developerguide/iot-rules.html), [chứng chỉ X.509 cho thiết bị IoT](https://docs.aws.amazon.com/iot/latest/developerguide/x509-client-certs.html) và [gửi thông điệp MQTT tới AWS IoT Core](https://docs.aws.amazon.com/iot/latest/developerguide/view-mqtt-messages.html).


### 2 AWS Lambda

1. **Vai trò trong đồ án**
   - Chạy toàn bộ logic xử lý backend theo mô hình serverless:
     - `lambda/attendance.py`: Xử lý sự kiện quẹt thẻ từ IoT Core, xác định check-in/check-out, tính ca làm việc, ghi DynamoDB và gửi cảnh báo SNS nếu cần.
     - `lambda/admin_api.py`: Xử lý các API quản trị (danh sách nhân viên, lịch sử điểm danh, chỉnh sửa ca làm).
     - `lambda/monthly_report.py`: Tổng hợp dữ liệu điểm danh theo tháng, xuất báo cáo lưu lên S3 và gửi thông báo qua SNS.

2. **Dữ liệu nhận vào (Input) & gửi ra (Output)**
   - **Input:**
     - Event JSON từ IoT Rule (`attendance.py`).
     - HTTP Proxy Event từ API Gateway (`admin_api.py`).
     - Event kích hoạt định kỳ hoặc thủ công (`monthly_report.py`).
   - **Output:**
     - Lệnh `PutItem` / `UpdateItem` / `Query` tới DynamoDB.
     - HTTP Status + JSON body trả về API Gateway.
     - File báo cáo ghi lên S3 và message publish tới SNS Topic.

Tham khảo [gọi Lambda từ các dịch vụ AWS](https://docs.aws.amazon.com/lambda/latest/dg/lambda-services.html) và [Lambda execution role](https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html).


### 3 Amazon DynamoDB

1. **Vai trò trong đồ án**
   - Cơ sở dữ liệu NoSQL chính lưu trữ:
     - Thông tin nhân viên & mã thẻ RFID/QR (`Employees` / `Cards`).
     - Lịch sử quẹt thẻ thô và bản ghi ca làm việc / điểm danh (`AttendanceLogs`).

2. **Dữ liệu nhận vào (Input) & gửi ra (Output)**
   - **Input:** Các thao tác `PutItem`, `GetItem`, `UpdateItem`, `Query`, `Scan` từ Lambda thông qua `boto3`.
   - **Output:** Bản ghi JSON (Items) chứa thông tin thẻ, trạng thái nhân viên, thời gian check-in/check-out, tổng giờ làm.

Tham khảo [Amazon DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html) và [điều kiện khóa của DynamoDB Query](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html).


### 4 Amazon S3

1. **Vai trò trong đồ án**
   - Host giao diện web quản trị tĩnh (`admin/index.html`) thông qua tính năng Static Website Hosting.
   - Lưu trữ các file báo cáo điểm danh hàng tháng do `lambda/monthly_report.py` tạo ra (tương ứng thư mục `report/`).

2. **Dữ liệu nhận vào (Input) & gửi ra (Output)**
   - **Input:**
     - File tĩnh (`index.html`, CSS/JS) upload lên bucket quản trị.
     - File báo cáo (`.csv` / `.json`) do `monthly_report.py` ghi lên qua `s3.put_object`.
   - **Output:**
     - Phục vụ trang web qua S3 Website Endpoint cho quản trị viên.
     - Cung cấp file báo cáo (tải trực tiếp hoặc qua Pre-signed URL).

Tham khảo [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) và [Static Website Hosting trên Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/WebsiteHosting.html).


### 5 Amazon API Gateway

1. **Vai trò trong đồ án**
   - Tạo lớp HTTP/REST API công khai để trang web quản trị (`admin/index.html`) giao tiếp an toàn với `lambda/admin_api.py`.

2. **Dữ liệu nhận vào (Input) & gửi ra (Output)**
   - **Input:** HTTP Request từ trình duyệt (ví dụ `GET /attendance`, `POST /employees`, `PUT /attendance/{id}`).
   - **Output:** HTTP Response dạng JSON kèm mã trạng thái (`200`, `400`, `404`, `500`) và các header CORS cần thiết.

Tham khảo [Amazon API Gateway](https://docs.aws.amazon.com/apigateway/latest/developerguide/welcome.html) và [tích hợp HTTP API với AWS Lambda](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html).


### 6 Amazon SNS

1. **Vai trò trong đồ án**
   - Gửi thông báo tức thời cho quản trị viên/người phụ trách khi có sự kiện cần chú ý:
     - Thẻ RFID/QR không hợp lệ hoặc chưa đăng ký.
     - Nhân viên đi muộn / bất thường ca làm.
     - Thông báo khi báo cáo tháng đã được tạo xong.

2. **Dữ liệu nhận vào (Input) & gửi ra (Output)**
   - **Input:** Lệnh `sns.publish(TopicArn=..., Subject=..., Message=...)` từ `attendance.py` hoặc `monthly_report.py`.
   - **Output:** Email (hoặc thông báo) gửi đến các địa chỉ đã đăng ký (subscribe) và xác nhận (confirm) vào SNS Topic.

Tham khảo [Amazon SNS](https://docs.aws.amazon.com/sns/latest/dg/welcome.html) và [thông báo qua email với Amazon SNS](https://docs.aws.amazon.com/sns/latest/dg/sns-email-notifications.html).


## 7 Luồng hệ thống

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

### Mô tả 3 luồng chính

1. **Luồng điểm danh (Check-in / Check-out):**
   - `reader/reader.py` mô phỏng quẹt thẻ RFID/QR và gửi bản tin JSON qua MQTT lên AWS IoT Core.
   - IoT Rule khớp topic sẽ kích hoạt Lambda (`attendance.py`).
   - `attendance.py` kiểm tra thông tin thẻ trong DynamoDB:
     - Nếu hợp lệ: ghi nhận lượt check-in hoặc check-out (tính thời gian ca làm) vào DynamoDB.
     - Nếu thẻ không hợp lệ hoặc đi muộn (theo quy tắc): gửi thông báo qua Amazon SNS tới email quản trị.

2. **Luồng quản trị (Admin Web):**
   - Quản trị viên mở trang `admin/index.html` được host trên Amazon S3.
   - Trình duyệt gọi các endpoint trên Amazon API Gateway.
   - API Gateway chuyển tiếp request tới Lambda (`admin_api.py`) để đọc/cập nhật dữ liệu nhân viên và lịch sử điểm danh trong DynamoDB, sau đó trả kết quả JSON về giao diện.

3. **Luồng báo cáo định kỳ (Monthly Report):**
   - **Lambda (`monthly_report.py`)** (chạy định kỳ hoặc kích hoạt thủ công) truy vấn dữ liệu điểm danh trong DynamoDB theo tháng.
   - Tổng hợp thành file báo cáo và lưu lên Amazon S3.
   - Gửi thông báo hoàn tất (kèm thông tin báo cáo) qua Amazon SNS.

### 8 Ví dụ từ lượt quét đến báo cáo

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

## Kết quả kiểm tra:

- [Thử nghiêm luồng đọc ghi IoT Core và Lambda](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/developing/docs/evidence/week-1/w1-02-IoT-Core-Lambda.pdf)
- [Thử nghiệm luư luợt điêm danh vào DynamoDB](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/developing/docs/evidence/week-1/w1-02-Lambda-DynamoDB.pdf)
- [Tạo API Gateway, tạo báo cáo hàng tháng và lưu vào S3 và gửi thông báo qua SNS](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/developing/docs/evidence/week-1/w1-02-API-Gateway-S3-SNS.pdf)
