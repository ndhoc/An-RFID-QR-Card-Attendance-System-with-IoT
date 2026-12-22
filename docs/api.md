# API quản trị điểm danh (W3-02, Issue #17)

API Gateway HTTP API dùng stage `$default`. Lấy `Invoke URL` từ đầu ra của `lambda/setup_admin_api_monthly_report.py` và gọi các route theo dạng `<Invoke URL>/<route>`. Các route hiện không yêu cầu xác thực người dùng. Phản hồi JSON dùng mã hóa UTF-8; trang quản trị trả HTML. API Gateway bật CORS cho `GET`, `POST`, `OPTIONS` với header `Content-Type`.

## GET /admin

Trả trang quản trị tại `admin/index.html` đã được script upload vào S3. Không có tham số.

| Mã HTTP | Nội dung |
| --- | --- |
| 200 | HTML, `Content-Type: text/html; charset=utf-8` |

```powershell
Invoke-WebRequest "<Invoke URL>/admin"
```

## GET /attendance

Đọc mọi bản ghi trong bảng DynamoDB `AttendanceRecords` có `monthKey` bằng tháng yêu cầu. Tham số query `month` bắt buộc, dạng `YYYY-MM`.

```http
GET /attendance?month=2026-12
```

Phản hồi thành công có cấu trúc sau. Mảng `items` chứa các thuộc tính của bản ghi DynamoDB, có thể rỗng.

```json
{
  "ok": true,
  "month": "2026-12",
  "count": 0,
  "items": []
}
```

Ví dụ trên là tháng chưa có bản ghi. Khi có dữ liệu, `count` bằng số phần tử trong `items`.

| Mã HTTP | Trường hợp |
| --- | --- |
| 200 | Trả `month`, `count` và `items` |
| 400 | Thiếu `month` hoặc tháng không đúng định dạng |

Lỗi 400 có dạng `{"ok":false,"error":"..."}`.

## POST /reports/monthly

Nhận JSON với `month` hoặc `monthKey` dạng `YYYY-MM`. Lambda quản trị gọi Lambda `rfid-qr-monthly-report`, tạo CSV từ DynamoDB, ghi vào `reports/YYYY-MM/attendance.csv` trên S3 và trả URL tải có chữ ký. Xuất lại cùng tháng sẽ ghi đè đối tượng S3 cũ.

```http
POST /reports/monthly
Content-Type: application/json

{"month":"2026-12"}
```

Phản hồi thành công:

```json
{
  "ok": true,
  "month": "2026-12",
  "bucket": "rfid-qr-attendance-reports",
  "s3Key": "reports/2026-12/attendance.csv",
  "url": "<S3 presigned URL>",
  "expiresIn": 300,
  "recordCount": 13
}
```

`recordCount` là số dòng dữ liệu trong CSV, không tính dòng tiêu đề. `url` cho phép tải đối tượng S3 bằng `GET` trong 300 giây kể từ khi URL được tạo.

| Mã HTTP | Trường hợp |
| --- | --- |
| 200 | Tạo CSV và URL tải thành công |
| 400 | Thiếu hoặc sai `month` / `monthKey`, hoặc Lambda báo cáo trả `INVALID_PAYLOAD` |
| 502 | Không gọi được Lambda báo cáo, Lambda báo lỗi hoặc phản hồi thiếu bucket/key |
| 500 | Không tạo được URL tải có chữ ký |

Lỗi JSON có `ok: false` và `error`; lỗi từ Lambda báo cáo có thể có thêm `report`. Sau 300 giây, truy cập URL S3 cũ sẽ thất bại. Đây là phản hồi từ S3, không phải mã lỗi của route `POST /reports/monthly`.

## Route khác

Đường dẫn hoặc phương thức không khớp các route trên trả 404 nếu yêu cầu được chuyển đến Lambda quản trị. API Gateway cũng có thể tự trả lỗi trước khi gọi Lambda đối với route không được cấu hình.
