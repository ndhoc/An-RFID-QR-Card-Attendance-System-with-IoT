# Worklog tuần 2 — TV1

> Ngày 15–17/12 và phân bổ giờ dưới đây là bản dự thảo. Cần đối chiếu với thời gian làm việc thực tế của từng thành viên trước khi nộp.

| Ngày | Công việc | Kết quả hoặc bằng chứng | Giờ thực tế |
| --- | --- | --- | ---: |
| 15/12/2026 | Rà soát yêu cầu W2-05, W2-06 và các ca thử báo cáo tháng có dữ liệu, tháng rỗng. | Kịch bản và kết quả mong đợi trong `lambda/README.md` và `docs/test-results.md`. | 2 |
| 16/12/2026 | Chuẩn bị dữ liệu thử và đối chiếu cấu hình Lambda, DynamoDB, S3 trên Learner Lab. | Danh sách tài nguyên, dữ liệu mẫu và test event dùng cho TC-01 đến TC-08. | 3 |
| 17/12/2026 | Chuẩn bị payload MQTT và danh sách ảnh cần lưu cho các ca kiểm thử tuần 2. | Payload cho topic `attendance/scans` và kế hoạch minh chứng trong `docs/evidence/week-2/`. | 1.5 |
| 18/12/2026 | Chạy TC-01 đến TC-08, xác minh luồng MQTT → IoT Rule → Lambda → DynamoDB và đối chiếu CSV trên S3. | Ảnh `tv1-tc*`, `tv1-mqtt-*` và minh chứng tháng rỗng trong `docs/evidence/week-2/`. | 1.5 |
| | **Tổng giờ tuần 2 cho TV1** | | **8** |

# Worklog tuần 2 — TV2

| Ngày | Công việc | Kết quả hoặc bằng chứng | Giờ thực tế |
| --- | --- | --- | ---: |
| 15/12/2026 | Viết `lambda/monthly_report.py` và unit test `pytest` (W2-05). | Tạo CSV 7 cột lưu S3 `reports/YYYY-MM/attendance.csv`, hỗ trợ tháng rỗng và có unit test trong `tests/`. | 2.5 |
| 16/12/2026 | Chuẩn bị dữ liệu, kết quả mong đợi và bảng đối chiếu cho TC-01 đến TC-08 (W2-06). | [Kết quả kiểm thử](../test-results.md). | 2.5 |
| 18/12/2026 | Kiểm thử và đối chiếu kết quả trên Learner Lab (W2-06). | [Kết quả kiểm thử](../test-results.md) và ảnh `tc1.png` đến `tc8.png` trong `docs/evidence/week-2/`. | 3 |
| | **Tổng giờ tuần 2 cho TV2** | | **8** |
