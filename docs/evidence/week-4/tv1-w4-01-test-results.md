# W4-01 — Kiểm thử hồi quy luồng điểm danh (#22)

Phiên kiểm thử trên Lab TV1 Account 511321204334, Region us-east-1, commit `45d462378633b7f704bb53242df7770e20cb9fae`. Đã kiểm tra Lambda khớp mã nguồn sau chuẩn hóa xuống dòng CRLF/LF, không triển khai lại hoặc đổi cấu hình.

Bắt đầu AWS `2026-12-28T02:15:04.304584+00:00`, kết thúc `2026-12-28T02:18:39.498688+00:00`. Đây là thời điểm thực thi tự động, không thay thế worklog giờ làm thực tế của thành viên.

## Kết quả

- Kiểm thử offline toàn bộ thư mục tests đạt **51 passed, 19 subtests passed** tại cùng commit. [Tóm tắt lệnh và kết quả đã quan sát](tv1-w4-01-offline-tests.txt).
- **18/18 ca MQTT mới đạt**, có log Lambda, Request ID và đối chiếu DynamoDB. Mọi `scannedAt` trong bảng dưới đều **MÔ PHỎNG**.
- Tái sử dụng 6 lượt theo giờ thật của #73 cho RFID/QR, thẻ bị khóa, mã không tồn tại, quét trùng sau 5 giây và reader CLI.
- Không phát hiện lỗi chặn demo trong phạm vi các ca này.

## Ma trận MQTT mới — thời gian mô phỏng

Payload gửi bằng công cụ `infra/test_w4_attendance.py` tới topic `attendance/scans`, không qua giao diện local. Đồng hồ AWS và thời gian ghi log là thật. Trường `scannedAt` được chủ động đặt sang các mốc nghiệp vụ dưới đây. Thiết bị vẫn là reader được cấp certificate, nhân viên emp-004.

| Ca | Giờ Việt Nam MÔ PHỎNG | Loại | Mong đợi | Thực tế | Kết quả |
|---|---|---|---|---|---|
| before-morning | 2027-01-20T05:59:59+07:00 | RFID | OUTSIDE_SHIFT | OUTSIDE_SHIFT | PASS |
| morning-start | 2027-01-20T06:00:00+07:00 | RFID | ON_TIME | ON_TIME | PASS |
| duplicate-five-seconds | 2027-01-20T06:00:05+07:00 | QR | DUPLICATE | DUPLICATE | PASS |
| morning-cutoff | 2027-01-21T07:05:00+07:00 | QR | ON_TIME | ON_TIME | PASS |
| morning-cutoff-plus-second | 2027-01-22T07:05:01+07:00 | RFID | LATE | LATE | PASS |
| morning-late | 2027-01-23T07:06:00+07:00 | QR | LATE | LATE | PASS |
| morning-end | 2027-01-20T11:00:00+07:00 | RFID | OUTSIDE_SHIFT | OUTSIDE_SHIFT | PASS |
| before-afternoon | 2027-01-20T11:59:59+07:00 | RFID | OUTSIDE_SHIFT | OUTSIDE_SHIFT | PASS |
| afternoon-start | 2027-01-20T12:00:00+07:00 | QR | ON_TIME | ON_TIME | PASS |
| afternoon-cutoff | 2027-01-21T13:05:00+07:00 | RFID | ON_TIME | ON_TIME | PASS |
| afternoon-cutoff-plus-second | 2027-01-22T13:05:01+07:00 | QR | LATE | LATE | PASS |
| afternoon-late | 2027-01-23T13:06:00+07:00 | RFID | LATE | LATE | PASS |
| afternoon-end | 2027-01-20T17:00:00+07:00 | RFID | OUTSIDE_SHIFT | OUTSIDE_SHIFT | PASS |
| missing-field | 2027-01-24T07:00:00+07:00 | RFID | INVALID_PAYLOAD | INVALID_PAYLOAD | PASS |
| holiday-on-time | 2027-01-01T07:00:00+07:00 | RFID | HOLIDAY | HOLIDAY | PASS |
| holiday-late | 2027-01-01T13:06:00+07:00 | QR | HOLIDAY | HOLIDAY | PASS |
| year-rollover | 2027-01-01T06:05:00+07:00 | RFID | HOLIDAY | HOLIDAY | PASS |
| month-rollover | 2027-03-01T06:05:00+07:00 | QR | ON_TIME | ON_TIME | PASS |

Ca `year-rollover` gửi UTC ngày 31/12/2026 nhưng thuộc ngày lễ 01/01/2027 tại Việt Nam. Ca `month-rollover` gửi UTC ngày 28/02/2027, được ghi vào ngày 01/03/2027 và monthKey 2027-03.

Ca `duplicate-five-seconds` đổi RFID sang QR cùng nhân viên và đặt scannedAt cách nhau 5 giây. Khoảng cách gửi thực tế phụ thuộc thời gian chờ log. Ca quét cách nhau 5 giây theo đồng hồ thật đã có trong #73.

## Đối chiếu dữ liệu và thông báo

### Ảnh AWS cho các yêu cầu chính của #22

Các ảnh chụp trực tiếp AWS Console, không có con trỏ Codex. Thời gian nghiệp vụ trong các ca này là **MÔ PHỎNG**, thể hiện bằng tiền tố eventId `w4-22-simulated-`. Timestamp CloudWatch là thời gian AWS xử lý thật.

| Nội dung | Ảnh |
|---|---|
| 07:05 đúng giờ, ON_TIME | [CloudWatch](tv1-w4-01-cw-morning-cutoff.jpg) |
| 07:06 đi muộn, LATE và SNS MessageId | [CloudWatch](tv1-w4-01-cw-morning-late.jpg) |
| 11:00 ngoài ca, OUTSIDE_SHIFT | [CloudWatch](tv1-w4-01-cw-morning-end.jpg) |
| Thiếu credentialId, INVALID_PAYLOAD | [CloudWatch](tv1-w4-01-cw-missing-field.jpg) |
| Sau quét trùng vẫn giữ eventId và checkIn của lượt đầu | [DynamoDB](tv1-w4-01-ddb-duplicate-original.jpg) |

Minh chứng RFID/QR, mã không tồn tại, cảnh báo SNS và trạng thái DUPLICATE được dùng lại từ #73 ở phần dưới. Các ca mở rộng khác có payload và log trong JSON, không chụp thêm ảnh riêng. Email của các lượt #22 mới do TV1 tự bổ sung.

[JSON kết quả](tv1-w4-01-regression.json) lưu payload, expected/actual, Pass/Fail, thời điểm gửi thật, outcomes kèm eventId/Request ID, bản ghi sau mỗi lượt và ảnh chụp dữ liệu trước/sau dạng JSON.

Trước khi chạy, 12 khóa mục tiêu đều trống. Sau khi chạy có 9 bản ghi thử mới. Các ca ngoài ca, thiếu trường và ngày lễ không tạo bản ghi mới. Ca trùng giữ eventId/checkIn của lần đầu. Ngày lễ bị chặn ở cả ca sáng và ca chiều, không có notificationMessageId.

Bốn ca LATE có notificationMessageId, các ca ON_TIME/DUPLICATE/OUTSIDE_SHIFT/INVALID_PAYLOAD/HOLIDAY không có mã gửi SNS trong outcomes. Log không có kết quả bất thường trong tập eventId kiểm thử. Không dùng sự vắng mặt của mã SNS làm bằng chứng email tuyệt đối không phát sinh. Chưa kiểm tra email của bốn cảnh báo mới trong hộp thư. Ảnh email #73 chỉ xác nhận việc nhận email của các lượt #73 tương ứng.

Các bản ghi thử có eventId bắt đầu bằng `w4-22-simulated-20261228T021500Z`. Giữ lại làm minh chứng, không xóa dữ liệu trong lần kiểm thử này.

## Minh chứng #73 được dùng lại — thời gian thật

Nguồn [kết quả #73](tv1-w4-07-test-results.md), [log AWS #73](tv1-w4-07-aws-results.json), [eventId trình duyệt](tv1-w4-07-browser-events.json). Đây là lượt chạy ngày 28/12 trước phiên hồi quy, không được tính thành lượt mới của #22. [Kiểm tra lại DynamoDB](tv1-w4-01-reused-evidence.json) xác nhận hai bản ghi #73 còn nguyên eventId/checkIn/status.

| Ca cũ | Expected / actual | Minh chứng |
|---|---|---|
| RFID emp-001 và QR emp-002 đi muộn | LATE / LATE | [Log đi muộn](tv1-w4-07-cloudwatch-late.jpg), [admin](tv1-w4-07-admin.jpg), [DynamoDB](tv1-w4-07-dynamodb.jpg), [email đi muộn emp-001](tv1-w4-07-sns-late.png) |
| Đổi RFID sang QR sau 5 giây, cùng người/ca | DUPLICATE / DUPLICATE | [Log trùng](tv1-w4-07-cloudwatch-duplicate.jpg) |
| RFID bị khóa | INACTIVE_CREDENTIAL / INACTIVE_CREDENTIAL | [Log](tv1-w4-07-cloudwatch-inactive.jpg), [email](tv1-w4-07-sns-invalid.png) |
| QR không tồn tại | UNKNOWN_CREDENTIAL / UNKNOWN_CREDENTIAL | [Log](tv1-w4-07-cloudwatch-unknown.jpg) |
| Reader CLI chạy như cũ | DUPLICATE / DUPLICATE | [eventId 5ab5d3d3-35ba-42d1-a5e6-95dd6ab72a69 trong JSON](tv1-w4-07-aws-results.json) |

## Chạy lại

Chạy `python infra/test_w4_attendance.py` để preflight chỉ đọc. Thêm `--execute` để gửi MQTT và tạo dữ liệu/cảnh báo. Script dừng nếu các khóa đã có dữ liệu hoặc tệp kết quả tồn tại. Để chạy một đợt mới, chọn bộ ngày/nhân viên trống và đường dẫn output mới, giữ các kết quả cũ. Không xóa hoặc ghi đè minh chứng để chạy lại.
