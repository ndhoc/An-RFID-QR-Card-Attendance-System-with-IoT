"""Offline HTTP checks: local scan validation and delegation, without AWS writes."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import threading
from functools import partial
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

import pytest


SPEC = importlib.util.spec_from_file_location(
    "local_reader_server", Path(__file__).resolve().parents[1] / "reader" / "local_server.py"
)
assert SPEC and SPEC.loader
local_reader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(local_reader)


@pytest.fixture
def local_server():
    handler = partial(local_reader.ScanHandler, reader_command=["python", "reader.py", "--key", "secret-path"])
    with HTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield server
        server.shutdown()
        thread.join(timeout=3)


def request(server, method="POST", path="/api/scan", payload=None, origin=True, host=None, reader=False):
    connection = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
    headers = {"Content-Type": "application/json"}
    if reader:
        headers["X-Local-Reader"] = "1"
    if origin:
        headers["Origin"] = f"http://127.0.0.1:{server.server_port}"
    if host:
        headers["Host"] = host
    connection.request(method, path, body=json.dumps(payload) if payload is not None else None, headers=headers)
    response = connection.getresponse()
    data = response.read()
    connection.close()
    return response.status, data


def test_live_cards_include_all_pages_and_refresh(local_server):
    with patch.object(local_reader.boto3, "Session") as session:
        scan = session.return_value.resource.return_value.Table.return_value.scan
        cursor = {"credentialKey": "z"}
        scan.side_effect = [
            {"Items": [dict(cursor, active=False)], "LastEvaluatedKey": cursor},
            {"Items": [{"credentialKey": "a", "qrCode": "nonstandard"}]},
            {"Items": []},
            local_reader.BotoCoreError(),
        ]
        assert request(local_server, "GET", "/api/cards")[0] == 403
        status, body = request(local_server, "GET", "/api/cards", reader=True)
        assert status == 200
        assert json.loads(body)["cards"] == [{"credentialKey": "a", "qrCode": "nonstandard"}, dict(cursor, active=False)]
        assert scan.call_args.kwargs["ExclusiveStartKey"] == cursor
        assert json.loads(request(local_server, "GET", "/api/cards", reader=True)[1]) == {"cards": []}
        assert request(local_server, "GET", "/api/cards", reader=True)[0] == 503


def test_run_without_arguments_uses_configured_paths_from_any_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(local_reader.sys, "argv", [str(local_reader.DIRECTORY / "local_server.py")])
    monkeypatch.delenv("AWS_SHARED_CREDENTIALS_FILE", raising=False)
    with patch.object(local_reader.Path, "is_file", return_value=True), patch.object(local_reader, "HTTPServer") as server:
        server.return_value.__enter__.return_value.serve_forever.side_effect = KeyboardInterrupt
        local_reader.main()
    address, handler = server.call_args.args
    assert address == ("127.0.0.1", local_reader.WEB_PORT)
    command = handler.keywords["reader_command"]
    for flag, expected in [("--endpoint", local_reader.IOT_ENDPOINT), ("--cert", local_reader.CERTIFICATE_PATH),
                           ("--key", local_reader.PRIVATE_KEY_PATH), ("--ca", local_reader.ROOT_CA_PATH)]:
        assert command[command.index(flag) + 1] == str(expected)
    assert local_reader.os.environ["AWS_SHARED_CREDENTIALS_FILE"] == str(local_reader.AWS_CREDENTIALS_PATH)
    assert local_reader.READER_PATH.is_absolute()


@pytest.mark.parametrize("kind,code", [("RFID", "RFID-12345678"), ("QR", "https://attendance.local/qr/emp-001")])
def test_scan_delegates_without_exposing_device_secrets(local_server, kind, code):
    event = {"eventId": "test-event", "credentialType": kind, "credentialId": code}
    output = subprocess.CompletedProcess([], 0, 'Published to attendance/scans (QoS 1):\n' + json.dumps(event), "")
    with patch.object(local_reader.subprocess, "run", return_value=output) as publish:
        status, body = request(local_server, payload={"credentialType": kind, "credentialId": code})
    assert status == 200
    assert json.loads(body) == {"status": "PUBLISHED", "event": event}
    assert publish.call_args.args[0][-4:] == ["--credential-type", kind, "--credential-id", code]
    assert b"secret-path" not in body


@pytest.mark.parametrize("payload", [[], {}, {"credentialType": "OTHER", "credentialId": "x"}, {"credentialType": "RFID", "credentialId": " "}])
def test_invalid_scan_never_publishes(local_server, payload):
    with patch.object(local_reader.subprocess, "run") as publish:
        status, _ = request(local_server, payload=payload)
    assert status == 400
    publish.assert_not_called()


def test_requires_local_origin_and_host(local_server):
    with patch.object(local_reader.subprocess, "run") as publish:
        assert request(local_server, payload={}, origin=False)[0] == 403
        assert request(local_server, payload={}, host="example.com")[0] == 403
    publish.assert_not_called()


def test_only_serves_ui_not_certificates(local_server):
    assert request(local_server, method="GET", path="/")[0] == 200
    assert request(local_server, method="GET", path="/certs/private.pem.key")[0] == 404
    assert request(local_server, method="GET", path="/../reader.py")[0] == 404


@pytest.mark.parametrize("timeout", [False, True])
def test_publish_errors_do_not_leak_secret_output_or_claim_success(local_server, timeout):
    kwargs = {"side_effect": subprocess.TimeoutExpired([], 20)} if timeout else {
        "return_value": subprocess.CompletedProcess([], 1, "", "secret-path private-key-value")
    }
    with patch.object(local_reader.subprocess, "run", **kwargs):
        status, body = request(local_server, payload={"credentialType": "RFID", "credentialId": "test"})
    assert status == (504 if timeout else 502)
    assert b"secret-path" not in body
    assert "status" not in json.loads(body)
