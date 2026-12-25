"""Offline checks for the W2-03 attendance handler."""

from __future__ import annotations

import importlib.util
import json
import logging
import unittest
from datetime import time
from pathlib import Path
from types import SimpleNamespace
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
        self.assertIsNone(attendance._shift_and_status(time(5, 59, 59)))
        self.assertEqual(attendance._shift_and_status(time(6, 0)), ("MORNING", "ON_TIME"))
        self.assertEqual(attendance._shift_and_status(time(7, 5)), ("MORNING", "ON_TIME"))
        self.assertEqual(attendance._shift_and_status(time(7, 5, 1)), ("MORNING", "LATE"))
        self.assertIsNone(attendance._shift_and_status(time(11)))
        self.assertIsNone(attendance._shift_and_status(time(11, 59, 59)))
        self.assertEqual(attendance._shift_and_status(time(12, 0)), ("AFTERNOON", "ON_TIME"))
        self.assertEqual(attendance._shift_and_status(time(13, 5)), ("AFTERNOON", "ON_TIME"))
        self.assertEqual(attendance._shift_and_status(time(13, 5, 1)), ("AFTERNOON", "LATE"))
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

    def test_holiday_skips_record_and_sns(self):
        with patch.dict(
            attendance.os.environ,
            {"HOLIDAY_DATES": "2026-12-25, 2027-01-01", "LATE_ALERT_TOPIC_ARN": ""},
        ):
            on_time_holiday = attendance.lambda_handler(
                event(eventId="holiday-1", scannedAt="2026-12-25T00:05:00Z"), None
            )
            self.assertEqual(on_time_holiday["status"], "HOLIDAY")
            self.assertEqual(on_time_holiday["date"], "2026-12-25")

            late_holiday = attendance.lambda_handler(
                event(eventId="holiday-2", scannedAt="2026-12-25T06:10:00Z"), None
            )
            self.assertEqual(late_holiday["status"], "HOLIDAY")
            self.assertEqual(late_holiday["shift"], "AFTERNOON")

            outside_holiday = attendance.lambda_handler(
                event(eventId="holiday-3", scannedAt="2026-12-25T04:00:00Z"), None
            )
            self.assertEqual(outside_holiday["status"], "OUTSIDE_SHIFT")

            self.assertEqual(self.db.records.items, {})
            self.assertEqual(self.sns_messages, [])

            normal_day = attendance.lambda_handler(
                event(eventId="normal-1", scannedAt="2026-12-26T00:05:00Z"), None
            )
            self.assertEqual(normal_day["status"], "ON_TIME")
            self.assertEqual(len(self.db.records.items), 1)

    def test_utc_plus_7_day_and_month_rollover(self):
        day_rollover = attendance.lambda_handler(
            event(eventId="rollover-day", scannedAt="2026-12-15T23:00:00Z"), None
        )
        self.assertEqual(day_rollover["status"], "ON_TIME")
        self.assertEqual(day_rollover["monthKey"], "2026-12")
        self.assertEqual(day_rollover["recordKey"], "emp-001#2026-12-16#MORNING")
        self.assertEqual(day_rollover["checkIn"], "2026-12-16T06:00:00+07:00")

        month_rollover = attendance.lambda_handler(
            event(eventId="rollover-month", scannedAt="2026-12-31T23:05:00Z"), None
        )
        self.assertEqual(month_rollover["status"], "ON_TIME")
        self.assertEqual(month_rollover["monthKey"], "2027-01")
        self.assertEqual(month_rollover["recordKey"], "emp-001#2027-01-01#MORNING")
        self.assertEqual(month_rollover["checkIn"], "2027-01-01T06:05:00+07:00")

    def test_duplicate_scan_after_5_seconds(self):
        first = attendance.lambda_handler(
            event(eventId="dup-1", scannedAt="2026-12-15T00:05:00Z"), None
        )
        self.assertEqual(first["status"], "ON_TIME")

        second = attendance.lambda_handler(
            event(eventId="dup-2", scannedAt="2026-12-15T00:05:05Z"), None
        )
        self.assertEqual(second["status"], "DUPLICATE")
        self.assertEqual(second["recordKey"], "emp-001#2026-12-15#MORNING")
        self.assertEqual(len(self.db.records.items), 1)
        self.assertEqual(self.sns_messages, [])

    def test_unknown_rfid_and_qr_notify_without_writing_attendance(self):
        self.db.credentials.items = []
        for kind in ("RFID", "QR"):
            with self.subTest(credential_type=kind):
                payload = event(
                    eventId=f"unknown-{kind}", credentialType=kind,
                    credentialId=f"not-found-{kind}", scannedAt="2026-12-15T06:10:00Z",
                )
                with patch.object(self.db.records, "put_item") as put_item:
                    result = attendance.lambda_handler(payload, None)
                put_item.assert_not_called()
                self.assertEqual(result["status"], "UNKNOWN_CREDENTIAL")
                self.assertEqual(result["notificationMessageId"], "message-1")
                alert = self.sns_messages[-1]
                self.assertEqual(alert["TopicArn"], "arn:aws:sns:us-east-1:123456789012:late")
                self.assertEqual(alert["Subject"], "Cảnh báo quét thẻ lỗi")
                for value in ["Mã thẻ không tồn tại", "UNKNOWN_CREDENTIAL", kind,
                              payload["deviceId"], payload["eventId"], "2026-12-15T13:10:00+07:00"]:
                    self.assertIn(value, alert["Message"])
                self.assertNotIn(payload["credentialId"], alert["Message"])
        self.assertEqual(len(self.sns_messages), 2)
        self.assertEqual(self.db.records.items, {})

    def test_inactive_rfid_and_qr_notify_without_writing_attendance(self):
        self.db.credentials.items = [{"credentialKey": "emp-005", "active": False}]
        for kind in ("RFID", "QR"):
            with self.subTest(credential_type=kind):
                with patch.object(self.db.records, "put_item") as put_item:
                    result = attendance.lambda_handler(event(credentialType=kind), None)
                put_item.assert_not_called()
                self.assertEqual(result["status"], "INACTIVE_CREDENTIAL")
                self.assertEqual(result["notificationMessageId"], "message-1")
                alert = self.sns_messages[-1]
                self.assertIn("Thẻ đã bị vô hiệu hóa", alert["Message"])
                self.assertIn("INACTIVE_CREDENTIAL", alert["Message"])
                self.assertIn(f"Loại thẻ: {kind}", alert["Message"])
                self.assertIn("2026-12-15T07:05:00+07:00", alert["Message"])
        self.assertEqual(len(self.sns_messages), 2)
        self.assertEqual(self.db.records.items, {})

    def test_invalid_outside_and_ambiguous_do_not_send_credential_alerts(self):
        self.db.credentials.items = [{"credentialKey": "emp-001"}, {"credentialKey": "emp-002"}]
        for payload, expected in [
            (None, "INVALID_PAYLOAD"),
            (event(scannedAt="2026-12-15T13:00:00Z"), "OUTSIDE_SHIFT"),
            (event(), "AMBIGUOUS_CREDENTIAL"),
        ]:
            with self.subTest(status=expected):
                self.assertEqual(attendance.lambda_handler(payload, None)["status"], expected)
        self.assertEqual(self.sns_messages, [])
        self.assertEqual(self.db.records.items, {})

    def test_credential_alerts_require_topic_and_never_write_on_configuration_error(self):
        for credentials in ([], [{"credentialKey": "emp-005", "active": False}]):
            with self.subTest(credentials=credentials):
                self.db.credentials.items = credentials
                with patch.dict(attendance.os.environ, {"LATE_ALERT_TOPIC_ARN": ""}):
                    with self.assertRaisesRegex(RuntimeError, "LATE_ALERT_TOPIC_ARN"):
                        attendance.lambda_handler(event(), None)
        self.assertEqual(self.sns_messages, [])
        self.assertEqual(self.db.records.items, {})

    def test_credential_alert_publish_failure_is_logged_and_never_writes(self):
        failure = ClientError(
            {"Error": {"Code": "AccessDenied", "Message": "not allowed"}}, "Publish"
        )
        for credentials in ([], [{"credentialKey": "emp-005", "active": False}]):
            with self.subTest(credentials=credentials):
                self.db.credentials.items = credentials
                with patch.object(self.sns, "publish", side_effect=failure):
                    with self.assertLogs(attendance.LOGGER, level="INFO") as captured:
                        with self.assertRaises(ClientError) as raised:
                            attendance.lambda_handler(event(), None)
                self.assertIs(raised.exception, failure)
                outcome = json.loads(captured.records[-1].getMessage())
                self.assertEqual(outcome["status"], "ERROR")
                self.assertEqual(outcome["errorCode"], "AccessDenied")
                self.assertEqual(outcome["operation"], "Publish")
        self.assertEqual(self.db.records.items, {})

    def test_logs_success_with_correlation_ids_without_raw_credential(self):
        context = SimpleNamespace(aws_request_id="request-123")
        with self.assertLogs(attendance.LOGGER, level="INFO") as captured:
            result = attendance.lambda_handler(event(), context)
        start, outcome = [json.loads(record.getMessage()) for record in captured.records]
        self.assertEqual(start, {
            "eventId": "test-event-1", "deviceId": "rfid-qr-attendance-reader-01",
            "requestId": "request-123", "status": "PROCESSING",
        })
        self.assertEqual(outcome["eventId"], start["eventId"])
        self.assertEqual(outcome["deviceId"], start["deviceId"])
        self.assertEqual(outcome["requestId"], "request-123")
        self.assertEqual(outcome["status"], "ON_TIME")
        self.assertEqual(outcome["recordKey"], result["recordKey"])
        self.assertEqual(captured.records[-1].levelno, logging.INFO)
        self.assertNotIn("credentialId", json.dumps([start, outcome]))
        self.assertNotIn("RFID-12345678", json.dumps([start, outcome]))

    def test_logs_late_notification_and_duplicate_outcomes(self):
        late = event(scannedAt="2026-12-15T00:06:00Z")
        with self.assertLogs(attendance.LOGGER, level="INFO") as captured:
            attendance.lambda_handler(late, None)
            attendance.lambda_handler({**late, "eventId": "duplicate-event"}, None)
        outcomes = [json.loads(record.getMessage()) for record in captured.records][1::2]
        self.assertEqual(outcomes[0]["status"], "LATE")
        self.assertEqual(outcomes[0]["notificationMessageId"], "message-1")
        self.assertEqual(outcomes[1]["status"], "DUPLICATE")
        self.assertEqual(outcomes[1]["eventId"], "duplicate-event")
        self.assertEqual(outcomes[1]["recordKey"], outcomes[0]["recordKey"])
        self.assertEqual(len(self.sns_messages), 1)

    def test_logs_each_rejected_scan_with_reason(self):
        cases = [
            (event(scannedAt="invalid"), [], "INVALID_PAYLOAD"),
            (event(scannedAt="2026-12-15T04:00:00Z"), [], "OUTSIDE_SHIFT"),
            (event(), [], "UNKNOWN_CREDENTIAL"),
            (event(), [{"credentialKey": "emp-005", "active": False}], "INACTIVE_CREDENTIAL"),
            (event(), [{"credentialKey": "emp-001"}, {"credentialKey": "emp-002"}], "AMBIGUOUS_CREDENTIAL"),
        ]
        for payload, credentials, expected_status in cases:
            with self.subTest(status=expected_status):
                self.db.credentials.items = credentials
                with self.assertLogs(attendance.LOGGER, level="INFO") as captured:
                    result = attendance.lambda_handler(payload, None)
                outcome = json.loads(captured.records[-1].getMessage())
                self.assertEqual(outcome["status"], expected_status)
                self.assertEqual(outcome["message"], result["message"])
                self.assertEqual(outcome["eventId"], payload["eventId"])
                self.assertEqual(outcome["deviceId"], payload["deviceId"])
                self.assertEqual(captured.records[-1].levelno, logging.WARNING)
                self.assertEqual(len(self.db.records.items), 0)

    def test_logs_malformed_event_without_hiding_validation_result(self):
        for payload in (None, [], {"eventId": {}, "deviceId": 123}):
            with self.subTest(payload=payload):
                with self.assertLogs(attendance.LOGGER, level="INFO") as captured:
                    result = attendance.lambda_handler(payload, None)
                outcome = json.loads(captured.records[-1].getMessage())
                self.assertEqual(result["status"], "INVALID_PAYLOAD")
                self.assertIsNone(outcome["eventId"])
                self.assertIsNone(outcome["deviceId"])

    def test_logs_missing_topic_error_with_traceback_and_reraises(self):
        with patch.dict(attendance.os.environ, {"LATE_ALERT_TOPIC_ARN": ""}):
            with self.assertLogs(attendance.LOGGER, level="INFO") as captured:
                with self.assertRaisesRegex(RuntimeError, "LATE_ALERT_TOPIC_ARN"):
                    attendance.lambda_handler(event(scannedAt="2026-12-15T00:06:00Z"), None)
        error = captured.records[-1]
        outcome = json.loads(error.getMessage())
        self.assertEqual(outcome["status"], "ERROR")
        self.assertEqual(outcome["errorType"], "RuntimeError")
        self.assertEqual(outcome["eventId"], "test-event-1")
        self.assertEqual(error.levelno, logging.ERROR)
        self.assertIsNotNone(error.exc_info)
        self.assertEqual(len(self.db.records.items), 0)

    def test_logs_aws_error_code_and_operation_preserving_exception(self):
        failure = ClientError(
            {"Error": {"Code": "AccessDenied", "Message": "not allowed"}}, "Publish"
        )
        with patch.object(attendance, "_publish_late_notification", side_effect=failure):
            with self.assertLogs(attendance.LOGGER, level="INFO") as captured:
                with self.assertRaises(ClientError) as raised:
                    attendance.lambda_handler(event(scannedAt="2026-12-15T00:06:00Z"), None)
        self.assertIs(raised.exception, failure)
        outcome = json.loads(captured.records[-1].getMessage())
        self.assertEqual(outcome["status"], "ERROR")
        self.assertEqual(outcome["errorCode"], "AccessDenied")
        self.assertEqual(outcome["operation"], "Publish")
        self.assertEqual(outcome["deviceId"], "rfid-qr-attendance-reader-01")
        self.assertIsNotNone(captured.records[-1].exc_info)
        self.assertEqual(len(self.db.records.items), 1)


if __name__ == "__main__":
    unittest.main()
