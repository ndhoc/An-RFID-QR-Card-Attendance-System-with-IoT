"""Offline checks for the W2-03 attendance handler."""

from __future__ import annotations

import importlib.util
import unittest
from datetime import time
from pathlib import Path
from unittest.mock import patch

from botocore.exceptions import ClientError


MODULE_PATH = Path(__file__).resolve().parents[1] / "lambda" / "attendance.py"
SPEC = importlib.util.spec_from_file_location("attendance", MODULE_PATH)
assert SPEC and SPEC.loader
attendance = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(attendance)


class CredentialTable:
    def __init__(self, items: list[dict]):
        self.items = items

    def scan(self, **kwargs):
        assert kwargs["ConsistentRead"] is True
        return {"Items": self.items}


class RecordsTable:
    def __init__(self):
        self.items: dict[tuple[str, str], dict] = {}

    def put_item(self, *, Item, ConditionExpression):
        assert ConditionExpression == "attribute_not_exists(monthKey)"
        key = (Item["monthKey"], Item["recordKey"])
        if key in self.items:
            raise ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "duplicate"}},
                "PutItem",
            )
        self.items[key] = Item


class FakeDynamoDB:
    def __init__(self, credential_items: list[dict]):
        self.credentials = CredentialTable(credential_items)
        self.records = RecordsTable()

    def Table(self, name):
        if name == "AttendanceCredentials":
            return self.credentials
        if name == "AttendanceRecords":
            return self.records
        raise AssertionError(name)


def event(**changes):
    payload = {
        "eventId": "test-event-1",
        "deviceId": "rfid-qr-attendance-reader-01",
        "credentialType": "RFID",
        "credentialId": "RFID-12345678",
        "scannedAt": "2026-12-15T00:05:00Z",
    }
    payload.update(changes)
    return payload


class AttendanceTests(unittest.TestCase):
    def setUp(self):
        self.db = FakeDynamoDB([{"credentialKey": "emp-001", "active": True}])
        self.sns_messages = []
        self.sns = type("FakeSNS", (), {"publish": lambda _, **kwargs: self._publish(**kwargs)})()
        self.patcher = patch.object(attendance.boto3, "resource", return_value=self.db)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        client_patcher = patch.object(attendance.boto3, "client", return_value=self.sns)
        client_patcher.start()
        self.addCleanup(client_patcher.stop)
        env_patcher = patch.dict(attendance.os.environ, {"LATE_ALERT_TOPIC_ARN": "arn:aws:sns:us-east-1:123456789012:late"})
        env_patcher.start()
        self.addCleanup(env_patcher.stop)

    def _publish(self, **kwargs):
        self.sns_messages.append(kwargs)
        return {"MessageId": "message-1"}

    def test_shift_boundaries(self):
        self.assertEqual(attendance._shift_and_status(time(7, 5)), ("MORNING", "ON_TIME"))
        self.assertEqual(attendance._shift_and_status(time(7, 5, 1)), ("MORNING", "LATE"))
        self.assertEqual(attendance._shift_and_status(time(13, 5)), ("AFTERNOON", "ON_TIME"))
        self.assertEqual(attendance._shift_and_status(time(13, 5, 1)), ("AFTERNOON", "LATE"))
        self.assertIsNone(attendance._shift_and_status(time(11)))
        self.assertIsNone(attendance._shift_and_status(time(17)))

    def test_on_time_and_duplicate_share_one_record(self):
        result = attendance.lambda_handler(event(), None)
        self.assertEqual(result["status"], "ON_TIME")
        self.assertEqual(result["recordKey"], "emp-001#2026-12-15#MORNING")
        duplicate = attendance.lambda_handler(event(eventId="test-event-2", scannedAt="2026-12-15T00:10:00Z"), None)
        self.assertEqual(duplicate["status"], "DUPLICATE")
        self.assertEqual(len(self.db.records.items), 1)
        self.assertEqual(self.sns_messages, [])

    def test_late_qr_uses_afternoon_key(self):
        result = attendance.lambda_handler(
            event(
                credentialType="QR",
                credentialId="https://attendance.local/qr/emp-001",
                scannedAt="2026-12-15T06:06:00Z",
            ),
            None,
        )
        self.assertEqual(result["status"], "LATE")
        self.assertEqual(result["recordKey"], "emp-001#2026-12-15#AFTERNOON")
        record = next(iter(self.db.records.items.values()))
        self.assertEqual(record["checkIn"], "2026-12-15T13:06:00+07:00")
        self.assertEqual(result["notificationMessageId"], "message-1")
        self.assertEqual(self.sns_messages[0]["Subject"], "Thông báo chấm công đi muộn")
        self.assertIn("Ca làm: Ca chiều", self.sns_messages[0]["Message"])
        self.assertIn(f"Mã bản ghi: {result['recordKey']}", self.sns_messages[0]["Message"])
        self.assertEqual(attendance.lambda_handler(event(credentialType="QR", credentialId="https://attendance.local/qr/emp-001", scannedAt="2026-12-15T06:07:00Z"), None)["status"], "DUPLICATE")
        self.assertEqual(len(self.sns_messages), 1)

    def test_late_requires_topic_before_writing(self):
        with patch.dict(attendance.os.environ, {"LATE_ALERT_TOPIC_ARN": ""}):
            with self.assertRaisesRegex(RuntimeError, "LATE_ALERT_TOPIC_ARN"):
                attendance.lambda_handler(event(scannedAt="2026-12-15T00:06:00Z"), None)
        self.assertEqual(self.db.records.items, {})

    def test_invalid_unknown_and_outside_shift_do_not_write(self):
        missing = event()
        del missing["credentialId"]
        self.assertEqual(attendance.lambda_handler(missing, None)["status"], "INVALID_PAYLOAD")
        self.assertEqual(attendance.lambda_handler(event(scannedAt="2026-12-15T04:00:00Z"), None)["status"], "OUTSIDE_SHIFT")
        self.db.credentials.items = []
        self.assertEqual(attendance.lambda_handler(event(), None)["status"], "UNKNOWN_CREDENTIAL")
        self.assertEqual(len(self.db.records.items), 0)

    def test_inactive_credential_does_not_write(self):
        self.db.credentials.items = [{"credentialKey": "emp-005", "active": False}]
        self.assertEqual(attendance.lambda_handler(event(), None)["status"], "INACTIVE_CREDENTIAL")
        self.assertEqual(len(self.db.records.items), 0)


if __name__ == "__main__":
    unittest.main()
