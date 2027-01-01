# Minh chứng dọn tài nguyên ngày 31/12/2026

Thực hiện theo yêu cầu trực tiếp của chủ dự án. Boto3 thực hiện các lệnh AWS; tab AWS Console trên Brave được dùng để đọc và chụp kết quả thực tế. Không chỉnh sửa dữ liệu hiển thị để tạo minh chứng. Ảnh sau dọn được chụp phần nội dung trang, giữ tên dịch vụ, tài khoản/Region và kết quả; loại dải chân trang khỏi khung chụp để không dính con trỏ.

## Kết quả và dữ liệu gốc

- Account: `511321204334`; Region: `us-east-1`.
- [Nhật ký thao tác](actions.json): 37 thao tác AWS thành công, gồm ngừng nguồn kích hoạt và xóa tài nguyên.
- [Xác minh độc lập](verification.json): toàn bộ 23 tài nguyên gốc trong danh sách kiểm tra có trạng thái `ABSENT`; `LabRole` và Default VPC `vpc-0bda5ccd0eab34c06` vẫn hiện diện.
- [Tóm tắt sao lưu](backup-summary.json): 5 item AttendanceCredentials, 48 item AttendanceRecords, 1 item bảng thử tuần 1, 6 object S3, 4 gói mã Lambda và log của 4 hàm. Bản sao và bản sao thứ hai trên cùng máy đã được kiểm tra SHA-256 trước khi dọn. Đây không phải sao lưu từ xa; mật khẩu Cognito không xuất được.
- [Kiểm kê trước khi xóa](../cleanup-before-inventory.json).
- [Nội dung mục 6.2](../../../section-6-2-cleanup.md).

## Ảnh chính cho mục 6.2

| Tệp | Caption gợi ý |
|---|---|
| [01-dynamodb-after.jpg](01-dynamodb-after.jpg) | Hình 6.2. Danh sách DynamoDB tại us-east-1 không còn bảng sau khi xóa AttendanceCredentials, AttendanceRecords và bảng thử nghiệm tuần 1. |
| [02-s3-after.jpg](02-s3-after.jpg) | Hình 6.3. Danh sách S3 không còn bucket sau khi giải phóng bucket báo cáo của dự án và bucket thử nghiệm tuần 1. |
| [03-lambda-after.jpg](03-lambda-after.jpg) | Hình 6.4. Các hàm Lambda của dự án đã được xóa; năm hàm dùng chung của Learner Lab được giữ nguyên. |

## Ảnh bổ sung cho phụ lục

| Tệp | Caption gợi ý |
|---|---|
| [00-dynamodb-before.jpg](00-dynamodb-before.jpg) | Ba bảng DynamoDB còn hoạt động trước khi dọn dẹp. |
| [04-api-gateway-after.jpg](04-api-gateway-after.jpg) | Danh sách API Gateway không còn API sau khi xóa API quản trị và API thử nghiệm tuần 1. |
| [05-iot-rules-after.jpg](05-iot-rules-after.jpg) | AWS IoT Core không còn IoT Rule trong us-east-1 sau khi dọn hai rule của dự án. |
| [06-iot-things-after.jpg](06-iot-things-after.jpg) | Danh sách Things không còn đầu đọc mô phỏng sau khi dọn thiết bị IoT của dự án. |
| [08-sns-after.jpg](08-sns-after.jpg) | Hai SNS topic của dự án đã được xóa; topic RedshiftSNS dùng chung của Lab được giữ nguyên. |
| [09-cloudwatch-after.jpg](09-cloudwatch-after.jpg) | Log group của các hàm dự án đã được xóa; ba log group dùng chung của Lab được giữ nguyên. |

Ảnh [07-cognito-after.jpg](07-cognito-after.jpg) chỉ hiển thị giao diện khởi tạo Cognito, không có bộ đếm User Pool. Không dùng riêng ảnh này để khẳng định đã xóa pool. Bằng chứng xác định là DeleteUserPool thành công trong actions.json và DescribeUserPool trả ResourceNotFoundException trong verification.json. Domain và App Client cũng có lệnh xóa thành công.

## Phạm vi xóa

| Nhóm | Tài nguyên đã xóa |
|---|---|
| DynamoDB | AttendanceCredentials; AttendanceRecords; w1-attendance-test |
| S3 | rfid-qr-attendance-reports (5 object); w1-attendance-test (1 object) |
| Lambda | rfid-qr-attendance-processor; rfid-qr-admin-api; rfid-qr-monthly-report; w1-attendance-test |
| HTTP API | audc29xgqb; bj129tp8oc, gồm cấu hình route/integration/authorizer thuộc các API |
| IoT Core | attendance_scans_to_lambda; w1_attendance_test; Thing rfid-qr-attendance-reader-01; certificate và policy chuyên dụng của đầu đọc |
| Cognito | Domain us-east-1twvo3cux4; App Client rfid-qr-admin; User Pool us-east-1_TwVO3CUx4 |
| SNS | rfid-qr-attendance-late-alerts; w1-attendance-report |
| CloudWatch Logs | Bốn log group /aws/lambda/ tương ứng bốn hàm đã xóa |

Không xóa IAM Role, VPC, Lambda, SNS hoặc log group dùng chung của Lab. Không xóa báo cáo Word hay mã nguồn/dữ liệu cục bộ. Endpoint admin và kết nối thiết bị cũ không còn dùng được sau dọn; cần triển khai lại để demo.

Danh sách 23 mục không có nghĩa toàn bộ tài khoản AWS trống. IoT GetTopicRule có thể trả UnauthorizedException sau khi rule bị xóa trong Lab; kết luận dựa trên ListTopicRules đủ các trang và ảnh Rules (0), không suy diễn từ lỗi quyền. SNS trả mã NotFound được ghi nhận đúng là không tồn tại.

AI hỗ trợ chuẩn bị và chạy quy trình theo yêu cầu người dùng, kiểm tra phản hồi AWS, chụp/sắp xếp ảnh và soạn nội dung mục 6.2. Không dùng AI tạo ảnh giả Console.
