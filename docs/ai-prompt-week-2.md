# AI prompt tuần 2

Nhóm sử dụng **Gemini Hydrogen** để hỗ trợ chuẩn bị và rà soát công việc. Ba prompt và phần phản hồi dưới đây được biên soạn lại từ công việc tuần 2. Chúng chưa được đối chiếu với lịch sử trò chuyện gốc, nên cần xác nhận trước khi trình bày như bản ghi nguyên văn.

## Prompt 1

### Công cụ

Gemini Hydrogen

### Prompt đã dùng

> Dựa trên `lambda/attendance.py`, dữ liệu mẫu trong `AttendanceCredentials` và yêu cầu W2-06, hãy lập bảng kiểm thử luồng chấm công RFID/QR. Bao gồm sáu trường hợp RFID đúng giờ, QR đi muộn, quét trùng trong cùng ngày và ca, mã không tồn tại, quét ngoài ca và thẻ đã bị vô hiệu hóa. Với mỗi trường hợp, cho biết các trường cần có trong JSON, trạng thái Lambda mong đợi và điều cần kiểm tra trong bảng `AttendanceRecords`. Hãy chỉ rõ việc Test trực tiếp Lambda và việc gửi bản tin qua MQTT kiểm tra hai đoạn khác nhau của hệ thống.

### Nội dung AI tạo ra

Phần phản hồi được tóm lược thành checklist sau, cần đối chiếu với câu trả lời gốc của Gemini Hydrogen.

| Ca thử | Phản hồi mong đợi | Điểm cần kiểm tra |
| --- | --- | --- |
| RFID đúng giờ | `ON_TIME` | Bản ghi của `emp-001` ở ca sáng có thời gian `07:05` giờ Việt Nam. |
| QR đi muộn | `LATE` | Bản ghi của `emp-002` ở ca chiều có thời gian `13:10` giờ Việt Nam. |
| Quét trùng | `DUPLICATE` | Khóa bản ghi của ca trước vẫn được giữ. |
| Mã không tồn tại | `UNKNOWN_CREDENTIAL` | Lambda từ chối mã RFID không có trong bảng ánh xạ. |
| Quét ngoài ca | `OUTSIDE_SHIFT` | Thời điểm `11:30` giờ Việt Nam không thuộc ca sáng hoặc ca chiều. |
| Thẻ vô hiệu hóa | `INACTIVE_CREDENTIAL` | Lambda từ chối credential có `active=false`. |

Phản hồi cũng đề xuất chụp kết quả Lambda và truy vấn DynamoDB cho hai ca tạo bản ghi. Để kiểm tra cả đường đi của bản tin, cần xem IoT Rule `attendance_scans_to_lambda`, gửi payload tới topic `attendance/scans` rồi tìm bản ghi tương ứng trong DynamoDB.

### Phần nhóm đã sửa / hoàn thiện

Bạn Hoàng Anh chuẩn bị ca thử và kết quả mong đợi. Em đối chiếu credential với dữ liệu mẫu của dự án, chạy các ca trên Learner Lab của mình và ghi kết quả thực tế vào [bảng kiểm thử tuần 2](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md). Nhóm dùng ảnh Lambda, DynamoDB và IoT Core đã chụp để rà lại các kết luận trước khi đưa vào báo cáo.

## Prompt 2

### Công cụ

Gemini Hydrogen

### Prompt đã dùng

> Kiểm tra yêu cầu W2-05 và cách xử lý trong `lambda/monthly_report.py`. Hãy lập checklist để xác minh báo cáo tháng có dữ liệu và tháng không có dữ liệu trên AWS Learner Lab. Checklist cần nêu cách so sánh số bản ghi từ DynamoDB với `recordCount` của Lambda, bảy cột CSV bắt buộc, thời gian theo UTC+7, đường dẫn tệp `reports/YYYY-MM/attendance.csv` và nội dung phải có trong tệp của tháng rỗng. Gợi ý những màn hình cần chụp trong Lambda, DynamoDB và S3.

### Nội dung AI tạo ra

Phần phản hồi được tóm lược thành hai ca kiểm tra, cần đối chiếu với câu trả lời gốc của Gemini Hydrogen.

1. Với tháng có dữ liệu, Query `AttendanceRecords` theo `monthKey`, chạy `rfid-qr-monthly-report` và so sánh số item với `recordCount`. Tải CSV từ S3 để kiểm tra các cột `employee_id`, `date`, `shift`, `check_in_time_vn`, `status`, `credential_type`, `device_id` và đối chiếu từng dòng với dữ liệu nguồn.
2. Với tháng rỗng, xác nhận DynamoDB trả 0 item và Lambda trả `recordCount=0`. Tệp CSV vẫn phải được tạo trên S3 với đúng một hàng tiêu đề gồm bảy cột.

Checklist ảnh gồm kết quả Query trong DynamoDB, Response của Lambda, object trong S3 và nội dung CSV sau khi mở. Tên bucket phải lấy từ cấu hình `REPORT_BUCKET` của phiên Lab đang kiểm thử.

### Phần nhóm đã sửa / hoàn thiện

Bạn Hoàng Anh viết module và unit test. Em triển khai Lambda trên Learner Lab với bucket `rfid-qr-attendance-reports`. Tháng `2026-12` trả `recordCount=11` và CSV có 11 dòng dữ liệu tại thời điểm thử. Tháng `2026-01` trả `recordCount=0` và CSV chỉ có hàng tiêu đề. Em mở hai tệp để kiểm tra nội dung rồi lưu ảnh trong [minh chứng tuần 2](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/tree/main/docs/evidence/week-2).

## Prompt 3

### Công cụ

Gemini Hydrogen

### Prompt đã dùng

> Rà bản thảo báo cáo tuần 2 dựa trên `docs/test-results.md`, worklog tuần 2 và các ảnh trong `docs/evidence/week-2/`. Hãy kiểm tra xem báo cáo đã nêu rõ phần việc của TV1 và TV2, tổng số giờ của mỗi người, công cụ sử dụng, kết quả luồng MQTT → IoT Rule → Lambda → DynamoDB và hai ca xuất CSV trên S3 hay chưa. Chỉ ra các câu dễ khiến người đọc hiểu nhầm kiểm thử trực tiếp Lambda là kiểm thử toàn bộ luồng MQTT, cùng những liên kết minh chứng cần kiểm tra.

### Nội dung AI tạo ra

Phần phản hồi được tóm lược thành các mục cần rà, cần đối chiếu với câu trả lời gốc của Gemini Hydrogen.

- Tách kết quả gọi trực tiếp Lambda khỏi kết quả gửi bản tin bằng MQTT test client.
- Gắn liên kết ảnh vào từng kết quả quan trọng để người đọc mở được minh chứng từ GitHub.
- Ghi rõ báo cáo tháng có dữ liệu và tháng rỗng sử dụng `monthKey` nào, `recordCount` là bao nhiêu và CSV được lưu ở đâu.
- Nêu phần việc cùng tổng giờ của TV1, TV2 trong thân báo cáo. Ghi tên công cụ AI đã dùng và phần nhóm tự xác minh.
- Giữ API quản trị, giao diện web và thông báo SNS ở phần công việc tiếp theo khi mã nguồn chưa triển khai.

### Phần nhóm đã sửa / hoàn thiện

Em rà lại liên kết ảnh trong [bảng kiểm thử](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/test-results.md), ghi 8 giờ cho mỗi thành viên trong file `report-week-2.md` nộp riêng và nêu rõ công cụ Gemini Hydrogen. Nhóm đối chiếu phần mô tả với kết quả trên Learner Lab và giữ những chức năng chưa có mã ở mục kế hoạch tiếp theo.
