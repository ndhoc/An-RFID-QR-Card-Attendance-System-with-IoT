"""Offline regression checks for dashboard uploads and CSV preview CORS."""

import importlib.util
import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber


ROOT = Path(__file__).resolve().parents[1]
BUCKET = "attendance-test-reports"
ENDPOINT = "https://example.execute-api.us-east-1.amazonaws.com"
RULE = {
    "ID": "attendance-dashboard-csv-preview",
    "AllowedOrigins": [ENDPOINT],
    "AllowedMethods": ["GET"],
}


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "lambda" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


deployment = load_module("setup_admin_api_monthly_report")


@pytest.fixture
def s3():
    # Explicit dummy credentials keep these checks independent of Learner Lab.
    return boto3.client(
        "s3", region_name="us-east-1",
        aws_access_key_id="testing", aws_secret_access_key="testing",
    )


def test_uploaded_dashboard_can_be_read_by_admin_handler(tmp_path):
    html = b"<!doctype html><title>Attendance</title>"
    html_path = tmp_path / "index.html"
    html_path.write_bytes(html)
    objects = {}
    client = MagicMock()
    client.put_object.side_effect = lambda **kw: objects.update({kw["Key"]: kw["Body"]})
    client.get_object.side_effect = lambda **kw: {"Body": io.BytesIO(objects[kw["Key"]])}

    uri = deployment.upload_admin_html(client, BUCKET, html_path)
    with patch("boto3.resource"), patch("boto3.client", return_value=client):
        admin = load_module("admin_api")
    admin.REPORT_BUCKET = BUCKET
    response = admin.lambda_handler({"httpMethod": "GET", "path": "/admin"}, None)

    assert uri == f"s3://{BUCKET}/admin/index.html"
    assert response["statusCode"] == 200
    assert response["body"] == html.decode()
    client.get_object.assert_called_once_with(Bucket=BUCKET, Key="admin/index.html")


def test_cors_is_created_for_a_bucket_without_configuration(s3):
    with Stubber(s3) as stub:
        stub.add_client_error(
            "get_bucket_cors", service_error_code="NoSuchCORSConfiguration",
            http_status_code=404, expected_params={"Bucket": BUCKET},
        )
        stub.add_response("put_bucket_cors", {}, {
            "Bucket": BUCKET, "CORSConfiguration": {"CORSRules": [RULE]},
        })
        deployment.ensure_report_bucket_cors(s3, BUCKET, ENDPOINT + "/")
        stub.assert_no_pending_responses()


def test_cors_preserves_other_rules_and_is_idempotent(s3):
    unrelated = {
        "ID": "other-app", "AllowedOrigins": ["https://other.example"],
        "AllowedMethods": ["PUT"], "AllowedHeaders": ["content-type"],
    }
    old_rule = {**RULE, "AllowedOrigins": ["https://old.example"]}
    updated = [unrelated, RULE]
    with Stubber(s3) as stub:
        stub.add_response("get_bucket_cors", {"CORSRules": [unrelated, old_rule]}, {"Bucket": BUCKET})
        stub.add_response("put_bucket_cors", {}, {
            "Bucket": BUCKET, "CORSConfiguration": {"CORSRules": updated},
        })
        stub.add_response("get_bucket_cors", {"CORSRules": updated}, {"Bucket": BUCKET})
        deployment.ensure_report_bucket_cors(s3, BUCKET, ENDPOINT)
        deployment.ensure_report_bucket_cors(s3, BUCKET, ENDPOINT)
        stub.assert_no_pending_responses()


def test_cors_does_not_overwrite_configuration_when_read_is_denied(s3):
    with Stubber(s3) as stub:
        stub.add_client_error(
            "get_bucket_cors", service_error_code="AccessDenied",
            http_status_code=403, expected_params={"Bucket": BUCKET},
        )
        with pytest.raises(ClientError, match="AccessDenied"):
            deployment.ensure_report_bucket_cors(s3, BUCKET, ENDPOINT)
        stub.assert_no_pending_responses()


def test_deployment_configures_cors_using_the_resolved_api_endpoint(monkeypatch):
    clients = {name: MagicMock() for name in ["sts", "iam", "s3", "lambda", "apigatewayv2"]}
    clients["sts"].get_caller_identity.return_value = {"Account": "123456789012"}
    monkeypatch.setattr("sys.argv", ["setup", "--bucket", BUCKET])
    monkeypatch.setattr(deployment.boto3, "client", lambda name, **kw: clients[name])
    monkeypatch.setattr(deployment, "get_lab_role_arn", MagicMock(return_value="role"))
    monkeypatch.setattr(deployment, "upload_admin_html", MagicMock(return_value="s3://test/admin/index.html"))
    monkeypatch.setattr(deployment, "build_zip_bytes", MagicMock(return_value=b"zip"))
    monkeypatch.setattr(deployment, "ensure_lambda_function", MagicMock(return_value=("updated", "lambda-arn")))
    monkeypatch.setattr(deployment, "ensure_http_api", MagicMock(return_value=("reused", "api-id", ENDPOINT)))
    monkeypatch.setattr(deployment, "ensure_api_invoke_permission", MagicMock(return_value="reused"))
    configure_cors = MagicMock()
    monkeypatch.setattr(deployment, "ensure_report_bucket_cors", configure_cors)

    deployment.main()

    configure_cors.assert_called_once_with(clients["s3"], BUCKET, ENDPOINT)
