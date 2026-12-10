# Kiểm tra môi trường AWS Learner Lab

## Cấu hình đã kiểm tra

| Hạng mục | Kết quả |
| --- | --- |
| AWS Account ID | `511321204334` |
| Region | `us-east-1` — N. Virginia |
| VPC | `vpc-0bda5ccd0eab34c06`, trạng thái `Available`, IPv4 CIDR `172.31.0.0/16`, `Default VPC: Yes`. |
| IAM role | `LabRole` có sẵn và được gắn 7 policy. |
| Instance profile | `LabInstanceProfile` hiển thị trong phần thông tin của `LabRole`. |
| Giới hạn quyền quan sát được | Phiên Learner Lab xem được thông tin role và danh sách policy. Thao tác `access-analyzer:ListPolicyGenerations` bị từ chối. |

## Giới hạn của lab

- Lab giới hạn truy cập dịch vụ ở `us-east-1` và `us-west-2`.
- Khi Lambda cần truy cập dịch vụ AWS khác, thì ta sử dụng `LabRole` có sẵn.
- Lab cho phép tối đa 10 môi trường thực thi Lambda chạy đồng thời.
- Tài nguyên được giữ lại khi phiên lab hết giờ. Nếu chi phí cao hơn lab cho phép thì tài khoản có thể bị khóa lại.

Nguồn đối chiếu gồm màn hình VPC và IAM trên AWS Console, cùng các mục *Environment Overview*, *Region restriction* và *Service usage and other restrictions* trong Readme của Learner Lab.

## Minh chứng W1-03

- [Default VPC tại N. Virginia (`us-east-1`)](evidence/week-1/w1-03-vpc.png) — ảnh hiển thị Account ID, Region, VPC ID, trạng thái `Available` và IPv4 CIDR `172.31.0.0/16`.
- [Thông tin `LabRole` và danh sách policy](evidence/week-1/w1-03-labrole.png) — ảnh hiển thị Account ID, `LabInstanceProfile` và 7 policy gắn với role.

## S3 — Bucket báo cáo

Bucket `w1-attendance-test` tại `us-east-1` dùng để lưu tệp CSV mẫu `reports/w1-test.csv`. [Minh chứng tệp CSV](evidence/week-1/w1-01-s3-csv.png)

| Tag | Giá trị dự kiến |
| --- | --- |
| `Project` | `RFID-QR-Attendance` |
| `Owner` | `cloud-attendance-team` |
