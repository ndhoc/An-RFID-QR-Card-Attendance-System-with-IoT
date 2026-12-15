"""Publish one simulated RFID or QR scan to AWS IoT Core."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


TOPIC = "attendance/scans"
DEFAULT_DEVICE_ID = "rfid-qr-attendance-reader-01"


def build_event(device_id: str, credential_type: str, credential_id: str) -> dict[str, str]:
    return {
        "eventId": str(uuid4()),
        "deviceId": device_id,
        "credentialType": credential_type,
        "credentialId": credential_id,
        "scannedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send a simulated attendance scan to AWS IoT Core")
    parser.add_argument("--endpoint", required=True, help="AWS IoT Data-ATS endpoint hostname")
    parser.add_argument("--port", type=int, default=8883, help="MQTT over TLS port (default: 8883)")
    parser.add_argument("--cert", required=True, type=Path, help="Device certificate PEM file")
    parser.add_argument("--key", required=True, type=Path, help="Device private key PEM file")
    parser.add_argument("--ca", required=True, type=Path, help="Amazon Root CA 1 PEM file")
    parser.add_argument("--device-id", default=DEFAULT_DEVICE_ID, help="Thing name and MQTT client ID")
    parser.add_argument("--credential-type", required=True, type=str.upper, choices=("RFID", "QR"))
    parser.add_argument("--credential-id", required=True, help="RFID card ID or QR code value")
    args = parser.parse_args()

    for label in ("cert", "key", "ca"):
        path = getattr(args, label)
        if not path.is_file():
            parser.error(f"--{label} file does not exist: {path}")
    if not args.credential_id.strip():
        parser.error("--credential-id must not be empty")
    return args


def main() -> None:
    args = parse_args()
    try:
        from paho.mqtt import publish
    except ImportError as exc:
        raise SystemExit("Install the reader dependency: uv pip install --python .venv/Scripts/python.exe -r reader/requirements.txt") from exc

    event = build_event(args.device_id, args.credential_type, args.credential_id.strip())
    publish.single(
        topic=TOPIC,
        payload=json.dumps(event, ensure_ascii=False),
        qos=1,
        hostname=args.endpoint,
        port=args.port,
        client_id=args.device_id,
        tls={
            "ca_certs": str(args.ca),
            "certfile": str(args.cert),
            "keyfile": str(args.key),
        },
    )

    print(f"Published to {TOPIC} (QoS 1):")
    print(json.dumps(event, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
