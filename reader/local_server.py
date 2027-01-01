"""Serve a local scan UI and delegate MQTT publishing to the existing reader."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from functools import partial
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


DIRECTORY = Path(__file__).resolve().parent
PROJECT_DIRECTORY = DIRECTORY.parent

# Cấu hình chạy trực tiếp bằng nút Run của IDE.
# Các đường dẫn tính từ vị trí file này, không phụ thuộc thư mục terminal.
IOT_ENDPOINT = "atyiyaclwxu8p-ats.iot.us-east-1.amazonaws.com"
DEVICE_ID = "rfid-qr-attendance-reader-01"
CERTIFICATE_ID = "ffd0bff16ca91b5da2b305fcbb00d84b17e3d1623c314e4380254ea56859f97b"
CERTIFICATE_PATH = DIRECTORY / "certs" / f"{CERTIFICATE_ID}-certificate.pem.crt"
PRIVATE_KEY_PATH = DIRECTORY / "certs" / f"{CERTIFICATE_ID}-private.pem.key"
ROOT_CA_PATH = DIRECTORY / "certs" / "AmazonRootCA1.pem"
AWS_CREDENTIALS_PATH = PROJECT_DIRECTORY / ".aws" / "credentials"
AWS_REGION = "us-east-1"
AWS_PROFILE = "default"
CREDENTIAL_TABLE = "AttendanceCredentials"
READER_PATH = DIRECTORY / "reader.py"
HTML_PATH = DIRECTORY / "index.html"
MQTT_PORT = 8883
WEB_PORT = 8765


def load_cards() -> list[dict]:
    # Open a fresh session so replacing temporary Learner Lab credentials works on reload.
    session = boto3.Session(profile_name=os.getenv("AWS_PROFILE", AWS_PROFILE))
    table = session.resource(
        "dynamodb", region_name=os.getenv("AWS_DEFAULT_REGION", AWS_REGION),
        config=Config(connect_timeout=3, read_timeout=5, retries={"total_max_attempts": 2}),
    ).Table(os.getenv("CREDENTIAL_TABLE", CREDENTIAL_TABLE))
    options = {"ProjectionExpression": "credentialKey, fullName, cardId, qrCode, #enabled",
               "ExpressionAttributeNames": {"#enabled": "active"}, "ConsistentRead": True}
    cards = []
    while True:
        page = table.scan(**options)
        cards.extend(page["Items"])
        if not page.get("LastEvaluatedKey"):
            return sorted(cards, key=lambda card: card["credentialKey"])
        options["ExclusiveStartKey"] = page["LastEvaluatedKey"]


class ScanHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, reader_command: list[str], **kwargs):
        self.reader_command = reader_command
        super().__init__(*args, **kwargs)

    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(5)

    def respond(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def reply(self, status: int, data: dict) -> None:
        self.respond(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def valid_host(self) -> bool:
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self) -> None:
        if not self.valid_host():
            self.reply(403, {"error": "Mở giao diện bằng địa chỉ 127.0.0.1 được in trong terminal."})
        elif self.path in ("/", "/index.html"):
            self.respond(200, HTML_PATH.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/cards":
            if self.headers.get("X-Local-Reader") != "1":
                self.reply(403, {"error": "Mở danh sách từ trang đầu đọc."})
                return
            try:
                self.reply(200, {"cards": load_cards()})
            except (BotoCoreError, ClientError, OSError):
                self.reply(503, {"error": "Không tải được thẻ. Kiểm tra phiên Lab, credentials và quyền đọc DynamoDB."})
        else:
            self.reply(404, {"error": "Không tìm thấy đường dẫn."})

    def do_POST(self) -> None:
        # Consume bounded request bodies before closing, including rejected requests.
        # Otherwise Windows can reset the connection before the browser reads an error.
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError
            raw_body = self.rfile.read(length)
        except (ValueError, OSError):
            self.reply(400, {"error": "Nội dung yêu cầu không hợp lệ (tối đa 4096 byte)."})
            return
        origin = f"http://127.0.0.1:{self.server.server_port}"
        if not self.valid_host() or self.headers.get("Origin") != origin:
            self.reply(403, {"error": "Chỉ chấp nhận yêu cầu từ giao diện cục bộ."})
            return
        if self.path != "/api/scan":
            self.reply(404, {"error": "Không tìm thấy đường dẫn."})
            return
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.reply(415, {"error": "Yêu cầu phải dùng application/json."})
            return
        try:
            payload = json.loads(raw_body)
            if not isinstance(payload, dict):
                raise ValueError
            kind = payload.get("credentialType")
            code = payload.get("credentialId")
            if kind not in ("RFID", "QR") or not isinstance(code, str) or not 0 < len(code.strip()) <= 512:
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            self.reply(400, {"error": "Chọn RFID/QR và nhập mã thẻ hợp lệ (tối đa 512 ký tự)."})
            return

        # No shell, browser-provided paths, credentials, or simulated timestamps.
        try:
            result = subprocess.run(
                [*self.reader_command, "--credential-type", kind, "--credential-id", code.strip()],
                capture_output=True, text=True, encoding="utf-8", timeout=20, check=False,
            )
            if result.returncode:
                self.reply(502, {"error": "Reader chưa xác nhận gửi thành công. Kiểm tra mạng, endpoint, certificate, policy và thư viện paho-mqtt."})
                return
            event = json.loads(result.stdout.split("\n", 1)[1])
        except subprocess.TimeoutExpired:
            self.reply(504, {"error": "Hết thời gian chờ reader. Chưa rõ lượt quét đã gửi hay chưa; kiểm tra AWS trước khi gửi lại."})
            return
        except (OSError, ValueError, IndexError):
            self.reply(502, {"error": "Không đọc được xác nhận từ reader. Kiểm tra AWS trước khi gửi lại."})
            return
        self.reply(200, {"status": "PUBLISHED", "event": event})


def main() -> None:
    os.environ.setdefault("AWS_SHARED_CREDENTIALS_FILE", str(AWS_CREDENTIALS_PATH))
    parser = argparse.ArgumentParser(description="Local RFID/QR simulator at http://127.0.0.1:8765")
    parser.add_argument("--endpoint", default=IOT_ENDPOINT)
    parser.add_argument("--cert", default=CERTIFICATE_PATH, type=Path)
    parser.add_argument("--key", default=PRIVATE_KEY_PATH, type=Path)
    parser.add_argument("--ca", default=ROOT_CA_PATH, type=Path)
    parser.add_argument("--device-id", default=DEVICE_ID)
    parser.add_argument("--port", type=int, default=MQTT_PORT, help="MQTT port")
    parser.add_argument("--web-port", type=int, default=WEB_PORT)
    args = parser.parse_args()
    for name in ("cert", "key", "ca"):
        if not getattr(args, name).is_file():
            parser.error(f"--{name}: file does not exist")
    if not 1 <= args.web_port <= 65535 or not 1 <= args.port <= 65535:
        parser.error("Ports must be between 1 and 65535")
    try:
        import paho.mqtt.publish  # noqa: F401
    except ImportError:
        parser.error("Install reader/requirements.txt with the same Python interpreter first")
    command = [sys.executable, "-X", "utf8", str(READER_PATH)]
    for name in ("endpoint", "cert", "key", "ca", "device_id", "port"):
        command.extend(["--" + name.replace("_", "-"), str(getattr(args, name))])
    handler = partial(ScanHandler, reader_command=command)
    with HTTPServer(("127.0.0.1", args.web_port), handler) as server:
        server.timeout = 30
        print(f"Mở http://127.0.0.1:{args.web_port} — Ctrl+C để dừng.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
