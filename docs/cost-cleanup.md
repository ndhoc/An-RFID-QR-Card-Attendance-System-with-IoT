# Kiểm tra chi phí, lưu minh chứng và kế hoạch dọn tài nguyên AWS (#24)

## Trạng thái thực hiện

Theo yêu cầu của TV1, phiên này chỉ đọc AWS và lưu minh chứng cục bộ. Không thay đổi hoặc xóa tài nguyên AWS. TV1 tự quyết định việc dọn sau khi hoàn tất video và báo cáo. Không có lệnh hay script xóa tự động trong bộ kiểm kê này.

Đã hoàn thành kiểm kê tài nguyên dự án, đọc chi phí/ngân sách và sao lưu dữ liệu hiện có. Chưa thực hiện dọn tài nguyên. Video và báo cáo cuối còn cần hoàn thiện, kiểm tra và lưu bản sao trước khi TV1 tự dọn. Issue #24 chưa nên coi là đã hoàn thành mục xóa tài nguyên.

## Phạm vi và thời điểm

Account `511321204334`. Mã nguồn nền `d299623708db1c799fdb79b07d42dbe6fe705e74`. Kiểm kê từ `2026-12-28T02:35:28.374979+00:00` đến `2026-12-28T02:35:49.266183+00:00`, bổ sung cấu hình công khai tại `2026-12-28T02:38:26.628571+00:00`. Các mốc này dùng UTC, cộng 7 giờ để đổi sang giờ Việt Nam.

Kiểm tra các dịch vụ dự án ở us-east-1 và us-west-2 bằng tên RFID/attendance/w1, đồng thời theo issuer từ JWT authorizer để tìm đúng User Pool có tên chung. Không phải kiểm toán tất cả tài nguyên của tài khoản. Không tìm thấy tài nguyên phù hợp bộ lọc của các dịch vụ đã kiểm tra ở us-west-2. S3 được liệt kê toàn tài khoản rồi đọc Region từng bucket phù hợp.

Nguồn chính là [JSON kiểm kê](evidence/week-4/tv1-w4-03-inventory.json). Script [inspect_w4_resources.py](../infra/inspect_w4_resources.py) chỉ sử dụng các API get/list/describe của AWS, chạy bằng credentials project. Kết quả không chứa access token, client secret, private key hoặc nội dung file credentials.

## Tài nguyên giữ nguyên để quay demo và hoàn thiện báo cáo

Các tài nguyên dưới đây ở us-east-1. Trạng thái xử lý hiện tại của tất cả là **GIỮ NGUYÊN**.

| Nhóm | Tài nguyên/cấu hình | Vai trò |
|---|---|---|
| IoT Core | Thing rfid-qr-attendance-reader-01, certificate ACTIVE, policy rfid-qr-attendance-reader-policy | Reader gửi MQTT có TLS vào attendance/scans |
| IoT Rule | attendance_scans_to_lambda, đang bật | Chuyển sự kiện sang Lambda chấm công |
| Lambda | rfid-qr-attendance-processor, rfid-qr-admin-api, rfid-qr-monthly-report | Chấm công, giao diện/API và báo cáo CSV, dùng LabRole |
| DynamoDB | AttendanceCredentials, AttendanceRecords đều ACTIVE | Nhân viên/thẻ và chấm công |
| S3 | rfid-qr-attendance-reports | HTML admin và báo cáo; chặn đủ 4 tùy chọn public access |
| HTTP API | rfid-qr-attendance-admin-api, audc29xgqb, stage $default | Cung cấp HTTPS cho admin và API |
| JWT authorizer | cognito-jwt-authorizer, 63q3sy | Bảo vệ hai route dữ liệu theo token và scope |
| Cognito | User pool - 4zod57, us-east-1_TwVO3CUx4 | Lưu tài khoản quản trị, chỉ admin tạo user |
| App Client | rfid-qr-admin, 5k0mje3vkdltho3ria0h6nf941, không có client secret | OAuth code flow, callback/admin, scope đọc và xuất báo cáo |
| Domain Cognito | us-east-1twvo3cux4 | Managed login và đăng xuất |
| SNS | rfid-qr-attendance-late-alerts, 1 email subscription đã xác nhận | Cảnh báo đi muộn và thẻ lỗi |
| CloudWatch Logs | Ba log group /aws/lambda/rfid-qr-* | Đối chiếu eventId, Request ID và kết quả |
| IAM/Lab | LabRole và tài nguyên dùng chung của Learner Lab | Giữ nguyên, không đưa vào danh sách dọn của dự án |

Route GET /admin có AuthorizationType NONE để tải trang đăng nhập. GET /attendance dùng JWT và scope attendance-api/attendance.read. POST /reports/monthly dùng JWT và scope attendance-api/reports.write. Issuer khớp pool, audience khớp App Client. Public environment trong JSON lưu tên bảng, bucket, Lambda báo cáo, SNS topic và HOLIDAY_DATES=2027-01-01.

App Client, domain và authorizer được kiểm kê cùng các liên kết để giữ đầy đủ luồng đăng nhập, tra cứu và xuất báo cáo khi demo.

## Tài nguyên thử cũ — chỉ ghi nhận, chưa dọn

| Tài nguyên | Ghi nhận | Xử lý hiện tại |
|---|---|---|
| Rule w1_attendance_test | Vẫn bật, cùng SQL SELECT * FROM 'attendance/scans', gọi Lambda w1-attendance-test | Giữ nguyên; mỗi bản tin có thể vào cả hai rule |
| Lambda w1-attendance-test | Python 3.10, dùng LabRole, REPORT_BUCKET=w1-attendance-test | Giữ nguyên |
| DynamoDB w1-attendance-test | ACTIVE, dùng minh chứng tuần 1 | Giữ nguyên |
| HTTP API w1-attendance-api, bj129tp8oc | Route GET /attendance-test không có authorizer | Giữ nguyên; tách khỏi API quản trị chính |
| S3 w1-attendance-test | 1 object theo lần kiểm kê, chặn public access | Giữ nguyên |
| SNS w1-attendance-report | 1 email subscription xác nhận | Giữ nguyên |
| Log group /aws/lambda/w1-attendance-test | Lưu log luồng thử tuần 1 | Giữ nguyên |

Không thấy bucket w1-attendance-reports-1210 trong lần liệt kê hiện tại. Không suy luận ai đã xóa hoặc thời điểm thay đổi từ việc không thấy tên này.

## Chi phí và ngân sách

Cost Explorer API dùng metric UnblendedCost, GroupBy SERVICE, kỳ từ `2026-12-01` đến trước `2026-12-29` theo UTC. Tổng các nhóm là **0.0125872908 USD**, cờ Estimated=True. Số liệu toàn tài khoản, gồm cả thử nghiệm tuần 1 và dịch vụ dùng chung, chưa phân bổ riêng cho dự án. Đây là chi phí đang ghi nhận, không phải dự toán hay hóa đơn cuối kỳ.

| Dịch vụ | UnblendedCost (USD) |
|---|---:|
| AWS CloudFormation | 0 |
| AWS CloudShell | 0.0000001879 |
| AWS IoT | 0.00012293 |
| AWS Key Management Service | 0.000021 |
| AWS Lambda | 0 |
| Amazon API Gateway | 0.000104 |
| Amazon Cognito | 0 |
| Amazon DynamoDB | 0.000001 |
| Amazon Simple Notification Service | 0 |
| Amazon Simple Queue Service | 0 |
| Amazon Simple Storage Service | 0.0004581729 |
| AmazonCloudWatch | 0.01188 |
| **Tổng** | **0.0125872908** |

Cognito có dòng Amount=0 tại thời điểm đọc. Không suy luận dịch vụ sẽ luôn miễn phí từ kết quả này. CloudWatch có mức chi phí ghi nhận cao nhất trong bảng.

| Nguồn giao diện | Giá trị quan sát | Minh chứng |
|---|---|---|
| Cost Explorer, month to date 01/12–28/12/2026 | Total cost $0.01, hiển thị làm tròn | [Ảnh Cost Explorer](evidence/week-4/tv1-w4-03-cost-explorer.jpg) |
| Learner Lab | Used $0 of $50, trạng thái Ready | [Ảnh ngân sách Lab](evidence/week-4/tv1-w4-03-lab-budget.jpg) |
| AWS Budgets API | Không có budget trả về trong Account đã kiểm tra | [JSON kiểm kê](evidence/week-4/tv1-w4-03-inventory.json) |

Giá trị Used $0 là số đang hiển thị trên cổng Lab, không thay cho số chính xác từ Cost Explorer. Thời gian và phạm vi báo cáo của hai nguồn được ghi riêng trong [quan sát Console](evidence/week-4/tv1-w4-03-console-observations.json). Budgets API trả danh sách trống không có nghĩa ngân sách Learner Lab là 0 hoặc bị mất.

Phương án tối ưu để TV1 cân nhắc sau khi hoàn tất demo gồm xem lại rule thử cùng topic, tài nguyên thử tuần 1 và log không còn cần. Trong phiên này không đổi retention, không tắt dịch vụ hoặc dọn dữ liệu để giảm chi phí.

## Bản sao minh chứng và dữ liệu hiện có

[Bản sao dữ liệu](evidence/week-4/tv1-w4-03-data-snapshot.json) được đọc tuần tự từ `2026-12-28T02:38:55.628031+00:00` đến `2026-12-28T02:39:00.237526+00:00`. Có 5 item AttendanceCredentials và 46 item AttendanceRecords, cùng metadata của 6 object S3 thuộc hai bucket và nội dung 4 CSV. Đây không phải bản chụp giao dịch nguyên tử. ItemCount trong describe-table chỉ là số xấp xỉ, vì vậy số scan thực đọc được dùng cho bản sao.

CSV được lưu bằng nội dung, không phụ thuộc presigned URL 5 phút. HTML và mã nguồn triển khai có trong Git. Các log của #22/#73, ảnh Console và email hiện có được giữ trong thư mục minh chứng. [Manifest SHA-256](evidence/week-4/tv1-w4-03-backup-manifest.csv) ghi kích thước và hash các tệp hiện có để đối chiếu sau khi sao lưu sang nơi khác.

Manifest kiểm tra tính toàn vẹn cục bộ, chưa chứng minh đã có bản sao độc lập ngoài máy hoặc repo remote. Không đưa .aws/credentials, private key, token, presigned URL hay mật khẩu vào manifest chia sẻ. Cần lưu lại video hoàn chỉnh và báo cáo cuối sau khi thực hiện xong. Không coi hai hạng mục đó là đã sao lưu chỉ vì khung Word và link video có thể đã tồn tại.

## Kế hoạch để TV1 tự dọn sau video và báo cáo

Phần này chỉ là hướng dẫn, chưa thực hiện. Không tạo script xóa.

1. Hoàn tất video và báo cáo, xác nhận link nộp xem được. Kiểm tra bản sao độc lập của mã nguồn, cấu hình, dữ liệu, CSV, ảnh/log và email trước khi dọn.
2. Đối chiếu lại tài khoản, Region và danh sách resource ID hiện tại. Tách tài nguyên dùng chung của Lab khỏi tài nguyên nhóm tạo. Danh sách trên là ảnh chụp tại thời điểm kiểm tra, cần đọc lại trước thao tác thực tế.
3. Nếu không còn cần chạy demo, TV1 tự xử lý các nguồn kích hoạt như IoT Rule và API theo phạm vi dự án. Kiểm tra quan hệ giữa rule chính, rule thử và Lambda trước mỗi thao tác.
4. Với Cognito, kiểm tra callback, sign-out URL, App Client và JWT authorizer. Xóa domain/App Client/User Pool sẽ làm hỏng đăng nhập. Xóa User Pool làm mất tài khoản quản trị trong pool. TV1 chỉ tự thực hiện sau khi chấp nhận ảnh hưởng này và có đủ minh chứng.
5. Chỉ sau khi đã sao lưu và không cần truy vấn lại, TV1 tự dọn các Lambda, DynamoDB, object/bucket S3, SNS subscription/topic, certificate/policy/Thing và log group của dự án theo phụ thuộc thực tế. Không đụng LabRole, Default VPC hoặc tài nguyên dùng chung.
6. Kiểm kê lại, lưu thời điểm và trạng thái cuối. Không ghi “đã xóa” trong báo cáo khi chưa thực hiện.

## Checklist hồ sơ hiện tại

- [x] Kiểm kê tài nguyên dự án ở us-east-1 và us-west-2, ghi rõ tài nguyên cần giữ để demo.
- [x] Ghi User Pool, App Client, domain, JWT authorizer và các route.
- [x] Ghi số liệu chi phí, kỳ tính, cờ Estimated và ngân sách hiển thị.
- [x] Lập danh sách giữ nguyên và danh sách thử cũ để xem xét sau demo.
- [x] Lưu cấu hình không chứa bí mật, dữ liệu hiện có, CSV và ảnh chi phí/ngân sách.
- [ ] Hoàn thiện và kiểm tra bản sao độc lập của video, báo cáo cuối và bộ minh chứng cuối cùng.
- [ ] TV1 tự quyết định và thực hiện dọn sau video và báo cáo. Không có thao tác xóa trong phiên #24 này.
