# Cấu hình Cognito trên Learner Lab TV1 — Issue #19

Mục tiêu: dùng managed login với Authorization Code + PKCE, gửi access token tới HTTP API, kiểm thử 401/403 và xác nhận triển khai lại vẫn giữ bảo vệ. Không cần CloudFront cho cách phục vụ `/admin` qua API Gateway hiện tại.

Đây là phần Cognito của [hướng dẫn triển khai toàn hệ thống](../infra/README.md). Với Lab mới, chuẩn bị S3, DynamoDB, SNS và Lambda theo hướng dẫn đó trước khi triển khai API quản trị.

## 1. Chuẩn bị Lab và địa chỉ callback

1. Start Lab, chờ trạng thái sẵn sàng, mở AWS Console. Chọn **N. Virginia (`us-east-1`)**.
2. Vào **API Gateway → APIs**, chọn HTTP API `rfid-qr-attendance-admin-api` của TV1. Sao chép **Invoke URL** tại API/Stages (`$default`). Không dùng URL của TV2 trong HTML.
3. Nếu Lab mới chưa có API: tạo **HTTP API** tên trên, stage `$default`, auto-deploy, chưa thêm integration hoặc route; lấy Invoke URL. Script sẽ dùng lại API theo tên và thêm integration/route sau khi có Cognito. Không tạo REST API.
4. Ghi riêng các giá trị sau; không cần ghi mật khẩu/token:

| Giá trị | Cách lấy |
| --- | --- |
| `API_BASE` | `https://<api-id>.execute-api.us-east-1.amazonaws.com`, không thêm tên stage |
| `ADMIN_URL` | `API_BASE` + `/admin`, không thêm dấu `/` cuối |
| `REPORT_BUCKET` | Bucket báo cáo riêng tư của TV1 trong Lab hiện tại |
| `USER_POOL_ID` | Lấy ở bước 2 |
| `CLIENT_ID` | Lấy ở bước 4 |
| `COGNITO_DOMAIN` | Lấy ở bước 3, có `https://` |

## 2. Tạo User Pool và tắt tự đăng ký

Tên nhóm menu có thể thay đổi theo phiên bản Console; tìm đúng trường cấu hình bên dưới.

1. Tìm **Amazon Cognito → User pools → Create user pool/Create application**.
2. Chọn application type **Single-page application (SPA)**; tên `rfid-qr-admin`.
3. Chọn đăng nhập bằng **Email**, dùng mật khẩu; required attribute chỉ cần email.
4. Tắt **Self-registration / Self-service sign-up**. Nếu wizard chưa hiển thị, tắt ngay sau khi tạo tại mục Sign-up. Chỉ quản trị viên tạo tài khoản.
5. Với Lab này, không yêu cầu MFA; chưa cần cấu hình SMS.
6. Nếu được hỏi Return URL, nhập `ADMIN_URL` của bước 1.
7. Tạo pool; có thể giữ tên AWS tự tạo hoặc đặt tên dễ nhận biết như `rfid-qr-admin-pool`. Ghi lại **User pool ID**, dạng `us-east-1_XXXXXXXXX`.

Nếu Lab trả AccessDenied khi tạo Cognito, lưu nguyên tên action và thông báo lỗi để xác định giới hạn quyền Lab; chưa thể nghiệm thu luồng Cognito chỉ bằng kiểm thử offline.

## 3. Cấu hình domain và resource server

1. Trong pool, vào **Branding → Domain** hoặc **Domain**.
2. Tạo **Cognito domain** với prefix riêng, ví dụ `rfid-qr-admin-<chuoi-rieng>`. Nếu wizard đã tạo domain mặc định thì dùng lại.
3. Sao chép domain thực tế Console hiển thị, dạng `https://<domain>.auth.us-east-1.amazoncognito.com`.
4. Chọn managed login; nếu Console yêu cầu branding cho App Client, tạo/gắn bộ branding mặc định.
5. Tìm **Resource servers** trong Applications/App integration, chọn Create resource server:
   - Name: `Attendance API`.
   - Identifier: **`attendance-api`**.
   - Scope name: **`attendance.read`**, mô tả `Tra cứu chấm công`.
   - Scope name: **`reports.write`**, mô tả `Tạo báo cáo tháng`.
6. Lưu. Hai tên đầy đủ phải là `attendance-api/attendance.read` và `attendance-api/reports.write`.

## 4. Cấu hình App Client và user quản trị

1. Vào **Applications → App clients**, chọn client SPA đã tạo; nếu chưa có, tạo **public client không có client secret**.
2. Ghi lại **Client ID**; không nhầm với User Pool ID.
3. Tại **Login pages → Edit**:

| Trường | Giá trị |
| --- | --- |
| Identity providers | Cognito user pool |
| Allowed callback URLs | `ADMIN_URL` |
| Allowed sign-out URLs | `ADMIN_URL` |
| OAuth grant | Authorization code grant; không cần Implicit hoặc Client credentials |
| OpenID Connect scopes | `openid`, `email` |
| Custom scopes | `attendance-api/attendance.read`, `attendance-api/reports.write` |

4. Để dùng Postman, thêm callback khớp chính xác URL trong hộp OAuth của Postman. Bản desktop TV1 đang dùng tự điền `https://oauth.pstmn.io/v1/callback` khi bật Authorize using browser; một số giao diện dùng `https://oauth.pstmn.io/v1/browser-callback`. Đăng ký đúng URL helper hiển thị; có thể giữ cả hai trong Lab kiểm thử. Không thay callback dashboard bằng callback Postman.
5. Lưu cấu hình. Không bật tự đăng ký trở lại. Custom scope không tự phân quyền theo Cognito group; Lab này chỉ tạo tài khoản quản trị được phép dùng ứng dụng.
6. Vào **Users → Create user**, nhập email bạn kiểm soát, đặt mật khẩu tạm theo chính sách pool. Xác minh email phù hợp với tùy chọn Console.
7. Lần đăng nhập đầu sẽ có thể yêu cầu đổi mật khẩu tạm. Không chụp hoặc commit mật khẩu.

## 5. Cập nhật frontend và triển khai

Trong `admin/index.html`, thay cấu hình có sẵn bằng thông tin của Lab đang triển khai:

```javascript
const COGNITO_DOMAIN = "https://<domain-Cognito-TV1>";
const USER_POOL_ID = "<User-Pool-ID-TV1>";
const LOGOUT_URI = "https://<api-id-TV1>.execute-api.us-east-1.amazonaws.com/admin";
```

Trong `cognitoAuthConfig`, cập nhật `client_id` và `redirect_uri` về TV1. Giữ:

```javascript
response_type: "code",
scope: "openid email attendance-api/attendance.read attendance-api/reports.write",
```

Frontend đã được sửa để chỉ dùng `access_token` trong header API. Không đổi lại thành ID token. Callback và sign-out URL phải khớp chính xác với App Client.

Cập nhật AWS credentials của phiên Lab trên máy. Nếu lưu trong `.aws/credentials` của project, kiểm tra đúng tài khoản mà không cần AWS CLI:

```powershell
$env:AWS_SHARED_CREDENTIALS_FILE = Join-Path $PWD '.aws\credentials'
python -c "import boto3; print(boto3.client('sts',region_name='us-east-1').get_caller_identity()['Account'])"
```

Sau đó chạy từ thư mục gốc repo:

```powershell
.\.venv\Scripts\python.exe lambda/setup_admin_api_monthly_report.py `
  --bucket '<bucket-TV1>' `
  --region us-east-1 `
  --cognito-issuer "https://cognito-idp.us-east-1.amazonaws.com/<User-Pool-ID-TV1>" `
  --cognito-audience "<App-Client-ID-TV1>"
```

Script không tạo Cognito; pool, resource server và App Client phải có trước. Issuer dùng hostname `cognito-idp`, không dùng domain managed login. Cần có `LabRole`, hai bảng DynamoDB và bucket báo cáo theo hướng dẫn triển khai hiện có.

Sau `PASS`, kiểm tra API Gateway:

| Route | Authorization | AuthorizationScopes |
| --- | --- | --- |
| `GET /admin` | NONE | Rỗng |
| `GET /attendance` | JWT | Chỉ `attendance-api/attendance.read` |
| `POST /reports/monthly` | JWT | Chỉ `attendance-api/reports.write` |

JWT authorizer phải có issuer của pool TV1, audience bằng Client ID TV1 và identity source `$request.header.Authorization`. Script bật CORS header `Authorization`, giữ `/admin` công khai và dùng CORS tự động của HTTP API cho preflight. Script khôi phục CORS S3 phục vụ xem trước CSV qua presigned URL.

## 6. Kiểm thử giao diện

Mở `ADMIN_URL` trong cửa sổ riêng tư. Lưu minh chứng mỗi ca sau:

1. Chưa đăng nhập: chỉ thấy giao diện đăng nhập, không hiển thị dữ liệu quản trị.
2. Nhập sai mật khẩu: không truy cập được dashboard.
3. Đăng nhập đúng, hoàn tất đổi mật khẩu tạm nếu được yêu cầu: quay lại `/admin` và xem được dashboard.
4. Tra cứu tháng có dữ liệu và tháng rỗng; đối chiếu DynamoDB.
5. Xuất, xem trước và tải CSV; đối chiếu số bản ghi. Xuất lại ghi đè CSV cùng tháng.
6. Đăng xuất: dữ liệu và trạng thái đăng nhập phía ứng dụng bị xóa, không tiếp tục gửi token cũ. Reload và Back không được hiển thị dữ liệu cũ.
7. Kiểm tra phiên hết hạn: nếu không thể refresh, ứng dụng yêu cầu đăng nhập lại. Ghi lỗi nếu chưa đạt; đây là nghiệm thu thật, không suy ra từ việc deploy PASS.

## 7. Kiểm thử Postman: 401 và 403

Tạo hai request, dùng cùng API base của TV1:

```http
GET {{apiBase}}/attendance?month=2026-12
```

```http
POST {{apiBase}}/reports/monthly
Content-Type: application/json

{"month":"2026-12"}
```

Trong Authorization → OAuth 2.0 → Get New Access Token:

| Trường | Giá trị |
| --- | --- |
| Grant Type | Authorization Code (With PKCE) |
| Callback URL | URL đã thêm cho Postman ở bước 4 |
| Auth URL | `<COGNITO_DOMAIN>/oauth2/authorize` |
| Access Token URL | `<COGNITO_DOMAIN>/oauth2/token` |
| Client ID | Client ID TV1 |
| Client Secret | Để trống |
| Code Challenge Method | SHA-256 |
| Scope | `openid email attendance-api/attendance.read attendance-api/reports.write` |
| Client Authentication | Send client credentials in body |

Đăng nhập rồi Use Token. Chạy từng ca cho cả hai request:

| Token gửi đi | GET /attendance | POST /reports/monthly |
| --- | --- | --- |
| Access token hợp lệ, đủ cả hai scope | 200 | 200 |
| Không có Authorization header | 401 | 401 |
| Bearer `invalid-token` | 401 | 401 |
| Access token thật đã hết hạn | 401 | 401 |
| Access token hợp lệ, chỉ có `openid email` | 403 | 403 |
| Chỉ có scope read (kèm openid/email) | 200 | 403 |
| Chỉ có scope write (kèm openid/email) | 403 | 200 |

Để thử thiếu scope, lấy token mới bằng cùng public client và nhập Scope chỉ `openid email` (hoặc một scope dữ liệu như bảng); không chỉnh sửa JWT. Để thử hết hạn, lưu riêng access token thật, tắt auto-refresh trong Postman hoặc gửi token cố định qua Bearer Token, đợi qua thời điểm `exp` rồi gửi lại. Có thể đặt access token lifetime của client kiểm thử xuống 5 phút để chờ ít hơn; token đã cấp không đổi hạn theo cấu hình mới.

## 8. Kiểm tra triển khai lại và ghi nhận kết quả

Chạy lại không truyền hai tham số Cognito:

```powershell
.\.venv\Scripts\python.exe lambda/setup_admin_api_monthly_report.py `
  --bucket '<bucket-TV1>' --region us-east-1
```

Xác nhận authorizer giữ đúng issuer/audience, hai route giữ đúng scope, `/admin` vẫn công khai. Kiểm thử lại token hợp lệ, thiếu token và thiếu scope. Script sửa cả scope thiếu/sai/thừa; nếu thêm scope khác thủ công vào route, lần deploy sau sẽ đưa về đúng một scope trong bảng.

Lưu ảnh `docs/evidence/week-3/tv1-w3-04-*`, ghi bảng kết quả thực tế trong `docs/test-results.md` và worklog tuần 3. Che token, mật khẩu và presigned URL; không export token thật vào collection/environment được commit. Chỉ tick mục TV1 của issue #19 khi các ca nghiệm thu thực tế đều đạt.

## Lỗi thường gặp

- `invalid_scope`: chưa bật custom scopes cho App Client, hoặc frontend yêu cầu khác tên resource server/scope.
- `redirect_mismatch`: callback chưa khớp URL, sai API ID, thừa dấu `/` cuối hoặc thêm stage `$default` vào URL.
- Token hợp lệ nhưng API trả 403: token được cấp trước khi bật/request scope; đăng xuất rồi đăng nhập lại lấy token mới đủ scope.
- API trả 401: kiểm tra issuer, Client ID, thời hạn token và dùng access token của đúng pool TV1.
- Xem trước CSV lỗi CORS: kiểm tra quyền `s3:GetBucketCORS`, `s3:PutBucketCORS` và cấu hình S3 origin khớp API base.

## Tham khảo

- [AWS: JWT authorizer và scope của HTTP API](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html).
- [AWS: resource servers và custom scopes](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-define-resource-servers.html).
- [AWS: App Client và Authorization Code + PKCE](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-client-apps.html).
- [Postman: cấu hình OAuth 2.0](https://learning.postman.com/docs/use/send-requests/authorization/oauth-20).
