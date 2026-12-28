"""Issue #22: explicit MQTT regression with simulated scannedAt on the TV1 Lab.

Default is a read-only preflight. --execute publishes events, creates test records,
and may send SNS alerts. It never changes Lambda configuration or deletes records.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import time
import urllib.request
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config
from paho.mqtt import client as mqtt

ROOT = Path(__file__).resolve().parents[1]
FUNCTION = "rfid-qr-attendance-processor"
VN = timezone(timedelta(hours=7))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/evidence/week-4/tv1-w4-01-regression.json")
    args = parser.parse_args()
    os.environ.setdefault("AWS_SHARED_CREDENTIALS_FILE", str(ROOT / ".aws/credentials"))
    session = boto3.Session(profile_name="default", region_name="us-east-1")
    assert session.client("sts").get_caller_identity()["Account"] == "511321204334", "Wrong Lab account"
    cfg = Config(connect_timeout=5, read_timeout=10, retries={"total_max_attempts": 2})
    lam = session.client("lambda", config=cfg)
    fn = lam.get_function(FunctionName=FUNCTION)
    with urllib.request.urlopen(fn["Code"]["Location"], timeout=20) as response:
        with zipfile.ZipFile(io.BytesIO(response.read())) as archive:
            deployed = archive.read("attendance.py")
    local = (ROOT / "lambda/attendance.py").read_bytes()
    assert deployed.decode().replace("\r\n", "\n") == local.decode().replace("\r\n", "\n"), "Deployed attendance.py differs from local source"
    env = fn["Configuration"]["Environment"]["Variables"]
    assert "2027-01-01" in env.get("HOLIDAY_DATES", "").split(","), "Expected holiday not configured"
    db = session.resource("dynamodb", config=cfg)
    records = db.Table(env.get("RECORDS_TABLE", "AttendanceRecords"))
    credentials = db.Table(env.get("CREDENTIAL_TABLE", "AttendanceCredentials"))
    employee = credentials.get_item(Key={"credentialKey": "emp-004"}, ConsistentRead=True)["Item"]
    assert employee["active"] is True
    sns = session.client("sns", config=cfg)
    topic = env["LATE_ALERT_TOPIC_ARN"]
    confirmed = sum(x["Protocol"] == "email" and x["SubscriptionArn"] != "PendingConfirmation"
                    for p in sns.get_paginator("list_subscriptions_by_topic").paginate(TopicArn=topic)
                    for x in p["Subscriptions"])
    assert confirmed
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prefix = "w4-22-simulated-" + stamp + "-"
    cases = []

    def case(name, local_time, expected, kind="RFID", omit=None):
        at = datetime.fromisoformat(local_time).replace(tzinfo=VN)
        event = dict(eventId=prefix + name, deviceId="rfid-qr-attendance-reader-01",
                     credentialType=kind, credentialId=employee["cardId" if kind == "RFID" else "qrCode"],
                     scannedAt=at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"))
        if omit:
            del event[omit]
        shift = "MORNING" if at.hour < 12 else "AFTERNOON"
        key = {"monthKey": at.strftime("%Y-%m"), "recordKey": f"emp-004#{at.date()}#{shift}"}
        cases.append(dict(name=name, timeMode="SIMULATED", transport="MQTT to IoT Core", payload=event,
                          localTime=at.isoformat(), expected=expected, key=key))

    case("before-morning", "2027-01-20T05:59:59", "OUTSIDE_SHIFT")
    case("morning-start", "2027-01-20T06:00:00", "ON_TIME")
    case("duplicate-five-seconds", "2027-01-20T06:00:05", "DUPLICATE", "QR")
    case("morning-cutoff", "2027-01-21T07:05:00", "ON_TIME", "QR")
    case("morning-cutoff-plus-second", "2027-01-22T07:05:01", "LATE")
    case("morning-late", "2027-01-23T07:06:00", "LATE", "QR")
    case("morning-end", "2027-01-20T11:00:00", "OUTSIDE_SHIFT")
    case("before-afternoon", "2027-01-20T11:59:59", "OUTSIDE_SHIFT")
    case("afternoon-start", "2027-01-20T12:00:00", "ON_TIME", "QR")
    case("afternoon-cutoff", "2027-01-21T13:05:00", "ON_TIME")
    case("afternoon-cutoff-plus-second", "2027-01-22T13:05:01", "LATE", "QR")
    case("afternoon-late", "2027-01-23T13:06:00", "LATE")
    case("afternoon-end", "2027-01-20T17:00:00", "OUTSIDE_SHIFT")
    case("missing-field", "2027-01-24T07:00:00", "INVALID_PAYLOAD", omit="credentialId")
    case("holiday-on-time", "2027-01-01T07:00:00", "HOLIDAY")
    case("holiday-late", "2027-01-01T13:06:00", "HOLIDAY", "QR")
    case("year-rollover", "2027-01-01T06:05:00", "HOLIDAY")
    case("month-rollover", "2027-03-01T06:05:00", "ON_TIME", "QR")

    def item(key):
        return records.get_item(Key=key, ConsistentRead=True).get("Item")

    keys = {tuple(c["key"].values()): c["key"] for c in cases}
    before = [dict(key=k, item=item(k)) for k in keys.values()]
    assert all(x["item"] is None for x in before), "Existing records: choose fresh test dates before execution"
    report = dict(issue=22, commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  account="511321204334", region="us-east-1", startedAt=datetime.now(timezone.utc).isoformat(),
                  sourceSha256=hashlib.sha256(local).hexdigest(), lambdaCodeSha256=fn["Configuration"]["CodeSha256"],
                  sourceComparison="equal after CRLF/LF normalization",
                  holidayDates=env["HOLIDAY_DATES"], confirmedEmailSubscriptions=confirmed,
                  timeMode="SIMULATED scannedAt; actual AWS ingestion time saved in logs", cases=cases, before=before)
    print(f"Preflight OK: {len(cases)} cases, emp-004, empty target keys, {confirmed} confirmed email subscription(s)", flush=True)
    if not args.execute:
        return
    assert not args.output.exists(), "Do not overwrite evidence of a previous run"
    args.output.parent.mkdir(parents=True, exist_ok=True)

    def save():
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf8")

    save()
    endpoint = session.client("iot").describe_endpoint(endpointType="iot:Data-ATS")["endpointAddress"]
    certs = ROOT / "reader/certs"
    cert = list(certs.glob("*-certificate.pem.crt"))
    private = list(certs.glob("*-private.pem.key"))
    assert len(cert) == len(private) == 1
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="rfid-qr-attendance-reader-01")
    client.tls_set(ca_certs=str(certs / "AmazonRootCA1.pem"), certfile=str(cert[0]), keyfile=str(private[0]))
    log_client = session.client("logs", config=cfg)
    start_ms = int(time.time() * 1000) - 1000
    try:
        client.connect(endpoint, 8883, 30)
        client.loop_start()
        for c in cases:
            sent = client.publish("attendance/scans", json.dumps(c["payload"]), qos=1)
            sent.wait_for_publish(timeout=10)
            assert sent.is_published(), "MQTT publish not acknowledged"
            c["publishedAt"] = datetime.now(timezone.utc).isoformat()
            # Await Lambda outcome to avoid reordering duplicate vs original across invokes.
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                events = log_client.filter_log_events(logGroupName=f"/aws/lambda/{FUNCTION}", startTime=start_ms,
                    filterPattern='"' + c["payload"]["eventId"] + '"')["events"]
                outcomes = []
                for e in events:
                    message = e["message"]
                    if "{" in message:
                        data = json.loads(message[message.index("{"):])
                        if data.get("status") not in (None, "PROCESSING"):
                            outcomes.append(dict(data, logTimestamp=e["timestamp"]))
                if outcomes:
                    break
                time.sleep(2)
            assert outcomes, "No Lambda outcome within 45 seconds"
            c["outcomes"] = outcomes
            c["actual"] = outcomes[-1]["status"]
            c["recordAfter"] = item(c["key"])
            expected_record = next((x for x in cases if x["key"] == c["key"] and x["expected"] in ("ON_TIME", "LATE") and x.get("actual")), None)
            record = c["recordAfter"]
            record_ok = record is None if expected_record is None else (
                record is not None and record["eventId"] == expected_record["payload"]["eventId"]
                and record["checkIn"] == expected_record["localTime"]
                and record["status"] == expected_record["expected"]
                and record["credentialType"] == expected_record["payload"]["credentialType"])
            sns_ok = all(bool(x.get("notificationMessageId")) == (c["expected"] == "LATE") for x in outcomes)
            c["pass"] = c["actual"] == c["expected"] and record_ok and sns_ok
            save()
            print(c["name"], c["actual"], "PASS" if c["pass"] else "FAIL", flush=True)
    finally:
        client.disconnect()
        client.loop_stop()
        report["finishedAt"] = datetime.now(timezone.utc).isoformat()
        report["after"] = [dict(key=k, item=item(k)) for k in keys.values()]
        save()
    assert all(c.get("pass") for c in cases), "Regression failed; inspect evidence"
    print(f"PASS {len(cases)}/{len(cases)}", flush=True)


if __name__ == "__main__":
    main()
