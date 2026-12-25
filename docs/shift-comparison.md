# Bảng đối chiếu quy tắc ca làm việc, đi muộn, quét trùng và ngày lễ

Tài liệu này tổng hợp các quy tắc xử lý chấm công của Lambda `rfid-qr-attendance-processor` (`lambda/attendance.py`) và bảng dữ liệu mẫu tại các mốc biên để kiểm thử, đối chiếu kết quả thực tế trên AWS Learner Lab.

---

## 1. Quy tắc xử lý chấm công

1. **Quy đổi múi giờ (`UTC` -> `UTC+7`):**
   - `scannedAt` bắt buộc ở định dạng ISO 8601 UTC (ví dụ `2026-12-14T23:00:00Z`).
   - Lambda chuyển đổi `scannedAt` sang giờ Việt Nam (`UTC+7`) trước khi xác định ngày (`YYYY-MM-DD`), tháng (`monthKey = YYYY-MM`), ca làm và trạng thái.

2. **Ca sáng (`MORNING`):**
   - Khung giờ nhận check-in: **`06:00:00` đến trước `11:00:00`** (`[06:00, 11:00)` giờ Việt Nam).
   - **Đúng giờ (`ON_TIME`):** Từ `06:00:00` đến hết `07:05:00` (đúng `07:05:00` vẫn tính `ON_TIME`).
   - **Đi muộn (`LATE`):** Sau `07:05:00` đến trước `11:00:00` (ví dụ `07:05:01`, `07:06:00`). Khi ghi mới bản ghi `LATE` thành công, Lambda gửi thông báo qua SNS topic `LATE_ALERT_TOPIC_ARN`.

3. **Ca chiều (`AFTERNOON`):**
   - Khung giờ nhận check-in: **`12:00:00` đến trước `17:00:00`** (`[12:00, 17:00)` giờ Việt Nam).
   - **Đúng giờ (`ON_TIME`):** Từ `12:00:00` đến hết `13:05:00` (đúng `13:05:00` vẫn tính `ON_TIME`).
   - **Đi muộn (`LATE`):** Sau `13:05:00` đến trước `17:00:00` (ví dụ `13:05:01`, `13:06:00`). Khi ghi mới bản ghi `LATE` thành công, Lambda gửi thông báo qua SNS topic `LATE_ALERT_TOPIC_ARN`.

4. **Ngoài ca (`OUTSIDE_SHIFT`):**
   - Trước `06:00:00`, giờ nghỉ trưa (`[11:00:00, 12:00:00)`), và từ `17:00:00` trở đi (`[17:00:00, 24:00:00)`).
   - Trả về `OUTSIDE_SHIFT`, **không ghi** vào `AttendanceRecords` và **không gửi** SNS.

5. **Quét trùng (`DUPLICATE`):**
   - Mỗi nhân viên chỉ có một bản ghi cho mỗi ngày và ca với khóa `recordKey = {credentialKey}#{YYYY-MM-DD}#{shift}`.
   - Nếu `monthKey` + `recordKey` đã tồn tại, `PutItem` với điều kiện `attribute_not_exists(monthKey)` bị từ chối; Lambda trả về `DUPLICATE`, **không ghi đè** bản ghi cũ và **không gửi** SNS lại (kể cả khi quét lại chỉ sau 5 giây).

6. **Ngày lễ (`HOLIDAY`):**
   - Cấu hình qua biến môi trường `HOLIDAY_DATES` dạng `YYYY-MM-DD`, phân cách bằng dấu phẩy (ví dụ `2026-12-25,2027-01-01`).
   - Lượt quét hợp lệ trong ca (payload hợp lệ, trong khung giờ ca, credential `active = true`) vào ngày thuộc `HOLIDAY_DATES` trả về `HOLIDAY`, **không ghi công** vào `AttendanceRecords` và **không gửi SNS đi muộn** (kể cả khi quét ở khung giờ sau `07:05` hoặc `13:05`).
   - Lượt quét ngoài ca vào ngày lễ vẫn trả về `OUTSIDE_SHIFT`.

---

## 2. Bảng dữ liệu mẫu đối chiếu các mốc thời gian

*(Ngày mẫu chuẩn: `2026-12-14` theo giờ Việt Nam; ngày lễ cấu hình `HOLIDAY_DATES=2026-12-25,2027-01-01`)*

| STT | Kịch bản kiểm thử | Giờ UTC (`scannedAt`) | Giờ Việt Nam (`UTC+7`) | Ca làm | Kết quả mong đợi | Kết quả thực tế | Minh chứng |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Bắt đầu ca sáng (`06:00`) | `2026-12-13T23:00:00Z` | `2026-12-14T06:00:00+07:00` | `MORNING` | `ON_TIME` — Ghi `AttendanceRecords`, không gửi SNS | PASS | [w3-09-tv2-01.png](evidence/week-3/w3-09-tv2-01.png) |
| 2 | Mốc cuối đúng giờ sáng (`07:05`) | `2026-12-14T00:05:00Z` | `2026-12-14T07:05:00+07:00` | `MORNING` | `ON_TIME` — Ghi `AttendanceRecords`, không gửi SNS | PASS | [w3-09-tv2-02.png](evidence/week-3/w3-09-tv2-02.png) |
| 3 | Bắt đầu đi muộn sáng (`07:06`) | `2026-12-14T00:06:00Z` | `2026-12-14T07:06:00+07:00` | `MORNING` | `LATE` — Ghi `AttendanceRecords`, gửi SNS đi muộn | PASS | [w3-09-tv2-03.png](evidence/week-3/w3-09-tv2-03.png) |
| 4 | Kết thúc ca sáng / ngoài ca (`11:00`) | `2026-12-14T04:00:00Z` | `2026-12-14T11:00:00+07:00` | Ngoài ca | `OUTSIDE_SHIFT` — Không ghi DB, không gửi SNS | PASS | [w3-09-tv2-04.png](evidence/week-3/w3-09-tv2-04.png) |
| 5 | Bắt đầu ca chiều (`12:00`) | `2026-12-14T05:00:00Z` | `2026-12-14T12:00:00+07:00` | `AFTERNOON` | `ON_TIME` — Ghi `AttendanceRecords`, không gửi SNS | PASS | [w3-09-tv2-05.png](evidence/week-3/w3-09-tv2-05.png) |
| 6 | Mốc cuối đúng giờ chiều (`13:05`) | `2026-12-14T06:05:00Z` | `2026-12-14T13:05:00+07:00` | `AFTERNOON` | `ON_TIME` — Ghi `AttendanceRecords`, không gửi SNS | PASS | [w3-09-tv2-06.png](evidence/week-3/w3-09-tv2-06.png) |
| 7 | Bắt đầu đi muộn chiều (`13:06`) | `2026-12-14T06:06:00Z` | `2026-12-14T13:06:00+07:00` | `AFTERNOON` | `LATE` — Ghi `AttendanceRecords`, gửi SNS đi muộn | PASS | [w3-09-tv2-07.png](evidence/week-3/w3-09-tv2-07.png) |
| 8 | Kết thúc ca chiều / ngoài ca (`17:00`) | `2026-12-14T10:00:00Z` | `2026-12-14T17:00:00+07:00` | Ngoài ca | `OUTSIDE_SHIFT` — Không ghi DB, không gửi SNS | PASS | [w3-09-tv2-08.png](evidence/week-3/w3-09-tv2-08.png) |
| 9 | Quét trùng sau 5 giây (cùng nhân viên/ca) | `2026-12-14T00:05:05Z` | `2026-12-14T07:05:05+07:00` | `MORNING` | `DUPLICATE` — Không ghi đè DB, không gửi SNS | PASS | [w3-09-tv2-09.png](evidence/week-3/w3-09-tv2-09.png) |
| 10 | Ngày lễ trong ca (khung giờ muộn) | `2026-12-25T06:10:00Z` | `2026-12-25T13:10:00+07:00` | `AFTERNOON` | `HOLIDAY` — Không ghi DB, không gửi SNS | PASS | [w3-09-tv2-10.png](evidence/week-3/w3-09-tv2-10.png) |

> **Ghi chú dữ liệu seed:** Script `infra/seed_dynamodb.py` chuẩn bị sẵn các bản ghi trong ca (`06:00`, `07:05`, `07:06`, `12:00`, `13:05`, `13:06`) trong bảng `AttendanceRecords` (ngày `2026-12-14`) và hỗ trợ in toàn bộ 8 payload test biên (bao gồm cả `11:00` và `17:00` ngoài ca) qua tùy chọn `--print-boundary-events`.
