# Worklog tuần 4 — Hoàn thiện, kiểm thử và bàn giao

**Giai đoạn tổng kết:** 27/12/2026–01/01/2027.

## Worklog tuần 4 — TV1

**Thành viên:** Nguyễn Đức Học — MSSV 24162039.

| Ngày | Bắt đầu | Kết thúc | Công việc | Kết quả hoặc bằng chứng | Tổng giờ |
| --- | --- | --- | --- | --- | ---: |
| 27/12/2026 | 19:00 | 21:00 | W4-07 — Xây dựng giao diện mô phỏng đầu đọc RFID/QR trên localhost, kết nối lại chương trình reader và tải danh sách thẻ từ DynamoDB. | Có giao diện chọn nhân viên, RFID/QR hoặc nhập mã thủ công; Python gửi MQTT bằng chứng chỉ thiết bị. [Mã giao diện](../../reader/index.html), [server local](../../reader/local_server.py), commit `58a9b61`, [PR #75](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/75). | 2 |
| 28/12/2026 | 07:30 | 09:00 | W4-07 — Kiểm thử đầu đọc theo giờ thực; kiểm tra quét trùng, thẻ bị khóa, mã không tồn tại và đối chiếu dữ liệu quản trị. | Sáu lượt qua giao diện/CLI có eventId đối chiếu CloudWatch và DynamoDB; lưu ảnh dashboard và hai email thực nhận cho đi muộn, thẻ bị khóa. [Kết quả và giới hạn minh chứng](../evidence/week-4/tv1-w4-07-test-results.md). | 1,5 |
| 28/12/2026 | 09:00 | 10:30 | W4-01 — Chuẩn bị và chạy hồi quy luồng MQTT → IoT Rule → Lambda → DynamoDB/SNS; rà soát ca biên và ngày lễ. | 18/18 ca MQTT mới đạt với thời gian nghiệp vụ mô phỏng; bộ kiểm thử offline tại commit `45d4623` đạt 51 test và 19 subtest. Sáu lượt giờ thực được dẫn lại từ W4-07, không tính là ca chạy mới. [Báo cáo hồi quy](../evidence/week-4/tv1-w4-01-test-results.md), [PR #76](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/76). | 1,5 |
| 28/12/2026 | 10:30 | 11:30 | W4-03 — Kiểm kê tài nguyên, kiểm tra tag, chi phí và lưu bản sao dữ liệu phục vụ báo cáo. | Lưu inventory, dữ liệu DynamoDB/CSV, manifest và ảnh Cost Explorer, ngân sách Lab. Trong lần kiểm tra này giữ nguyên tài nguyên để tiếp tục demo. [Hồ sơ kiểm kê](../cost-cleanup.md), [PR #77](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/77). | 1 |
| 28/12/2026 | 14:00 | 15:30 | W4-04 — Biên soạn và cập nhật báo cáo cuối kỳ, tổng hợp kiến trúc, triển khai và minh chứng AWS. | Cập nhật báo cáo Word trong commit `40ab55b`; bản báo cáo tiếp tục được hoàn thiện cùng TV2. [Báo cáo](../../report/Hệ%20thống%20chấm%20công%20bằng%20thẻ%20RFIDQR%20và%20IoT.docx), [PR #78](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/78). | 1,5 |
| Tuần 4 — ngày quay cần xác nhận | 19:00 | 20:30 | W4-06 — Chuẩn bị và hoàn thiện video demo hệ thống, lưu liên kết bàn giao. | [Issue #27](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/27) ghi nhận các nội dung demo; liên kết video do TV1 cung cấp được lưu tại [report/demo-video-link.md](../../report/demo-video-link.md). Ngày thêm link 01/01/2027 không được dùng làm ngày quay. | 1,5 |
| 31/12/2026 | 20:45 | 21:45 | W4-03 — Hoàn tất sao lưu và dọn tài nguyên dự án bằng Boto3 có AI hỗ trợ theo yêu cầu của TV1; lưu ảnh sau dọn. | Kiểm tra lại 23 tài nguyên trong danh sách đều không còn; giữ LabRole, Default VPC và tài nguyên dùng chung. Lưu nhật ký thao tác, kết quả xác minh và ảnh Console. [Bộ minh chứng dọn tài nguyên](../evidence/week-4/cleanup-20261231/README.md). | 1 |
| 01/01/2027 | 08:00 | 09:00 | W4-05/W4-06 — Cập nhật README tổng kết, liên kết video và tổng hợp worklog hai thành viên. | README trình bày chức năng, kiến trúc, kiểm thử, báo cáo, video, trạng thái dọn và hướng dẫn triển khai lại. Worklog được tổng hợp từ hồ sơ; giờ làm cần từng thành viên xác nhận. [README](../../README.md), [video](../../report/demo-video-link.md), tệp worklog này. | 1 |
|  |  |  | **Tổng giờ** |  | **11** |

## Worklog tuần 4 — TV2

**Thành viên:** Lê Đặng Hoàng Anh — MSSV 24162006.

| Ngày | Bắt đầu | Kết thúc | Công việc | Kết quả hoặc bằng chứng | Tổng giờ |
| --- | --- | --- | --- | --- | ---: |
| 29/12/2026 | 08:00 | 09:30 | W4-02 — Kiểm thử giao diện khi chưa đăng nhập, đăng nhập đúng/sai và sau đăng xuất. | Lưu ảnh các trạng thái giao diện trên môi trường triển khai của TV2. [Chưa đăng nhập](../evidence/week-4/tv2-w4-02-not-logged-in.png), [mật khẩu sai](../evidence/week-4/tv2-w4-02-wrong-password.png), [đăng nhập](../evidence/week-4/tv2-w4-02-logged-in.png), [đăng xuất](../evidence/week-4/tv2-w4-02-after-log-out.png). | 1,5 |
| 29/12/2026 | 09:30 | 10:30 | W4-02 — Kiểm thử tra cứu chấm công và hiển thị tháng không có dữ liệu. | Bổ sung ảnh tra cứu có dữ liệu và kết quả tháng rỗng; lưu cùng bộ minh chứng API/giao diện. [Tra cứu](../evidence/week-4/tv2-w4-02-get-attendance.png), [tháng rỗng](../evidence/week-4/tv2-w4-02-get-empty-attendance.png). | 1 |
| 29/12/2026 | 10:30 | 12:00 | W4-02 — Kiểm thử tạo, tải, mở báo cáo CSV và truy cập liên kết tải hết hạn. | Lưu ảnh tạo báo cáo, tải CSV, mở tệp và kết quả truy cập URL hết hạn. [Xuất CSV](../evidence/week-4/tv2-w4-02-export-csv.png), [tải CSV](../evidence/week-4/tv2-w4-02-download-csv.png), [mở tệp](../evidence/week-4/tv2-w4-02-open-downloaded-csv.png), [URL hết hạn](../evidence/week-4/tv2-w4-02-download-csv-out-of-time.png). | 1,5 |
| 29/12/2026 | 13:30 | 14:30 | W4-02 — Kiểm tra thông tin phiên/token phía trình duyệt và thao tác thu hồi phiên; tổng hợp ảnh kiểm thử. | Lưu minh chứng kiểm tra token và thu hồi phiên. Không suy diễn thao tác thu hồi làm mọi JWT mất hiệu lực ngay tại API Gateway. Tổng cộng 12 ảnh được đưa vào commit `0d5eecf`, [PR #79](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/79). [Ảnh token](../evidence/week-4/tv2-w4-02-the-stateless-token.png), [thu hồi phiên](../evidence/week-4/tv2-w4-02-revoke-session-tokens.png). | 1 |
| 01/01/2027 | 09:00 | 12:00 | W4-05 — Hoàn thiện nội dung và trình bày báo cáo cuối kỳ theo issue #26. | Cập nhật báo cáo Word trong commit `6366293`; thay đổi được tích hợp qua [PR #80](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/pull/80). [Bản báo cáo](../../report/Hệ%20thống%20chấm%20công%20bằng%20thẻ%20RFIDQR%20và%20IoT.docx). | 3 |
|  |  |  | **Tổng giờ** |  | **8** |
