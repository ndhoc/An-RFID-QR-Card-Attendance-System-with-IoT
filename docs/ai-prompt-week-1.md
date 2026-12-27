# Prompt 1

## Model, phiên bản

Gemini Hydrogen 

## Prompt đã dùng

Dưới đây là  tài liệu hướng dẫn thực hành hoàn chỉnh từ A–Z dành cho việc tìm hiểu các dịch vụ AWS IoT Core, Lambda, DynamoDB, S3, API Gateway và SNS cho hệ thống điểm danh:

## Nội dung AI tạo ra

# BÀI LAB TỔNG HỢP TỪ A–Z: XÂY DỰNG HỆ THỐNG CHẤM CÔNG IOT TRÊN AWS (IOT CORE → LAMBDA → DYNAMODB → API GATEWAY → S3 → SNS)

> **Môi trường:** AWS Academy Learner Lab — Region `US East (N. Virginia) us-east-1`

## Mục tiêu bài Lab tổng hợp

Sau bài lab này bạn sẽ nắm và tự tay kiểm chứng được toàn bộ 3 luồng dữ liệu cốt lõi của đồ án chấm công:

1. **Luồng thu thập dữ liệu IoT:** Gửi bản tin quẹt thẻ (MQTT JSON) → AWS IoT Core (Topic + IoT Rule) → AWS Lambda → Amazon DynamoDB.
2. **Luồng quản trị (Admin API):** Trình duyệt → Amazon API Gateway → AWS Lambda (`admin_api`) → Amazon DynamoDB.
3. **Luồng báo cáo tháng:** AWS Lambda (`monthly_report`) → đọc DynamoDB → lưu CSV lên Amazon S3 → gửi Email qua Amazon SNS.

---

# PHẦN 1: BÀI LAB 1 — AWS IOT CORE → AWS LAMBDA (25–35 phút)

### 1.1. 5 khái niệm cốt lõi cần nắm trước khi bấm (5 phút)

Khi mở AWS IoT Core, bạn chỉ cần nhớ đúng 5 thứ sau:

1. **Device Data Endpoint:** Địa chỉ máy chủ MQTT (broker) riêng của tài khoản AWS (dạng `xxx-ats.iot.us-east-1.amazonaws.com`), nơi `reader/reader.py` sẽ kết nối tới.
2. **Thing:** Hồ sơ đại diện cho 1 thiết bị vật lý/mô phỏng trên cloud (ví dụ đầu đọc thẻ `reader-tv2-01`).
3. **Certificate & IoT Policy:** Bộ chứng chỉ bảo mật X.509 để xác thực thiết bị và phân quyền thiết bị được Connect / Publish / Subscribe trên topic nào (khác với IAM Policy).
4. **MQTT Topic:** "Kênh" gửi dữ liệu dạng đường dẫn (ví dụ `attendance/scans-tv2`).
5. **IoT Rule (Message Routing):** Bộ lọc dùng cú pháp giống SQL (`SELECT * FROM 'attendance/scans-tv2'`) để tự động chuyển bản tin từ Topic sang dịch vụ khác (Lambda, DynamoDB, SNS...).

---

### 1.2. Thực hành từng bước trên AWS Console

> Đảm bảo góc trên bên phải AWS Console đang là **US East (N. Virginia) us-east-1**.

#### Bước 1: Xem tổng quan IoT Core & lấy Endpoint

1. Gõ **IoT Core** vào thanh Search trên cùng và mở dịch vụ.
2. Ở menu bên trái, kéo xuống cuối chọn **Settings**.
3. Quan sát mục **Device data endpoint** → ghi chú lại (đây là địa chỉ mà thiết bị đọc thẻ sẽ kết nối qua cổng TLS 8883 ở các tuần sau).

#### Bước 2: Tạo thử 1 Thing + Certificate (hiểu cách thiết bị thật xác thực)

1. Menu bên trái: **Manage → All devices → Things → Create things**.
2. Chọn **Create single thing** → **Next**.
3. Thing name: `reader-tv2-01` → giữ mặc định → **Next**.
4. Chọn **Auto-generate a new certificate (recommended)** → **Next**.
5. Mục Policies: bấm **Create policy** (mở tab mới) để kiểm tra xem Learner Lab có cho tạo IoT Policy không:
* Policy name: `w1-tv2-reader-policy`
* Action: `iot:Connect`, `iot:Publish`, `iot:Subscribe`, `iot:Receive` — Resource: `*` (chỉ để test lab) → **Create**.
* Quay lại tab tạo Thing, tích chọn `w1-tv2-reader-policy` → **Create thing**.


6. Quan sát màn hình **Download certificates and keys** (gồm Device certificate, Private key, Root CA — đây chính là 3 file `reader/reader.py` sẽ dùng sau này; hiện tại chưa cần tải về cũng được) → bấm **Done**.

> **Ghi chú:** Nếu Learner Lab báo lỗi thiếu quyền ở bước tạo Policy/Thing nào, chụp ảnh lại ngay vì đó chính là dữ liệu thực tế cho mục "Giới hạn Learner Lab".

#### Bước 3: Tạo 1 Lambda nhận dữ liệu test (đích đến của IoT Rule)

1. Mở tab mới, tìm dịch vụ **Lambda → Create function**.
2. Chọn **Author from scratch**:
* Function name: `w1-tv2-iot-receiver`
* Runtime: `Python 3.12`
* Mở mục **Change default execution role** → chọn **Use an existing role** → chọn **LabRole** (bắt buộc trong Learner Lab!).


3. Bấm **Create function**.
4. Kéo xuống mục **Code source**, mở `lambda_function.py`, thay bằng đoạn code sau rồi bấm **Deploy**:

```python
import json


def lambda_handler(event, context):
    print("RECEIVED_FROM_IOT:", json.dumps(event))
    return {
        "ok": True,
        "received": event
    }

```

#### Bước 4: Tạo IoT Rule nối Topic → Lambda (trọng tâm của đồ án)

1. Quay lại tab IoT Core, menu bên trái chọn **Message routing → Rules → Create rule**.
2. **Step 1 — Specify rule properties:**
* Rule name: `w1_tv2_attendance_rule` (lưu ý: chỉ dùng chữ, số và dấu gạch dưới `_`, không dùng `-`).
* Bấm **Next**.


3. **Step 2 — Configure SQL statement:**
* Nhập câu SQL:


```sql
SELECT * FROM 'attendance/scans-tv2'

```


* Bấm **Next**.


4. **Step 3 — Attach rule actions:**
* Chọn Action 1: **Lambda**
* Lambda function: chọn `w1-tv2-iot-receiver`
* Bấm **Next**.


5. **Step 4 — Review and create:** kiểm tra lại SQL và Action → bấm **Create**.


#### Bước 5: Gửi thử 1 bản tin quẹt thẻ giả lập

Thử **Cách A** trước; nếu lỗi thì dùng **Cách B** (và ghi nhận lại cả lỗi đó vào báo cáo!).

* **Cách A — Dùng MQTT Test Client trên Console:**
1. Menu bên trái IoT Core → **Test → MQTT test client**.
2. Chuyển sang tab **Publish to a topic**.
3. Topic name: `attendance/scans-tv2`
4. Message payload:
```json
{
  "event_id": "scan-tv2-001",
  "card_id": "CARD-002",
  "reader_id": "reader-tv2-01",
  "scanned_at": "2026-12-10T01:00:00Z"
}

```


5. Bấm **Publish**.


* **Cách B — Nếu Cách A báo lỗi WebSocket / không kết nối được (rất hay gặp ở Learner Lab):**
Quay lại khung Terminal Vocareum trên trang Canvas và chạy:
```bash
aws iot-data publish \
  --topic "attendance/scans-tv2" \
  --cli-binary-format raw-in-base64-out \
  --payload '{"event_id":"scan-tv2-001","card_id":"CARD-002","reader_id":"reader-tv2-01","scanned_at":"2026-12-10T01:00:00Z"}' \
  --region us-east-1

```


*(Nếu terminal báo không nhận diện cờ `--cli-binary-format` vì dùng AWS CLI v1, chỉ cần bỏ dòng `--cli-binary-format raw-in-base64-out` đi rồi chạy lại.)*

#### Bước 6: Kiểm chứng dữ liệu đã tới Lambda qua CloudWatch Logs

1. Quay lại tab Lambda → mở hàm `w1-tv2-iot-receiver`.
2. Chọn tab **Monitor** → bấm **View CloudWatch logs**.
3. Nhấn vào Log stream mới nhất (đợi khoảng 10–15 giây và bấm Refresh nếu chưa hiện).
4. Tìm dòng có chữ:
`RECEIVED_FROM_IOT: {"event_id": "scan-tv2-001", "card_id": "CARD-002", ...}`


---

# PHẦN 2: BÀI LAB 2 — AWS LAMBDA + AMAZON DYNAMODB (25–30 phút)

Ở phần này ta sẽ nối tiếp luôn hàm `w1-tv2-iot-receiver` ở bài trước để hoàn thiện trọn mạch **IoT Core → Lambda → DynamoDB**.

### 2.1. Khái niệm cốt lõi cần nắm trước khi làm (5 phút)

#### Amazon DynamoDB

* **NoSQL (Key-Value / Document):** Không cần khai báo sẵn toàn bộ cột như SQL, chỉ cần khai báo khóa chính (Primary Key).
* **Partition Key (PK) + Sort Key (SK):**
* Trong đồ án, nếu chọn `PK = employee_id` và `SK = scanned_at` (chuẩn ISO 8601, vd: `2026-12-10T01:00:00Z`), bạn có thể truy vấn cực nhanh "tất cả lượt quẹt của nhân viên `NV002` trong tháng 12" nhờ thứ tự sắp xếp sẵn theo thời gian.


* **Query vs Scan:** `Query` tìm trực tiếp theo khóa chính (nhanh, ít tốn chi phí); `Scan` quét toàn bộ bảng (chậm, chỉ dùng khi bất đắc dĩ hoặc tạo thêm GSI — Global Secondary Index).
* **On-Demand capacity:** Trả theo số lượt đọc/ghi thực tế, rất phù hợp với đồ án và Learner Lab.

#### AWS Lambda

* **Serverless:** Không phải quản lý server, chỉ trả phí theo thời gian chạy (ms) và RAM.
* **Execution Role (LabRole):** Cấp quyền cho code bên trong Lambda được gọi sang DynamoDB, S3, SNS và ghi CloudWatch Logs.
* **Environment Variables:** Lưu tên bảng DynamoDB, tên bucket S3... ở cấu hình ngoài code để dễ thay đổi.
* **Timeout:** Mặc định chỉ 3 giây — lần khởi chạy lạnh (cold start) kết nối SDK tới DynamoDB rất dễ chạm mốc này.

---

### 2.2. Thực hành từng bước trên AWS Console (`us-east-1`)

#### Bước 1: Tạo bảng DynamoDB

1. Mở thanh Search trên Console → gõ **DynamoDB** → chọn **Tables** (menu trái) → **Create table**.
2. Điền thông tin bảng:
* Table name: `w1-tv2-attendance`
* Partition key: `employee_id` — kiểu `String`
* Sort key: `scanned_at` — kiểu `String`


3. Mục Table settings: chọn **Customize settings** → ở phần Read/write capacity settings chọn **On-demand**.
4. Các mục khác giữ mặc định → bấm **Create table** và đợi trạng thái chuyển sang **Active**.

#### Bước 2: Cấu hình Environment Variable & kiểm tra Timeout cho Lambda

1. Mở lại dịch vụ Lambda → chọn hàm `w1-tv2-iot-receiver` (đã tạo ở phần 1 với role `LabRole`). *(Nếu muốn tách riêng, bạn có thể tạo hàm mới `w1-tv2-ddb-test`, runtime `Python 3.12`, Execution Role `LabRole`.)*
2. Vào tab **Configuration** → chọn **Environment variables → Edit → Add environment variable**:
* Key: `TABLE_NAME`
* Value: `w1-tv2-attendance`
* Bấm **Save**.


3. Vào **Configuration → General configuration**:
* Quan sát đang để `Timeout: 3 sec`. Bạn có thể giữ nguyên để thử lần đầu xem có chạm timeout không; nếu khi Test gặp lỗi `Task timed out after 3.00 seconds` thì bấm **Edit** tăng lên `10 sec` (và nhớ ghi trải nghiệm này vào mục giới hạn Learner Lab!).



#### Bước 3: Viết code Python (`boto3`) ghi & truy vấn DynamoDB

1. Chuyển sang tab **Code** → mở `lambda_function.py`, dán đoạn code sau vào rồi bấm **Deploy**:

```python
import json
import os
import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])

# Bảng ánh xạ giả lập thẻ -> nhân viên để test tuần 1
CARD_MAP = {
    "CARD-002": "NV002",
    "CARD-012": "NV012",
}


def lambda_handler(event, context):
    print("INPUT_EVENT:", json.dumps(event))

    card_id = event.get("card_id", "CARD-002")
    employee_id = event.get("employee_id") or CARD_MAP.get(card_id, "UNKNOWN")
    scanned_at = event.get("scanned_at", "2026-12-10T01:00:00Z")

    item = {
        "employee_id": employee_id,
        "scanned_at": scanned_at,
        "event_id": event.get("event_id", "scan-tv2-lambda-001"),
        "card_id": card_id,
        "reader_id": event.get("reader_id", "reader-tv2-01"),
        "shift": "SANG",
    }

    # 1. Ghi bản ghi vào DynamoDB
    table.put_item(Item=item)

    # 2. Truy vấn lại các bản ghi tháng 12/2026 của nhân viên này bằng Query
    resp = table.query(
        KeyConditionExpression=Key("employee_id").eq(employee_id)
        & Key("scanned_at").begins_with("2026-12")
    )

    result = {
        "ok": True,
        "saved_item": item,
        "queried_count": resp["Count"],
        "items": resp["Items"],
    }
    print("RESULT:", json.dumps(result))
    return result

```

#### Bước 4: Chạy Test trực tiếp trên Lambda Console

1. Ở tab **Test**, chọn **Create new event**:
* Event name: `test_scan_01`
* Event JSON:
```json
{
  "event_id": "scan-tv2-lambda-001",
  "card_id": "CARD-002",
  "reader_id": "reader-tv2-01",
  "scanned_at": "2026-12-10T01:05:00Z"
}

```




2. Bấm **Save** rồi bấm **Test**.
3. Xem kết quả trả về trong khung **Execution results**:
* Xác nhận `"ok": true`, `"queried_count": 1`.
* Quan sát dòng Log output có `Duration`, `Init Duration` (cold start) và `Max Memory Used`.

4. Vào tab **Monitor → View CloudWatch logs** → mở log stream mới nhất để xem dòng `INPUT_EVENT` và `RESULT`.


#### Bước 5: Kiểm tra và tự Query trên giao diện DynamoDB

1. Quay lại tab **DynamoDB → Tables → `w1-tv2-attendance**` → bấm **Explore table items**.
2. Kiểm tra bản ghi `employee_id = NV002`, `scanned_at = 2026-12-10T01:05:00Z` đã xuất hiện trong bảng.
3. Ngay trên màn hình đó, mở khung **Scan or query items** → chuyển sang tab **Query**:
* Nhập `employee_id`: `NV002`
* Chọn điều kiện `scanned_at`: **Begins with** → `2026-12` → bấm **Run**.
* Quan sát DynamoDB lọc ra đúng bản ghi mà không cần quét cả bảng.


#### Bước 6 (Bonus — 2 phút): Kiểm thử xuyên suốt IoT Core → Lambda → DynamoDB

Nếu bạn cập nhật trực tiếp hàm `w1-tv2-iot-receiver`, hãy chạy lại lệnh `publish` (hoặc MQTT Test Client) với `"event_id": "scan-tv2-002"` và `"scanned_at": "2026-12-10T09:30:00Z"`, rồi bấm Refresh trong DynamoDB **Explore table items** — bạn sẽ thấy bản ghi thứ 2 tự động xuất hiện!

---

# PHẦN 3: BÀI LAB 3 — AMAZON API GATEWAY + AMAZON S3 + AMAZON SNS (30–35 phút)

Hoàn thiện 2 luồng còn lại của hệ thống:

* **Luồng A (Quản trị):** Trình duyệt → API Gateway → Lambda (`admin_api`) → DynamoDB
* **Luồng B (Báo cáo tháng):** Lambda (`monthly_report`) → đọc DynamoDB → lưu CSV lên S3 → gửi Email qua SNS

> ⚠️ **Kiểm tra trước khi làm:** Nếu phiên lab trước đã hết 4 giờ, hãy bấm **Start Lab** đợi chấm AWS 🟢 rồi mở lại Console ở `us-east-1`. Tiện thể mở DynamoDB xem bảng `w1-tv2-attendance` có còn giữ lại sau khi lab dừng không (đây cũng là 1 điểm thực nghiệm rất hay để ghi vào mục giới hạn Learner Lab!).

### 3.1. Khái niệm cốt lõi (5 phút)

1. **Amazon API Gateway (HTTP API):** Mở một đường dẫn `https://...` công khai nối thẳng vào Lambda (gọi là Lambda Proxy Integration). Khi trang web tĩnh gọi API khác tên miền, cần bật CORS để trình duyệt không chặn.
2. **Amazon S3:** Lưu file theo cặp `Bucket` + `Object Key` (vd: `reports/2026-12.csv`). Tên Bucket phải duy nhất toàn cầu. Bucket chứa báo cáo chấm công nên giữ `Block all public access = Bật` (riêng tư).
3. **Amazon SNS:** Mô hình `Topic` → `Subscription`. Lambda chỉ cần publish vào Topic, SNS sẽ gửi tới các Subscriber. Trong Learner Lab nên dùng **Email** (SMS bị giới hạn sandbox) và người nhận bắt buộc phải bấm **Confirm subscription** trong hộp thư trước.

---

### 3.2. Thực hành API Gateway (`GET /attendance`)

#### Bước 1: Tạo Lambda `w1-tv2-admin-api`

1. Vào **Lambda → Create function → Author from scratch**:
* Function name: `w1-tv2-admin-api`
* Runtime: `Python 3.12`
* Execution role: **Use an existing role → LabRole**


2. Vào tab **Configuration**:
* **General configuration → Edit:** tăng Timeout lên `10 sec` → **Save**.
* **Environment variables → Edit → Add:** `TABLE_NAME = w1-tv2-attendance` → **Save**.


3. Vào tab **Code**, dán code sau rồi bấm **Deploy**:

```python
import json
import os
import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):
    params = event.get("queryStringParameters") or {}
    employee_id = params.get("employee_id", "NV002")

    resp = table.query(
        KeyConditionExpression=Key("employee_id").eq(employee_id)
    )

    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps({
            "ok": True,
            "employee_id": employee_id,
            "count": resp["Count"],
            "items": resp["Items"],
        }),
    }

```

#### Bước 2: Tạo HTTP API trên API Gateway

1. Search **API Gateway → Create API** → chọn **HTTP API → Build**.
2. **Step 1 — Create and configure integrations:**
* Bấm **Add integration** → chọn **Lambda** → chọn `w1-tv2-admin-api`.
* API name: `w1-tv2-attendance-api` → bấm **Next**.


3. **Step 2 — Configure routes:**
* Method: `GET`
* Resource path: `/attendance`
* Integration target: `w1-tv2-admin-api` → bấm **Next**.


4. **Step 3 — Define stages:** giữ mặc định `$default` (Auto-deploy bật sẵn) → **Next → Create**.
5. *(Xem thêm CORS):* Menu bên trái chọn **Develop → CORS** để biết vị trí cấu hình sau này cho trang web `admin/index.html`.

#### Bước 3: Test trực tiếp trên trình duyệt

1. Ở trang tổng quan API vừa tạo, copy **Invoke URL** (dạng `[https://xxxx.execute-api.us-east-1.amazonaws.com](https://xxxx.execute-api.us-east-1.amazonaws.com)`).
2. Mở tab trình duyệt mới, dán:
`<Invoke URL>/attendance?employee_id=NV002`
3. Thấy trình duyệt hiển thị JSON có `"ok": true` và danh sách bản ghi từ DynamoDB.


---

### 3.3. Thực hành S3 + SNS (Xuất CSV & Gửi Email)

#### Bước 4: Tạo S3 Bucket lưu báo cáo

1. Search **S3 → Create bucket** (đảm bảo region `us-east-1`).
2. Bucket name: `w1-tv2-attendance-reports-<4-so-bat-ky>` (vd: `w1-tv2-attendance-reports-1210` — chỉ chữ thường, số, dấu `-`, duy nhất toàn cầu).
3. Giữ nguyên **Block all public access = Bật** → bấm **Create bucket**.

#### Bước 5: Tạo SNS Topic & xác nhận Email

1. Search **SNS (Simple Notification Service)** → menu trái **Topics → Create topic**.
2. Chọn Type: **Standard**, Name: `w1-tv2-attendance-report` → **Create topic**.
3. Copy lại **ARN** của Topic vừa tạo (dạng `arn:aws:sns:us-east-1:xxxxxxxxxxxx:w1-tv2-attendance-report`).
4. Ở mục **Subscriptions** bên dưới → bấm **Create subscription**:
* Protocol: `Email`
* Endpoint: nhập email thật của bạn → **Create subscription**.


5. ⚠️ **Bắt buộc:** Mở hộp thư email (kiểm tra cả Spam/Quảng cáo), mở thư từ **AWS Notifications** và bấm **Confirm subscription**. Quay lại SNS Console bấm Refresh thấy trạng thái chuyển thành **Confirmed**.

#### Bước 6: Tạo Lambda `w1-tv2-monthly-report` (DynamoDB → S3 → SNS)

1. Vào **Lambda → Create function → Author from scratch**:
* Function name: `w1-tv2-monthly-report`
* Runtime: `Python 3.12`
* Execution role: **Use an existing role → LabRole**


2. Vào tab **Configuration**:
* **General configuration → Edit:** tăng Timeout lên `15 sec` → **Save**.
* **Environment variables → Edit**, thêm đủ 3 biến:
* `TABLE_NAME` = `w1-tv2-attendance`
* `BUCKET_NAME` = `<tên bucket S3 vừa tạo ở Bước 4>`
* `TOPIC_ARN` = `<ARN 5 Bước SNS Topic copy của vừa ở>`




3. Vào tab **Code**, dán đoạn code sau rồi bấm **Deploy**:

```python
import csv
import io
import json
import os
import boto3

dynamodb = boto3.resource("dynamodb")
s3 = boto3.client("s3")
sns = boto3.client("sns")

table = dynamodb.Table(os.environ["TABLE_NAME"])
BUCKET_NAME = os.environ["BUCKET_NAME"]
TOPIC_ARN = os.environ["TOPIC_ARN"]


def lambda_handler(event, context):
    month = event.get("month", "2026-12")

    # 1. Đọc dữ liệu chấm công từ DynamoDB (lọc theo tháng trong bản test nhỏ)
    items = table.scan().get("Items", [])
    month_items = [
        it for it in items
        if str(it.get("scanned_at", "")).startswith(month)
    ]

    # 2. Tạo nội dung file CSV trong bộ nhớ
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["employee_id", "scanned_at", "event_id", "card_id", "reader_id", "shift"])
    for it in month_items:
        writer.writerow([
            it.get("employee_id", ""),
            it.get("scanned_at", ""),
            it.get("event_id", ""),
            it.get("card_id", ""),
            it.get("reader_id", ""),
            it.get("shift", ""),
        ])

    # 3. Lưu CSV lên Amazon S3
    s3_key = f"reports/{month}.csv"
    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=s3_key,
        Body=buf.getvalue().encode("utf-8"),
        ContentType="text/csv; charset=utf-8",
    )

    # 4. Gửi thông báo qua Amazon SNS
    sns_resp = sns.publish(
        TopicArn=TOPIC_ARN,
        Subject=f"[Attendance] Bao cao thang {month} da san sang",
        Message=(
            f"Bao cao cham cong ky {month} da duoc luu thanh cong.\n"
            f"- Bucket: {BUCKET_NAME}\n"
            f"- File: {s3_key}\n"
            f"- So ban ghi: {len(month_items)}"
        ),
    )

    return {
        "ok": True,
        "month": month,
        "row_count": len(month_items),
        "s3_bucket": BUCKET_NAME,
        "s3_key": s3_key,
        "sns_message_id": sns_resp["MessageId"],
    }

```

#### Bước 7: Chạy Test & kiểm chứng ở 3 nơi

1. Trên Lambda `w1-tv2-monthly-report`, sang tab **Test**, tạo event với JSON `{"month": "2026-12"}` rồi bấm **Test**.
* Xác nhận trả về `"ok": true`, `"s3_key": "reports/2026-12.csv"`, `"sns_message_id": "..."`.

2. Mở **S3 → bucket của bạn → thư mục `reports/**`:
* Thấy file `2026-12.csv` (có thể bấm Download mở xem nội dung CSV).

3. Mở hộp thư Email cá nhân:
* Thấy email tiêu đề `[Attendance] Bao cao thang 2026-12 da san sang`.
```

## Phần bạn đã sửa / hoàn thiện

Gemini chỉ dẫn trên phiên bản cũ của AWS nên em phải tự mò Settings trong AWS chứ không làm theo câu trả lời được, điển hình là phần thực hành về AWS IoT Core thì để tìm IoT Data Endpoint thì phải tìm trong Domain chứ không phải trong Settings như trong phần trả lời của Gemini (https://www.youtube.com/watch?v=8aadX8JH_-o)

# Prompt 2

## Công cụ, phiên bản

Gemini Hydrogen

## Prompt đã dùng

Rà soát sơ đồ kiến trúc đã vẽ trong draw.io theo issue #7 và luồng đã chốt ở W1-06. Kiểm tra sơ đồ có đủ sáu dịch vụ AWS, thể hiện rõ ba luồng quét thẻ, tra cứu chấm công và xuất báo cáo tháng, đồng thời khớp với phần giải thích trong `docs/architecture.md` hay chưa. Chỉ ra vị trí cần bổ sung hoặc chỉnh lại.

## Nội dung AI tạo ra

**Sơ đồ bạn vừa vẽ đủ cho phần vẽ của issue #7.** Bản PNG có đủ sáu dịch vụ AWS, gồm IoT Core, Lambda, DynamoDB, API Gateway, S3 và SNS. Sơ đồ đã được chèn vào `docs/architecture.md` và thể hiện cả ba luồng sau. [Sơ đồ kiến trúc](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.drawio.png) · [Tài liệu kiến trúc](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/architecture.md)

1. **Quét thẻ RFID/QR.** Đầu đọc mô phỏng gửi bản tin qua MQTT trên TLS đến IoT Core. IoT Rule khớp topic `attendance/scans` và chuyển sự kiện sang Lambda `attendance`. Hàm tra cứu thẻ và ca, xác định trạng thái đi muộn rồi ghi bản ghi chấm công vào DynamoDB.
2. **Tra cứu chấm công.** Trang quản trị gửi yêu cầu HTTPS qua API Gateway. Lambda `admin_api` truy vấn bản ghi trong DynamoDB theo bộ lọc và trả kết quả JSON về trang quản trị qua API Gateway.
3. **Xuất báo cáo tháng.** Trang quản trị gửi yêu cầu tạo báo cáo qua API Gateway. Lambda `monthly_report` đọc dữ liệu chấm công theo tháng, lưu CSV lên S3 và trả liên kết tải có thời hạn. Sau khi lưu thành công, Lambda gửi thông báo qua SNS để quản trị viên nhận email.

Có một chi tiết nên ghi rõ hơn trên hình. Nhãn giữa Lambda `attendance` và DynamoDB hiện ghi “Tra cứu thẻ và ca, ghi chấm công”. Phần giải thích trong tài liệu còn nêu bước **xác định ca và đánh dấu đi muộn**. Bạn có thể thêm nhãn “Xác định ca, đánh dấu đi muộn” ngay ở Lambda `attendance` để người xem thấy bước xử lý trước khi dữ liệu được ghi.

Phần còn lại để hoàn thành issue ở thời điểm rà soát là nhờ bạn Hoàng Anh kiểm tra hướng các mũi tên và luồng quản trị, báo cáo, rồi ghi nhận cả hai thành viên đã duyệt. [Issue #7](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/7)

## Phần bạn đã sửa / hoàn thiện

Em tự vẽ sơ đồ bằng draw.io, đặt nhãn cho các mũi tên rồi xuất ảnh và đưa vào tài liệu kiến trúc. Em dùng phản hồi của AI để rà lại sơ đồ theo checklist của issue #7 và xác định nhãn ở bước xử lý đi muộn cần ghi rõ hơn.

# Prompt 3

## Công cụ, phiên bản

Gemini Hydrogen

## Prompt đã dùng

Kiểm tra hai ảnh chụp CloudShell và S3 Console của bucket `w1-attendance-test` để xác định đã đủ minh chứng cho issue #4 chưa. Đối chiếu Account ID, thời điểm chạy script, Region, tên bucket, trạng thái chặn truy cập công khai, hai tag `Project` và `Owner`, cùng kết quả chạy. Chỉ rõ mỗi ảnh chứng minh phần nào.

## Nội dung AI tạo ra

**Đủ rồi. Hai ảnh này đáp ứng phần minh chứng kiểm tra bucket S3 trên Learner Lab của issue #4.**

- **Ảnh 1 — CloudShell và quyền truy cập bucket.** CloudShell hiển thị lệnh `python3 setup_s3.py --bucket w1-attendance-test --region us-east-1`, Account ID, thời điểm kiểm tra **21:34:29 ngày 10/12/2026 (UTC+7)**, tên bucket và Region. Dòng `Reused existing bucket` cho biết script đã dùng lại bucket thử hiện có. Cả bốn thiết lập Block Public Access đều là `True` và dòng cuối là `Status: PASS`. Phần S3 Console phía trên xác nhận trực tiếp **Block all public access: On** cho cùng bucket. [Ảnh CloudShell và quyền truy cập](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-04-s3-tv1-permissions.png)
- **Ảnh 2 — Tag trên S3 Console.** Phần **User-defined tags** của bucket `w1-attendance-test` hiển thị hai dòng `Owner = cloud-attendance-team` và `Project = RFID-QR-Attendance`. Các giá trị này khớp với phần `Tags` trong kết quả CloudShell. [Ảnh hai tag trên S3 Console](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/blob/main/docs/evidence/week-1/w1-04-s3-tv1-tags.png)

Trước khi commit, che dòng tên đăng nhập có thông tin sinh viên ở góc trên bên phải. Giữ Account ID trong phần kết quả CloudShell vì checklist yêu cầu thông tin này. Lưu hai ảnh vào `docs/evidence/week-1/`, ghi kết quả kiểm tra và gắn link ảnh trong `docs/aws-setup.md`, rồi tick mục TV1 chạy script và lưu minh chứng trong issue. [Issue #4](https://github.com/ndhoc/An-RFID-QR-Card-Attendance-System-with-IoT/issues/4)

## Phần bạn đã sửa / hoàn thiện

Bạn Hoàng Anh viết script thiết lập S3. Em tự chạy script trên CloudShell trong Learner Lab, kiểm tra lại cấu hình của bucket có sẵn trên S3 Console và chụp hai ảnh. Sau khi rà lại các thông tin, em lưu hai ảnh vào thư mục minh chứng của repo.

