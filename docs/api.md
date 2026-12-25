# API quản trị điểm danh (W3-02, W3-04)

API Gateway HTTP API dùng stage `$default`. Lấy `Invoke URL` từ đầu ra của `lambda/setup_admin_api_monthly_report.py` và gọi các route theo dạng `<Invoke URL>/<route>`. Phản hồi JSON dùng mã hóa UTF-8; trang quản trị trả HTML. API Gateway và Lambda bật CORS cho `GET`, `POST`, `OPTIONS` với các header `Content-Type`, `Authorization`.

## Xác thực API (Amazon Cognito JWT Authorizer)

- Trang quản trị `GET /admin` được mở **công khai** (`AuthorizationType: NONE`) để người dùng tải giao diện và thực hiện đăng nhập OIDC (**Authorization Code flow + PKCE**) với Amazon Cognito.
- Hai route dữ liệu **`GET /attendance`** và **`POST /reports/monthly`** được bảo vệ bởi **JWT Authorizer** trên API Gateway:
  - **Issuer:** `https://cognito-idp.<region>.amazonaws.com/<User-Pool-ID>`
  - **Audience:** `<App-Client-ID>` (Public SPA Client)
  - **Header bắt buộc:** `Authorization: Bearer <ACCESS_TOKEN>` do Cognito cấp qua Authorization Code + PKCE. Không dùng ID token cho API.
  - **Scope của `GET /attendance`:** `attendance-api/attendance.read`.
  - **Scope của `POST /reports/monthly`:** `attendance-api/reports.write`.
- Nếu thiếu header `Authorization`, token hết hạn, sai `Issuer` hoặc sai `Audience`, API Gateway sẽ từ chối ngay ở tầng gateway với mã **`401 Unauthorized`** trước khi gọi Lambda.
- Token hợp lệ nhưng thiếu scope của route bị từ chối với **`403 Forbidden`**. Script triển khai tự gắn lại đúng một scope cho từng route, sửa scope thiếu/sai/thừa khi chạy lại, kể cả khi không truyền lại hai tham số Cognito. Nếu không có JWT authorizer và không cung cấp issuer/audience, script dừng thay vì tạo route dữ liệu công khai.
- Hướng dẫn cấu hình và ma trận nghiệm thu: [Cognito TV1 — issue #19](cognito-tv1-setup.md).
- Không lưu mật khẩu, `client_secret` hoặc token thật trong mã nguồn hay tài liệu của repository.

## GET /admin

Trả trang quản trị tại `admin/index.html` đã được script upload vào S3. Không có tham số.

| Mã HTTP | Nội dung |
| --- | --- |
| 200 | HTML, `Content-Type: text/html; charset=utf-8` |

```powershell
Invoke-WebRequest "<Invoke URL>/admin"
```

## GET /attendance

> **Yêu cầu xác thực:** Cần header `Authorization: Bearer <ACCESS_TOKEN>`.

Đọc mọi bản ghi trong bảng DynamoDB `AttendanceRecords` có `monthKey` bằng tháng yêu cầu. Tham số query `month` bắt buộc, dạng `YYYY-MM`.

```http
GET /attendance?month=2026-12
Authorization: Bearer <ACCESS_TOKEN>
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
| 401 | Thiếu token, token sai hoặc hết hạn (API Gateway từ chối) |
| 403 | Token hợp lệ nhưng thiếu scope của route |

Lỗi 400 có dạng `{"ok":false,"error":"..."}`.

## POST /reports/monthly

> **Yêu cầu xác thực:** Cần header `Authorization: Bearer <ACCESS_TOKEN>`.

Nhận JSON với `month` hoặc `monthKey` dạng `YYYY-MM`. Lambda quản trị gọi Lambda `rfid-qr-monthly-report`, tạo CSV từ DynamoDB, ghi vào `reports/YYYY-MM/attendance.csv` trên S3 và trả URL tải có chữ ký. Xuất lại cùng tháng sẽ ghi đè đối tượng S3 cũ.

```http
POST /reports/monthly
Authorization: Bearer <ACCESS_TOKEN>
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
| 401 | Thiếu token, token sai hoặc hết hạn (API Gateway từ chối) |
| 403 | Token hợp lệ nhưng thiếu scope của route |
| 502 | Không gọi được Lambda báo cáo, Lambda báo lỗi hoặc phản hồi thiếu bucket/key |
| 500 | Không tạo được URL tải có chữ ký |

Lỗi JSON có `ok: false` và `error`; lỗi từ Lambda báo cáo có thể có thêm `report`. Sau 300 giây, truy cập URL S3 cũ sẽ thất bại. Đây là phản hồi từ S3, không phải mã lỗi của route `POST /reports/monthly`.

## Route khác

Đường dẫn hoặc phương thức không khớp các route trên trả 404 nếu yêu cầu được chuyển đến Lambda quản trị. API Gateway cũng có thể tự trả lỗi trước khi gọi Lambda đối với route không được cấu hình.
