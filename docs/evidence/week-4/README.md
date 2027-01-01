# Minh chứng tuần 4

## W4-03 — Chi phí, sao lưu và kế hoạch dọn tài nguyên (#24)

Kiểm tra ngày 28/12/2026 trên Lab chính TV1. Không thay đổi hoặc xóa tài nguyên, việc dọn sau video và báo cáo do TV1 tự thực hiện. [Tài liệu chi phí và trạng thái giữ tài nguyên](../../cost-cleanup.md) ghi số liệu chi phí, thời điểm kiểm tra, tài nguyên giữ lại và phần việc còn lại sau demo.

| Minh chứng | Tệp |
|---|---|
| Tài nguyên, Cognito/App Client/domain, JWT authorizer, cấu hình và Cost Explorer API | [JSON kiểm kê](tv1-w4-03-inventory.json) |
| Nội dung DynamoDB và các CSV S3 hiện có | [Bản sao dữ liệu](tv1-w4-03-data-snapshot.json) |
| Số liệu và thời điểm đọc giao diện | [Quan sát Console](tv1-w4-03-console-observations.json) |
| Cost Explorer tháng hiện tại, $0.01 sau làm tròn | [Ảnh chi phí](tv1-w4-03-cost-explorer.jpg) |
| Learner Lab hiển thị Used $0 of $50 | [Ảnh ngân sách Lab](tv1-w4-03-lab-budget.jpg) |
| Kích thước và SHA-256 các tệp đã lưu cục bộ | [Manifest](tv1-w4-03-backup-manifest.csv) |

Tổng UnblendedCost API là 0.0125872908 USD, Estimated=true, kỳ 01/12 đến trước 29/12/2026 UTC, phạm vi toàn tài khoản. Số dùng $0 trên Lab là giá trị hiển thị, không chứng minh chi phí chính xác bằng 0. Mới lưu dữ liệu và tài liệu hiện có, chưa hoàn tất bản sao video và báo cáo cuối.

## W4-01 — Kiểm thử hồi quy (#22)

[Ma trận expected/actual và kết quả](tv1-w4-01-test-results.md) phân biệt 18 ca MQTT có thời gian mô phỏng với 6 lượt giờ thật dùng lại từ #73. [JSON AWS](tv1-w4-01-regression.json) lưu eventId, Request ID, thời gian gửi thật, log Lambda và trạng thái DynamoDB trước/sau. [Kiểm thử offline](tv1-w4-01-offline-tests.txt) và [kiểm tra lại dữ liệu #73](tv1-w4-01-reused-evidence.json) được lưu riêng.

## W4-07 — Trang điểm danh local (#73)

**Kiểm thử lại trong ca ngày 28/12** · [6 lượt quét theo giờ thật, ảnh giao diện và log AWS tại commit 58a9b61](tv1-w4-07-test-results.md).

## Ảnh Console và admin ngày 28/12/2026

Các ảnh JPEG được chụp trực tiếp từ nội dung trình duyệt, không có con trỏ hoặc lớp điều khiển Codex. AWS Console ở Account 511321204334, Region us-east-1. CloudWatch dùng UTC, dashboard và checkIn dùng UTC+7. Chỉ thay đổi bộ lọc hiển thị khi chụp, không sửa dữ liệu AWS.

| Minh chứng | Tệp |
|---|---|
| Lambda xử lý đi muộn, có mã SNS | [CloudWatch LATE](tv1-w4-07-cloudwatch-late.jpg) |
| Quét QR trùng lượt RFID sau 5 giây | [CloudWatch DUPLICATE](tv1-w4-07-cloudwatch-duplicate.jpg) |
| Thẻ bị vô hiệu hóa | [CloudWatch INACTIVE_CREDENTIAL](tv1-w4-07-cloudwatch-inactive.jpg) |
| Mã không tồn tại | [CloudWatch UNKNOWN_CREDENTIAL](tv1-w4-07-cloudwatch-unknown.jpg) |
| Lọc ngày 28/12, trả về đúng hai bản ghi | [DynamoDB bảng](tv1-w4-07-dynamodb.jpg) |
| Chi tiết giờ vào và eventId của emp-001 | [DynamoDB RFID JSON](tv1-w4-07-dynamodb-rfid.jpg) |
| Dashboard lọc ngày 28/12, hai dòng LATE | [Web admin](tv1-w4-07-admin.jpg) |
| Email SNS báo emp-001 đi muộn lúc 08:46:49 ngày 28/12 | [Email đi muộn](tv1-w4-07-sns-late.png) |
| Email SNS báo thẻ RFID bị vô hiệu hóa lúc 08:46:58 ngày 28/12 | [Email thẻ bị khóa](tv1-w4-07-sns-invalid.png) |

TV1 đã bổ sung hai ảnh email thực nhận từ AWS Notifications ngày 28/12/2026. Email đi muộn có mã nhân viên emp-001, giờ vào `2026-12-28T08:46:49+07:00` và recordKey `emp-001#2026-12-28#MORNING`, khớp DynamoDB và CloudWatch. Email thẻ bị khóa có trạng thái `INACTIVE_CREDENTIAL`, thời gian quét `2026-12-28T08:46:58+07:00` và eventId `2dc32d56-95cb-4f79-9bfe-36927a7804d6`, khớp log Lambda. Hai ảnh xác nhận email đã đến hộp thư cho hai ca này. Email của ca mã không tồn tại và emp-002 chưa được đối chiếu riêng trong bộ ảnh này.

## Lịch sử kiểm thử ngày 27/12/2026

Môi trường TV1, us-east-1, giờ Việt Nam. Server chạy trên 127.0.0.1:8765. Mã nguồn đang làm việc trên nhánh `feat/73-local-reader`, nền `5693e35` cùng các thay đổi chưa commit của #73. Kiểm thử offline bằng pytest với 49 ca và 19 subtest đạt, trong đó 10 ca kiểm tra HTTP local dùng reader giả lập.

## Danh sách thẻ từ DynamoDB

Sau lần quét trên Edge, trang đã chuyển từ danh sách mẫu cố định sang đọc AttendanceCredentials mỗi khi tải trang. Trên Brave, giao diện hiển thị đủ 5 nhân viên, đánh dấu emp-005 bị vô hiệu hóa và đổi đúng mã khi chuyển emp-002 từ RFID sang QR. Lần kiểm tra này không gửi thêm lượt quét. Bộ kiểm thử riêng cho reader sau thay đổi đạt 11/11 ca, gồm cả phân trang, bảng rỗng và lỗi AWS.

## Quét trên Edge theo đồng hồ máy (bản dùng danh sách mẫu)

Mỗi lượt trả HTTP 200 và PUBLISHED. [Log CloudWatch và truy vấn DynamoDB trước khi chạy ca mô phỏng](73-real.json) lưu mã sự kiện, Request ID và thời điểm đối chiếu. Lambda kiểm tra giờ trước khi tra thẻ. Cả bốn lượt đều ngoài ca, không ghi công. Các ảnh giao diện cũ đã được loại khỏi bộ minh chứng, kết quả vẫn được lưu trong JSON.

| Giờ | Lượt quét | Mong đợi và thực tế | Kết quả |
|---|---|---|---|
| 19:40:13 | RFID emp-001 | OUTSIDE_SHIFT | Đạt |
| 19:40:16 | QR emp-002 | OUTSIDE_SHIFT | Đạt |
| 19:40:18 | RFID emp-005 | OUTSIDE_SHIFT | Đạt |
| 19:40:19 | RFID emp-001 lần hai | OUTSIDE_SHIFT | Đạt |

## Gửi MQTT trực tiếp với trường scannedAt mô phỏng

[Payload, log Lambda và hai bản ghi DynamoDB](73-simulated.json) được đối chiếu theo eventId. Các bản tin này đi qua IoT Core trên Lab chính, dùng cùng thiết bị và topic, không đi qua trình duyệt. Khoảng cách 5 giây áp dụng cho scannedAt.

| Giờ mô phỏng | Ca thử | Mong đợi và thực tế | Kết quả |
|---|---|---|---|
| 07:00:00 | RFID emp-001 | ON_TIME, ghi nhận lần đầu | Đạt |
| 07:00:05 | RFID emp-001 lặp lại | DUPLICATE, giữ eventId đầu | Đạt |
| 07:02:00 | QR emp-002 | ON_TIME, ghi nhận lần đầu | Đạt |
| 07:03:00 | RFID emp-005 bị khóa | INACTIVE_CREDENTIAL, không ghi công, có notificationMessageId | Đạt |

SNS đã nhận cảnh báo của lượt mô phỏng ngày 27/12. Bộ ảnh email ngày 28/12 ở trên thuộc lần kiểm thử theo giờ thật hôm sau.

## Đối chiếu web admin sau đăng nhập Cognito

Dashboard tháng 12/2026 hiển thị đúng hai dòng ngày 27/12/2026, khớp với [bản ghi DynamoDB của các lượt mô phỏng](73-simulated.json).

| Nhân viên | Ca | Giờ vào (UTC+7) | Phương thức | Trạng thái |
|---|---|---|---|---|
| emp-001 | Sáng | 07:00:00 | RFID | Đúng giờ (ON_TIME) |
| emp-002 | Sáng | 07:02:00 | QR | Đúng giờ (ON_TIME) |

Không có dòng thứ hai cho emp-001 hay bản ghi cho emp-005 trong ngày này. Khi quay video #27, chọn nhân viên chưa có bản ghi trong ca và quét trong giờ nhận điểm danh để minh họa ghi công từ trình duyệt.
