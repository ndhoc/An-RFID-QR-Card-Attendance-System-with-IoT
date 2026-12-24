# Lambda chấm công (W2-03)

`attendance.py` nhận trực tiếp JSON từ AWS IoT Rule hoặc Lambda test event. Handler là `attendance.lambda_handler`.

## Triển khai trên Learner Lab

1. Tạo Lambda tên `rfid-qr-attendance-processor` ở `us-east-1`, runtime Python 3.12 và execution role là `LabRole` có sẵn.
2. Đưa nội dung `lambda/attendance.py` vào file `attendance.py` trong Lambda. Không cần đóng gói Boto3 vì Python runtime của Lambda đã có SDK này.
3. Đặt handler thành `attendance.lambda_handler`. Hai biến môi trường tùy chọn là `CREDENTIAL_TABLE=AttendanceCredentials` và `RECORDS_TABLE=AttendanceRecords`; nếu không đặt, code dùng chính hai tên bảng đó.
4. Role cần quyền `dynamodb:Scan` cho `AttendanceCredentials`, `dynamodb:PutItem` cho `AttendanceRecords`, và quyền ghi log CloudWatch để xem kết quả chạy.

## Kết quả xử lý

- Mã RFID được tìm qua `cardId`, mã QR qua `qrCode`; credential phải `active=true`.
- `scannedAt` bắt buộc là ISO 8601 UTC. Lambda đổi sang UTC+7 trước khi xác định ngày, tháng và ca.
- Ca sáng: 06:00 đến trước 11:00; ca chiều: 12:00 đến trước 17:00. Đúng 07:05 hoặc 13:05 là `ON_TIME`, sau mốc là `LATE`.
- Khóa ghi công là `{credentialKey}#{YYYY-MM-DD}#{shift}`. Ghi có điều kiện trả `DUPLICATE` nếu nhân viên đã check-in trong cùng ngày và ca.
- Biến môi trường tùy chọn `HOLIDAY_DATES` chứa danh sách ngày lễ theo giờ Việt Nam (`YYYY-MM-DD`, phân cách bằng dấu phẩy, ví dụ `2026-12-25,2027-01-01`). Lượt quét hợp lệ trong ca vào ngày lễ trả về `HOLIDAY`, không ghi bản ghi vào `AttendanceRecords` và không gửi SNS đi muộn.
- Payload thiếu/sai, mã không tồn tại, credential không hoạt động và thời điểm ngoài ca đều không ghi vào `AttendanceRecords`.

## Log chấm công trên CloudWatch (W3-05, Issue #20)

Handler `attendance.lambda_handler` ghi log JSON cho từng lượt gọi, không ghi toàn bộ payload hoặc mã thẻ `credentialId` vào các trường log do ứng dụng tạo:

- Bắt đầu: `eventId`, `deviceId`, `requestId` và `status=PROCESSING`.
- Kết thúc bình thường: cùng các ID và trạng thái thực tế. `ON_TIME`, `LATE`, `DUPLICATE` ghi mức INFO; `INVALID_PAYLOAD`, `OUTSIDE_SHIFT`, `UNKNOWN_CREDENTIAL`, `AMBIGUOUS_CREDENTIAL`, `INACTIVE_CREDENTIAL` ghi mức WARNING, kèm `message` giải thích.
- Thành công có thêm `monthKey`, `recordKey`, `shift` nếu kết quả có các trường này; `LATE`, `UNKNOWN_CREDENTIAL`, `INACTIVE_CREDENTIAL` có thêm `notificationMessageId` khi SNS publish thành công.
- Exception: ghi mức ERROR với `status=ERROR`, `errorType` và traceback. Lỗi AWS có thêm `errorCode` và `operation`. Exception được ném lại để Lambda vẫn ghi nhận invocation thất bại.
- Payload không phải object hoặc ID không phải chuỗi được ghi ID `null`, vẫn trả `INVALID_PAYLOAD` như trước.

Ví dụ phần JSON của log kết quả (ID minh họa):

```json
{"eventId":"example-scan-01","deviceId":"rfid-qr-attendance-reader-01","requestId":"example-request-01","status":"UNKNOWN_CREDENTIAL","message":"Scan code was not found"}
```

### Deploy bản log mới

1. AWS Console tại `us-east-1` → Lambda → `rfid-qr-attendance-processor` → Code. Dán toàn bộ nội dung `lambda/attendance.py` từ repo vào module `attendance.py`, rồi **Deploy**.
2. Handler phải là `attendance.lambda_handler`, execution role là `LabRole`. Giữ các biến môi trường đang có, đặc biệt `LATE_ALERT_TOPIC_ARN`; hai biến tên bảng là `CREDENTIAL_TABLE` và `RECORDS_TABLE` nếu được đặt.
3. Nếu dùng cấu hình log JSON của Lambda, đặt **Application log level = INFO** để nhận cả log bắt đầu và kết quả thành công. `LabRole` phải có quyền ghi CloudWatch Logs.
4. Script `setup_admin_api_monthly_report.py` chỉ triển khai hai Lambda quản trị/báo cáo, không cập nhật Lambda chấm công này.

### Theo dõi hai lượt quét thật

Trong khung nhận chấm công, chạy reader theo [hướng dẫn reader](../reader/README.md). Để kiểm tra email đi muộn, quét thẻ hợp lệ của nhân viên chưa có bản ghi trong ca sau 07:05 và trước 11:00 hoặc sau 13:05 và trước 17:00 giờ Việt Nam. Reader dùng giờ thực; không sửa `scannedAt` để tạo minh chứng luồng thật.

Ghi lại `eventId` từ đầu ra reader. Trong **Lambda → Monitor → View CloudWatch logs**, mở log group `/aws/lambda/rfid-qr-attendance-processor`. Tại Logs Insights, chọn khoảng thời gian có lượt quét và thay ID vào truy vấn:

```text
fields @timestamp, @message
| filter @message like /EVENT_ID_TU_READER/
| sort @timestamp asc
```

Lượt thành công cần thấy `PROCESSING` rồi `LATE` (hoặc `ON_TIME` nếu đang trước giờ muộn). Với `LATE`, đối chiếu `recordKey`/`eventId` trên DynamoDB và email SNS; sau đó tra cứu lượt này trên admin, xuất/xem trước/tải CSV và đối chiếu với DynamoDB.

Lượt lỗi dùng một mã thẻ chắc chắn không tồn tại trong `AttendanceCredentials`, vẫn trong khung ca. Log cần có `PROCESSING` rồi `UNKNOWN_CREDENTIAL` và `message=Scan code was not found`. Kiểm tra không có bản ghi mang `eventId` lỗi trong DynamoDB. `UNKNOWN_CREDENTIAL` là kết quả từ chối nghiệp vụ, không phải exception của Lambda; từ W3-07, nhánh này gửi SNS cảnh báo và trả thêm `notificationMessageId`.

Phân biệt các nguyên nhân từ log: `OUTSIDE_SHIFT` là quét ngoài ca; `DUPLICATE` là đã có bản ghi cùng nhân viên/ngày/ca; `ERROR` kèm `AccessDenied`/`Publish` là cần kiểm tra quyền SNS của role và topic. Nếu SNS lỗi sau bước ghi DynamoDB, bản ghi có thể đã tồn tại; không suy ra `ERROR` đồng nghĩa chưa ghi dữ liệu.

### Ảnh minh chứng tối thiểu

Lưu trong `docs/evidence/week-3/`. Ảnh reader có thể ghép hai lượt quét trong cùng một terminal; ghi lại eventId để đối chiếu xuyên suốt:

| Nội dung | Tên ảnh |
| --- | --- |
| Reader gửi lượt hợp lệ và lượt thẻ không tồn tại, thấy eventId | `tv1-w3-05-reader-scans.png` |
| CloudWatch lượt hợp lệ, có eventId/deviceId và trạng thái | `tv1-w3-05-cloudwatch-success.png` |
| DynamoDB bản ghi mới, có eventId và recordKey khớp | `tv1-w3-05-dynamodb-record.png` |
| Email SNS cho lượt đi muộn mới | `tv1-w3-05-sns-late-email.png` |
| CloudWatch lượt lỗi, thấy UNKNOWN_CREDENTIAL và lý do | `tv1-w3-05-cloudwatch-error.png` |
| Xem trước CSV sau khi đăng nhập, có lượt quét vừa tạo | `tv1-w3-05-admin-csv-preview.png` |

Ghi kết quả kiểm thử thực tế vào `docs/test-results.md` sau khi chạy trên Lab. Worklog tuần 3 tổng hợp sau khi hoàn thành các issue tuần 3.

## Thông báo đi muộn (Issue #16)

Sau khi một bản ghi `LATE` được ghi mới thành công, Lambda gửi email dạng văn bản tiếng Việt qua SNS topic do `LATE_ALERT_TOPIC_ARN` chỉ định. Email có mã nhân viên, tên, phòng ban, ca, giờ vào theo Việt Nam, khóa bản ghi và thiết bị. Quét lại cùng nhân viên/ngày/ca trả `DUPLICATE` trước bước gửi SNS. Lượt `ON_TIME` không gửi thông báo.

Để bật tính năng trên Learner Lab, [tạo topic và subscription](../infra/README.md#thông-báo-đi-muộn-issue-16), xác nhận email, sau đó cập nhật mã Lambda và thêm biến môi trường `LATE_ALERT_TOPIC_ARN` bằng ARN topic thực tế. `LabRole` cần quyền `sns:Publish` tới topic đó. Thiếu biến môi trường sẽ làm lượt `LATE` báo lỗi trước khi ghi dữ liệu, tránh có bản ghi đi muộn mà hệ thống chưa được cấu hình gửi cảnh báo.

SNS email cần người nhận xác nhận subscription. SNS Standard cùng thao tác ghi DynamoDB không tạo thành một giao dịch: nếu SNS lỗi sau khi bản ghi đã lưu, lần quét lại sẽ trả `DUPLICATE` và không gửi bù. Theo dõi lỗi Lambda/CloudWatch và xử lý thủ công bản ghi gặp lỗi; để bảo đảm gửi lại tự động khi lỗi mạng, cần thêm hàng đợi thông báo và quy trình đối soát riêng.

## Test trực tiếp Lambda

### Cảnh báo thẻ lỗi (W3-07, Issue #56)

Hai nhánh `UNKNOWN_CREDENTIAL` (không tìm thấy thẻ) và `INACTIVE_CREDENTIAL` (thẻ không active) dùng lại topic trong `LATE_ALERT_TOPIC_ARN`; không cần tạo SNS topic hay biến môi trường mới. Email có tiêu đề “Cảnh báo quét thẻ lỗi”, nguyên nhân tiếng Việt, mã trạng thái, loại RFID/QR, deviceId, giờ quét UTC+7 và eventId để đối chiếu CloudWatch. Email không chứa mã thẻ thô. Cả hai nhánh kết thúc trước bước `put_item`, không tạo bản ghi chấm công.

Thiếu topic hoặc SNS publish thất bại sẽ ném lại exception và ghi log ERROR; không trả thành công giả, không ghi công. Lượt payload sai, ngoài ca và thẻ ánh xạ nhiều nhân viên giữ nguyên trạng thái từ chối và không gửi cảnh báo mới. Kiểm tra khung ca vẫn diễn ra trước tra thẻ: lượt ngoài ca không đi vào hai nhánh cảnh báo thẻ lỗi. MQTT QoS 1/Lambda retry có thể làm gửi lại email cho cùng sự kiện lỗi; chưa có kho chống trùng cảnh báo thẻ lỗi.

Deploy bằng bước cập nhật Lambda chấm công trong [hướng dẫn triển khai](../infra/README.md#5-tạo-hoặc-cập-nhật-lambda-chấm-công), giữ nguyên `LATE_ALERT_TOPIC_ARN` và email subscription Confirmed. Kiểm thử trên Learner Lab trong ca làm, ghi lại từng eventId:

| Ca thử | Kết quả cần kiểm tra | Ảnh email dự kiến trong docs/evidence/week-3/ |
| --- | --- | --- |
| RFID chắc chắn không tồn tại | UNKNOWN_CREDENTIAL, có notificationMessageId; nhận email; không có AttendanceRecords mang eventId này | `tv1-w3-07-unknown-rfid-email.png` |
| QR chắc chắn không tồn tại | UNKNOWN_CREDENTIAL, có notificationMessageId; nhận email; không có AttendanceRecords mang eventId này | `tv1-w3-07-unknown-qr-email.png` |
| Thẻ active=false, ví dụ RFID-56789012 của emp-005 trong seed | INACTIVE_CREDENTIAL, nhận email và không ghi công | `tv1-w3-07-inactive-email.png` |
| Thẻ active, đi muộn và chưa chấm công trong ca | LATE, DynamoDB có bản ghi mới, email đi muộn như trước | `tv1-w3-07-late-regression-email.png` |

Có thể gộp log các eventId thử trong một truy vấn CloudWatch để lưu `tv1-w3-07-cloudwatch-results.png`; kiểm tra DynamoDB theo eventId của các lượt lỗi và lưu `tv1-w3-07-no-error-records.png`. Nội dung email phải có đúng loại thẻ, thiết bị và thời gian của lượt tương ứng. Lượt thành công mới cần chọn khóa nhân viên/ngày/ca chưa tồn tại, tránh DUPLICATE. Nếu thử ngoài giờ bằng payload mô phỏng trong MQTT test client, ghi rõ đó là thời gian mô phỏng và không mô tả thành reader dùng giờ thực.

Chỉ bổ sung kết quả thực tế vào `docs/test-results.md` sau khi chạy các ca trên; unit test không thay cho kiểm thử nhận email trên Lab.

### Test event đi muộn/đúng giờ

Tạo test event đúng giờ sáng:

```json
{
  "eventId": "test-on-time-1",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-12-15T00:05:00Z"
}
```

Kết quả đầu tiên phải là `ON_TIME` với `recordKey=emp-001#2026-12-15#MORNING`. Chạy lại cùng test event phải trả `DUPLICATE`.

Để thử đi muộn chiều, đổi `eventId`, dùng `credentialType=QR`, `credentialId=https://attendance.local/qr/emp-001` và `scannedAt=2026-12-15T06:06:00Z`; kết quả phải là `LATE` với ca `AFTERNOON`. Đổi `credentialId` thành mã không tồn tại để thử `UNKNOWN_CREDENTIAL`; bỏ một trường bắt buộc để thử `INVALID_PAYLOAD`; dùng `scannedAt=2026-12-15T04:00:00Z` để thử `OUTSIDE_SHIFT`.

Các bản ghi mẫu cũ trong Learner Lab dùng `recordKey` có giờ/phút và chưa được chuyển đổi. Dùng ngày chưa có bản ghi cũ để thử chống trùng, hoặc xử lý dữ liệu cũ trước khi kiểm thử cùng ngày.

### Xử lý ngày lễ (`HOLIDAY_DATES`) và các ca biên (Edge Cases) cho TV1

- **Ngày lễ (`HOLIDAY_DATES`):** Cấu hình biến môi trường `HOLIDAY_DATES` trên Lambda dạng `YYYY-MM-DD` phân cách bằng dấu phẩy (ví dụ `2026-12-25,2027-01-01`). Khi có lượt quét hợp lệ (payload đúng, trong giờ ca, credential `active=true`) vào ngày thuộc `HOLIDAY_DATES`, Lambda trả về `status = "HOLIDAY"`, **không ghi công** vào `AttendanceRecords` và **không gửi SNS đi muộn** (kể cả khi quét ở khung giờ sau `07:05` / `13:05`). Lượt quét ngoài ca vào ngày lễ vẫn trả `OUTSIDE_SHIFT`.
- **Chuyển ngày/tháng theo `UTC+7`:** Mốc từ `17:00:00Z` trở đi theo UTC đã sang ngày mới ở Việt Nam (ví dụ `2026-12-31T23:05:00Z` tương ứng `2027-01-01T06:05:00+07:00`, `monthKey = 2027-01`).
- **Quét trùng sau 5 giây:** Hai lượt quét hợp lệ cùng nhân viên/ngày/ca cách nhau 5 giây vẫn dùng chung một `recordKey`; lượt thứ hai trả `DUPLICATE` và không gửi SNS.
- **Thời điểm bắt đầu ca:** Ca sáng bắt đầu từ `06:00` (`23:00:00Z` ngày hôm trước), ca chiều bắt đầu từ `12:00` (`05:00:00Z`). Trước các mốc này (`05:59:59`, `11:59:59`) trả `OUTSIDE_SHIFT`.

#### Payload mẫu cho TV1 test trên IoT Core / Lambda

*(Giả sử đang cấu hình `HOLIDAY_DATES=2026-12-25,2027-01-01`)*

1. **Ngày lễ trong ca (khung giờ đi muộn — kỳ vọng `HOLIDAY`, không ghi DynamoDB, không gửi SNS):**

```json
{
  "eventId": "tv1-holiday-late-01",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-12-25T06:10:00Z"
}
```

2. **Chuyển ngày/tháng theo `UTC+7` (`2026-12-31T23:05:00Z` -> `2027-01-01T06:05:00+07:00`, `monthKey = 2027-01`):**

```json
{
  "eventId": "tv1-rollover-month-01",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-12-31T23:05:00Z"
}
```

3. **Quét trùng sau 5 giây (gửi lần 1 -> `ON_TIME`, gửi lần 2 -> `DUPLICATE`):**

```json
{
  "eventId": "tv1-dup-5s-01",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-12-15T00:05:00Z"
}
```

```json
{
  "eventId": "tv1-dup-5s-02",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-12-15T00:05:05Z"
}
```

4. **Thời điểm bắt đầu ca sáng `06:00` (`23:00:00Z` hôm trước) và ca chiều `12:00` (`05:00:00Z`):**

```json
{
  "eventId": "tv1-shift-start-morning",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-12-15T23:00:00Z"
}
```

```json
{
  "eventId": "tv1-shift-start-afternoon",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "QR",
  "credentialId": "https://attendance.local/qr/emp-001",
  "scannedAt": "2026-12-16T05:00:00Z"
}
```

---

# Lambda xuất báo cáo CSV tháng (W2-05, Issue #14)

`monthly_report.py` đọc toàn bộ bản ghi của một tháng trong `AttendanceRecords` theo `monthKey`, tạo tệp CSV gồm đúng 7 cột (`employee_id,date,shift,check_in_time_vn,status,credential_type,device_id`) và lưu vào bucket S3 riêng tư tại đường dẫn `reports/YYYY-MM/attendance.csv`. Khi tháng không có dữ liệu, tệp CSV vẫn được tạo với hàng tiêu đề.

## Triển khai trên Learner Lab

1. Tạo Lambda tên `rfid-qr-monthly-report` ở `us-east-1`, runtime Python 3.12, execution role là `LabRole` có sẵn và đặt **Timeout = 15 giây**.
2. Đưa nội dung `lambda/monthly_report.py` vào file `monthly_report.py` trong Lambda và đặt handler thành `monthly_report.lambda_handler`.
3. Cấu hình biến môi trường:
   - `REPORT_BUCKET=<ten-bucket-bao-cao-rieng-tu>` (ví dụ `w1-attendance-test` hoặc `w1-attendance-reports-1210` tùy tài khoản Learner Lab đang chạy).
   - `RECORDS_TABLE=AttendanceRecords` (tùy chọn, mặc định là `AttendanceRecords`).
4. `LabRole` cần quyền `dynamodb:Query` trên `AttendanceRecords`, `s3:PutObject` trên bucket báo cáo và ghi log CloudWatch.

## Dữ liệu chuẩn bị và kết quả mong đợi (2 ca thử trên Learner Lab)

Để tránh lẫn với các bản ghi thử nghiệm cũ trong tháng `2026-12`, dùng kỳ **`2026-11`** cho ca tháng có dữ liệu và kỳ **`2026-01`** cho ca tháng rỗng. *(Có thể chạy thêm với `2026-12` nếu muốn xuất toàn bộ dữ liệu seed + lượt quét hiện có).*

### Ca thử 1 — Tháng có dữ liệu (`monthKey = "2026-11"`)

#### Bước 1: Tạo 2 bản ghi mẫu đầy đủ trường cho kỳ `2026-11`
Có thể gọi Lambda `rfid-qr-attendance-processor` (W2-03) với 2 test event sau (hoặc chạy trên CloudShell):

- Lượt 1 (RFID, ca sáng, đúng giờ — `07:05` giờ VN):
```json
{
  "eventId": "w2-05-rfid-1",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "RFID",
  "credentialId": "RFID-12345678",
  "scannedAt": "2026-11-17T00:05:00Z"
}
```

- Lượt 2 (QR, ca chiều, đi muộn — `13:10` giờ VN):
```json
{
  "eventId": "w2-05-qr-2",
  "deviceId": "rfid-qr-attendance-reader-01",
  "credentialType": "QR",
  "credentialId": "https://attendance.local/qr/emp-002",
  "scannedAt": "2026-11-17T06:10:00Z"
}
```

#### Bước 2: Chạy `rfid-qr-monthly-report`
Test event trên Lambda `rfid-qr-monthly-report`:

```json
{
  "monthKey": "2026-11"
}
```

- **Phản hồi Lambda mong đợi:**
```json
{
  "status": "OK",
  "monthKey": "2026-11",
  "bucket": "<REPORT_BUCKET>",
  "s3Key": "reports/2026-11/attendance.csv",
  "recordCount": 2
}
```

- **Nội dung `reports/2026-11/attendance.csv` mong đợi trên S3:**
```csv
employee_id,date,shift,check_in_time_vn,status,credential_type,device_id
emp-001,2026-11-17,MORNING,2026-11-17T07:05:00+07:00,ON_TIME,RFID,rfid-qr-attendance-reader-01
emp-002,2026-11-17,AFTERNOON,2026-11-17T13:10:00+07:00,LATE,QR,rfid-qr-attendance-reader-01
```

*(Lưu ý: Nếu chạy thêm với `{"monthKey": "2026-12"}` trên bảng chỉ mới có 5 bản ghi từ `infra/seed_dynamodb.py`, tệp `reports/2026-12/attendance.csv` sẽ có `recordCount = 5`, trong đó hai cột `credential_type` và `device_id` để trống đối với các bản ghi seed không có hai thuộc tính này:)*

```csv
employee_id,date,shift,check_in_time_vn,status,credential_type,device_id
emp-001,2026-12-10,MORNING,2026-12-10T07:05:00+07:00,ON_TIME,,
emp-001,2026-12-10,AFTERNOON,2026-12-10T13:06:00+07:00,LATE,,
emp-002,2026-12-10,MORNING,2026-12-10T07:12:00+07:00,LATE,,
emp-003,2026-12-10,MORNING,2026-12-10T06:55:00+07:00,ON_TIME,,
emp-004,2026-12-10,AFTERNOON,2026-12-10T13:00:00+07:00,ON_TIME,,
```

### Ca thử 2 — Tháng rỗng (`monthKey = "2026-01"`)

Test event trên Lambda `rfid-qr-monthly-report`:

```json
{
  "monthKey": "2026-01"
}
```

- **Phản hồi Lambda mong đợi:**
```json
{
  "status": "OK",
  "monthKey": "2026-01",
  "bucket": "<REPORT_BUCKET>",
  "s3Key": "reports/2026-01/attendance.csv",
  "recordCount": 0
}
```

- **Nội dung `reports/2026-01/attendance.csv` mong đợi trên S3 (chỉ có hàng tiêu đề):**
```csv
employee_id,date,shift,check_in_time_vn,status,credential_type,device_id
```

### Lệnh CloudShell để TV1 lấy kết quả từ DynamoDB và S3 gửi TV2 đối chiếu

Thay `<REPORT_BUCKET>` bằng tên bucket thực tế trên Learner Lab:

```bash
BUCKET="<REPORT_BUCKET>"

# 1. Kiểm tra dữ liệu nguồn trong DynamoDB cho hai tháng
aws dynamodb query --region us-east-1 --table-name AttendanceRecords --consistent-read \
  --key-condition-expression "monthKey = :m" \
  --expression-attribute-values '{":m":{"S":"2026-11"}}' --no-cli-pager

aws dynamodb query --region us-east-1 --table-name AttendanceRecords --consistent-read \
  --key-condition-expression "monthKey = :m" \
  --expression-attribute-values '{":m":{"S":"2026-01"}}' --no-cli-pager

# 2. Tải và in nội dung hai tệp CSV từ S3 để đối chiếu
aws s3 cp "s3://$BUCKET/reports/2026-11/attendance.csv" -
aws s3 cp "s3://$BUCKET/reports/2026-01/attendance.csv" -
```

# Minh chứng của thành viên 2:
[Minh chứng đã tạo Lambda Function attendance.py và monthly_report.py](evidence.pdf)

---

# Triển khai tự động `admin_api`, `monthly_report`, `admin/index.html` và API Gateway (W3-02, Issue #17)

Script [`lambda/setup_admin_api_monthly_report.py`](setup_admin_api_monthly_report.py) tự động đóng gói, cấu hình và cho phép chạy lại nhiều lần (idempotent) trên AWS Learner Lab:

1. Upload `admin/index.html` lên S3 bucket với key `admin/index.html` (`Content-Type: text/html; charset=utf-8`), khớp với key Lambda quản trị đọc.
2. Đóng gói ZIP in-memory và tạo/cập nhật hai hàm Lambda dùng `LabRole` (Python 3.12, timeout `15s`):
   - `rfid-qr-monthly-report` (`REPORT_BUCKET`, `RECORDS_TABLE=AttendanceRecords`)
   - `rfid-qr-admin-api` (`REPORT_BUCKET`, `ATTENDANCE_RECORDS_TABLE`, `ATTENDANCE_CREDENTIALS_TABLE`, `MONTHLY_REPORT_FUNCTION_NAME`)
3. Tạo hoặc dùng lại HTTP API Gateway `rfid-qr-attendance-admin-api` (bật CORS), tích hợp `AWS_PROXY` (`PayloadFormatVersion=2.0`), gắn 3 route (`GET /admin`, `GET /attendance`, `POST /reports/monthly`), stage `$default` (`AutoDeploy=True`) và cấp quyền `lambda:InvokeFunction` cho `apigateway.amazonaws.com`.
4. Cấu hình CORS trên bucket S3 cho phép `GET` từ origin của API Gateway vừa tạo hoặc dùng lại, để JavaScript xem trước CSV qua presigned URL. Script giữ các rule CORS khác và cập nhật rule `attendance-dashboard-csv-preview` khi endpoint thay đổi. Danh tính chạy script cần quyền `s3:GetBucketCORS` và `s3:PutBucketCORS`; bucket vẫn riêng tư, URL vẫn cần chữ ký hợp lệ.

## Tham số dòng lệnh

| Tham số | Bắt buộc | Mặc định | Mô tả |
| --- | --- | --- | --- |
| `--bucket` | Có | — | Tên S3 bucket báo cáo (cũng là nơi lưu `admin/index.html`) |
| `--region` | Không | `us-east-1` | AWS Region triển khai |
| `--role-name` | Không | `LabRole` | Tên IAM Role có sẵn trong Learner Lab |
| `--admin-function` | Không | `rfid-qr-admin-api` | Tên hàm Lambda API quản trị |
| `--monthly-function` | Không | `rfid-qr-monthly-report` | Tên hàm Lambda xuất báo cáo tháng |
| `--api-name` | Không | `rfid-qr-attendance-admin-api` | Tên HTTP API Gateway |

## Lệnh chạy

Chạy từ thư mục gốc của repository (thay `<ten-bucket-s3>` bằng bucket thực tế, ví dụ `w1-attendance-reports-1210`):

```bash
python lambda/setup_admin_api_monthly_report.py --bucket <ten-bucket-s3> --region us-east-1
```

Sau khi chạy xong và thấy `Status : PASS`, script sẽ in ra **Invoke URL** cùng 3 đường dẫn để kiểm tra trực tiếp trên trình duyệt / `curl`:
- Trang quản trị: `<Invoke URL>/admin`
- Tra cứu điểm danh: `<Invoke URL>/attendance?month=2026-12`
- Xuất báo cáo tháng (`POST`): `<Invoke URL>/reports/monthly` (body JSON `{"month": "2026-12"}`)

# Minh chứng của thành viên 2:
[Minh chứng đã tạo Lambda Function admin-api và triên khai thành công bằng script lambda/setup_admin_api_monthly_report.py](evidence.pdf)


## Bảo vệ API bằng Amazon Cognito và scope (W3-04, Issue #19)

Làm theo [hướng dẫn từng bước cho TV1](../docs/cognito-tv1-setup.md) để tạo User Pool, tắt tự đăng ký, tạo public App Client, managed login và hai custom scope. Script triển khai cấu hình API Gateway; việc tạo User Pool, resource server và App Client thực hiện trong Cognito Console.

| Route | Authorization | Scope bắt buộc |
| --- | --- | --- |
| `GET /admin` | `NONE` | Không có |
| `GET /attendance` | `JWT` | `attendance-api/attendance.read` |
| `POST /reports/monthly` | `JWT` | `attendance-api/reports.write` |

Lần đầu bật bảo vệ, truyền cả hai tham số Cognito:

```powershell
.\.venv\Scripts\python.exe lambda/setup_admin_api_monthly_report.py `
  --bucket <bucket-TV1> `
  --region us-east-1 `
  --cognito-issuer "https://cognito-idp.us-east-1.amazonaws.com/<User-Pool-ID-TV1>" `
  --cognito-audience "<App-Client-ID-TV1>"
```

Script tạo/cập nhật JWT authorizer, thêm header `Authorization` vào CORS và gắn đúng scope tương ứng cho từng route dữ liệu. Frontend yêu cầu cả hai scope và gửi access token; không dùng ID token cho API.

Các lần sau có thể bỏ hai tham số Cognito: script dùng lại JWT authorizer hiện có và kiểm tra/sửa lại scope của hai route. Scope thiếu, sai hoặc thừa đều được thay bằng đúng scope trong bảng; `GET /admin` luôn công khai, không yêu cầu scope. Nếu không tìm thấy JWT authorizer và chưa truyền issuer/audience, script báo lỗi thay vì tạo route dữ liệu công khai. `Status : PASS` chỉ xác nhận script chạy xong, chưa thay thế kiểm thử đăng nhập và API thật.

Lệnh chỉ có `--bucket` trong phần W3-02 ở trên dành cho triển khai lại khi đã có JWT authorizer. Với Lab mới chưa có HTTP API, tạo API rỗng để lấy Invoke URL theo bước 1 của hướng dẫn TV1, rồi cấu hình Cognito và chạy lệnh đầy đủ ở trên.

Đặc tả mã 401/403 và request nằm trong [tài liệu API](../docs/api.md). Lưu minh chứng TV1 tại `docs/evidence/week-3/`; che token, mật khẩu và presigned URL khi đưa vào repository.
