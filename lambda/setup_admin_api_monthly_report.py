"""Package and deploy admin_api, monthly_report, admin/index.html, and HTTP API Gateway (W3-02)."""

from __future__ import annotations

import argparse
import io
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

ROOT_DIR = Path(__file__).resolve().parents[1]
ADMIN_HTML_PATH = ROOT_DIR / "admin" / "index.html"
ADMIN_API_PATH = ROOT_DIR / "lambda" / "admin_api.py"
MONTHLY_REPORT_PATH = ROOT_DIR / "lambda" / "monthly_report.py"

REQUIRED_TAGS = {
    "Project": "RFID-QR-Attendance",
    "Owner": "cloud-attendance-team",
}

ROUTES = (
    "GET /admin",
    "GET /attendance",
    "POST /reports/monthly",
)
ROUTE_SCOPES = {
    "GET /attendance": "attendance-api/attendance.read",
    "POST /reports/monthly": "attendance-api/reports.write",
}
PROTECTED_ROUTES = frozenset(ROUTE_SCOPES)
CORS_ALLOW_ORIGINS = ["*"]
CORS_ALLOW_METHODS = ["GET", "POST", "OPTIONS"]
CORS_ALLOW_HEADERS = ["Content-Type", "Authorization"]


def build_zip_bytes(source_file: Path, archive_name: str) -> bytes:
    """Package a single Python module into an in-memory ZIP archive for AWS Lambda."""
    if not source_file.is_file():
        raise FileNotFoundError(f"Khong tim thay file nguon: {source_file}")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(source_file, arcname=archive_name)
    return buf.getvalue()


def get_lab_role_arn(iam_client, account_id: str, role_name: str = "LabRole") -> str:
    """Resolve existing LabRole ARN in Learner Lab."""
    try:
        return iam_client.get_role(RoleName=role_name)["Role"]["Arn"]
    except ClientError:
        return f"arn:aws:iam::{account_id}:role/{role_name}"


def upload_admin_html(s3_client, bucket: str, html_path: Path = ADMIN_HTML_PATH) -> str:
    """Upload admin/index.html to the private S3 bucket as admin/index.html."""
    if not html_path.is_file():
        raise FileNotFoundError(f"Khong tim thay file giao dien: {html_path}")
    s3_client.put_object(
        Bucket=bucket,
        Key="admin/index.html",
        Body=html_path.read_bytes(),
        ContentType="text/html; charset=utf-8",
    )
    return f"s3://{bucket}/admin/index.html"


def ensure_report_bucket_cors(s3_client, bucket: str, api_endpoint: str) -> None:
    """Allow dashboard CSV previews without overwriting unrelated CORS rules."""
    rule_id = "attendance-dashboard-csv-preview"
    rule = {
        "ID": rule_id,
        "AllowedOrigins": [api_endpoint.rstrip("/")],
        "AllowedMethods": ["GET"],
    }
    try:
        rules = s3_client.get_bucket_cors(Bucket=bucket).get("CORSRules", [])
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "NoSuchCORSConfiguration":
            raise
        rules = []
    updated_rules = [item for item in rules if item.get("ID") != rule_id] + [rule]
    if updated_rules != rules:
        s3_client.put_bucket_cors(
            Bucket=bucket, CORSConfiguration={"CORSRules": updated_rules}
        )


def ensure_lambda_function(
    lambda_client,
    *,
    function_name: str,
    role_arn: str,
    handler: str,
    zip_bytes: bytes,
    env_vars: dict[str, str],
    timeout: int = 15,
    runtime: str = "python3.12",
) -> tuple[str, str]:
    """Create or update a Lambda function idempotently and return (action, function_arn)."""
    try:
        existing = lambda_client.get_function(FunctionName=function_name)
        fn_arn = existing["Configuration"]["FunctionArn"]

        lambda_client.update_function_code(FunctionName=function_name, ZipFile=zip_bytes)
        lambda_client.get_waiter("function_updated_v2").wait(FunctionName=function_name)

        lambda_client.update_function_configuration(
            FunctionName=function_name,
            Role=role_arn,
            Handler=handler,
            Runtime=runtime,
            Timeout=timeout,
            Environment={"Variables": env_vars},
        )
        lambda_client.get_waiter("function_updated_v2").wait(FunctionName=function_name)
        lambda_client.tag_resource(Resource=fn_arn, Tags=REQUIRED_TAGS)
        return "Updated existing function", fn_arn
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "ResourceNotFoundException":
            raise

    created = lambda_client.create_function(
        FunctionName=function_name,
        Runtime=runtime,
        Role=role_arn,
        Handler=handler,
        Code={"ZipFile": zip_bytes},
        Timeout=timeout,
        Environment={"Variables": env_vars},
        Tags=REQUIRED_TAGS,
    )
    lambda_client.get_waiter("function_active_v2").wait(FunctionName=function_name)
    return "Created new function", created["FunctionArn"]


def ensure_jwt_authorizer(
    apigwv2_client,
    *,
    api_id: str,
    authorizer_name: str,
    cognito_issuer: str | None = None,
    cognito_audience: str | None = None,
) -> tuple[str, str | None]:
    """Create, update, or preserve a JWT authorizer for Cognito on HTTP API."""
    authorizers = apigwv2_client.get_authorizers(ApiId=api_id).get("Items", [])
    existing = next((a for a in authorizers if a.get("Name") == authorizer_name), None)
    if existing is not None and existing.get("AuthorizerType") != "JWT":
        raise ValueError(f"Authorizer {authorizer_name!r} exists but is not JWT.")
    if existing is None:
        existing = next((a for a in authorizers if a.get("AuthorizerType") == "JWT"), None)

    if cognito_issuer and cognito_audience:
        issuer = cognito_issuer.rstrip("/")
        jwt_cfg = {"Issuer": issuer, "Audience": [cognito_audience]}
        identity_source = ["$request.header.Authorization"]
        if existing is None:
            created = apigwv2_client.create_authorizer(
                ApiId=api_id,
                Name=authorizer_name,
                AuthorizerType="JWT",
                IdentitySource=identity_source,
                JwtConfiguration=jwt_cfg,
            )
            return "Created JWT authorizer", created["AuthorizerId"]

        apigwv2_client.update_authorizer(
            ApiId=api_id,
            AuthorizerId=existing["AuthorizerId"],
            Name=authorizer_name,
            AuthorizerType="JWT",
            IdentitySource=identity_source,
            JwtConfiguration=jwt_cfg,
        )
        return "Updated JWT authorizer", existing["AuthorizerId"]

    if existing is not None:
        return f"Preserved existing JWT authorizer ({existing.get('Name')})", existing["AuthorizerId"]

    return "No JWT authorizer configured", None


def ensure_http_api(
    apigwv2_client,
    *,
    api_name: str,
    admin_lambda_arn: str,
    authorizer_name: str = "cognito-jwt-authorizer",
    cognito_issuer: str | None = None,
    cognito_audience: str | None = None,
) -> tuple[str, str, str, str, str | None]:
    """Create or reuse HTTP API, CORS, JWT authorizer, routes, and $default stage."""
    apis = apigwv2_client.get_apis().get("Items", [])
    existing_api = next((item for item in apis if item.get("Name") == api_name), None)
    cors_config = {
        "AllowOrigins": CORS_ALLOW_ORIGINS,
        "AllowMethods": CORS_ALLOW_METHODS,
        "AllowHeaders": CORS_ALLOW_HEADERS,
    }

    if existing_api is None:
        api = apigwv2_client.create_api(
            Name=api_name,
            ProtocolType="HTTP",
            CorsConfiguration=cors_config,
            Tags=REQUIRED_TAGS,
        )
        api_action = "Created new HTTP API"
    else:
        api = existing_api
        existing_headers = {
            h.lower() for h in api.get("CorsConfiguration", {}).get("AllowHeaders", [])
        }
        if "authorization" not in existing_headers:
            apigwv2_client.update_api(ApiId=api["ApiId"], CorsConfiguration=cors_config)
        api_action = "Reused existing HTTP API"

    api_id = api["ApiId"]
    api_endpoint = api["ApiEndpoint"]

    auth_action, authorizer_id = ensure_jwt_authorizer(
        apigwv2_client,
        api_id=api_id,
        authorizer_name=authorizer_name,
        cognito_issuer=cognito_issuer,
        cognito_audience=cognito_audience,
    )
    if not authorizer_id:
        raise ValueError(
            "No JWT authorizer found. Supply --cognito-issuer and --cognito-audience; "
            "data routes must not be deployed without authentication."
        )

    integrations = apigwv2_client.get_integrations(ApiId=api_id).get("Items", [])
    existing_integration = next((it for it in integrations if it.get("IntegrationUri") == admin_lambda_arn), None)
    if existing_integration is None:
        integration = apigwv2_client.create_integration(
            ApiId=api_id,
            IntegrationType="AWS_PROXY",
            IntegrationUri=admin_lambda_arn,
            IntegrationMethod="POST",
            PayloadFormatVersion="2.0",
        )
        integration_id = integration["IntegrationId"]
    else:
        integration_id = existing_integration["IntegrationId"]

    target = f"integrations/{integration_id}"
    existing_routes = {
        r["RouteKey"]: r for r in apigwv2_client.get_routes(ApiId=api_id).get("Items", [])
    }
    for route_key in ROUTES:
        route_auth = {"AuthorizationType": "NONE", "AuthorizationScopes": []}
        if route_key in PROTECTED_ROUTES:
            route_auth = {
                "AuthorizationType": "JWT",
                "AuthorizerId": authorizer_id,
                "AuthorizationScopes": [ROUTE_SCOPES[route_key]],
            }

        if route_key not in existing_routes:
            apigwv2_client.create_route(
                ApiId=api_id,
                RouteKey=route_key,
                Target=target,
                **route_auth,
            )
        else:
            current = existing_routes[route_key]
            needs_update = current.get("Target") != target
            if route_key in PROTECTED_ROUTES:
                if (
                    current.get("AuthorizationType") != "JWT"
                    or current.get("AuthorizerId") != authorizer_id
                    or current.get("AuthorizationScopes", []) != route_auth["AuthorizationScopes"]
                ):
                    needs_update = True
            elif (
                current.get("AuthorizationType", "NONE") != "NONE"
                or current.get("AuthorizationScopes", [])
            ):
                needs_update = True

            if needs_update:
                apigwv2_client.update_route(
                    ApiId=api_id,
                    RouteId=current["RouteId"],
                    Target=target,
                    **route_auth,
                )

    stages = {
        s["StageName"]: s for s in apigwv2_client.get_stages(ApiId=api_id).get("Items", [])
    }
    if "$default" not in stages:
        apigwv2_client.create_stage(ApiId=api_id, StageName="$default", AutoDeploy=True)
    elif not stages["$default"].get("AutoDeploy"):
        apigwv2_client.update_stage(ApiId=api_id, StageName="$default", AutoDeploy=True)

    return api_action, api_id, api_endpoint, auth_action, authorizer_id


def ensure_api_invoke_permission(
    lambda_client,
    *,
    function_name: str,
    region: str,
    account_id: str,
    api_id: str,
) -> str:
    """Allow HTTP API Gateway to invoke the admin_api Lambda function."""
    statement_id = f"apigw-{api_id}-invoke"
    source_arn = f"arn:aws:execute-api:{region}:{account_id}:{api_id}/*/*"
    try:
        lambda_client.add_permission(
            FunctionName=function_name,
            StatementId=statement_id,
            Action="lambda:InvokeFunction",
            Principal="apigateway.amazonaws.com",
            SourceArn=source_arn,
        )
        return "Added invoke permission"
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "ResourceConflictException":
            return "Reused existing invoke permission"
        raise


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Dong goi va trien khai admin_api, monthly_report, admin/index.html va API Gateway (W3-02)."
    )
    parser.add_argument("--bucket", required=True, help="Ten S3 bucket bao cao da tao o W1-04")
    parser.add_argument("--region", default="us-east-1", help="AWS Region (mac dinh: us-east-1)")
    parser.add_argument("--role-name", default="LabRole", help="IAM Role co san (mac dinh: LabRole)")
    parser.add_argument(
        "--admin-function",
        default="rfid-qr-admin-api",
        help="Ten Lambda admin API (mac dinh: rfid-qr-admin-api)",
    )
    parser.add_argument(
        "--monthly-function",
        default="rfid-qr-monthly-report",
        help="Ten Lambda monthly report (mac dinh: rfid-qr-monthly-report)",
    )
    parser.add_argument(
        "--api-name",
        default="rfid-qr-attendance-admin-api",
        help="Ten HTTP API Gateway (mac dinh: rfid-qr-attendance-admin-api)",
    )
    parser.add_argument(
        "--cognito-issuer",
        default=None,
        help="Cognito Issuer URL (vd: https://cognito-idp.us-east-1.amazonaws.com/<User-Pool-ID>)",
    )
    parser.add_argument(
        "--cognito-audience",
        default=None,
        help="Cognito App Client ID dung cho JWT Authorizer",
    )
    parser.add_argument(
        "--authorizer-name",
        default="cognito-jwt-authorizer",
        help="Ten JWT Authorizer tren HTTP API (mac dinh: cognito-jwt-authorizer)",
    )
    args = parser.parse_args()

    if bool(args.cognito_issuer) != bool(args.cognito_audience):
        parser.error("Can truyen dong thoi ca --cognito-issuer va --cognito-audience.")

    sts = boto3.client("sts", region_name=args.region)
    iam = boto3.client("iam", region_name=args.region)
    s3 = boto3.client("s3", region_name=args.region)
    lambda_client = boto3.client("lambda", region_name=args.region)
    apigwv2 = boto3.client("apigatewayv2", region_name=args.region)

    account_id = sts.get_caller_identity()["Account"]
    role_arn = get_lab_role_arn(iam, account_id, args.role_name)

    html_s3_uri = upload_admin_html(s3, args.bucket)
    monthly_zip = build_zip_bytes(MONTHLY_REPORT_PATH, "monthly_report.py")
    admin_zip = build_zip_bytes(ADMIN_API_PATH, "admin_api.py")

    monthly_action, monthly_arn = ensure_lambda_function(
        lambda_client,
        function_name=args.monthly_function,
        role_arn=role_arn,
        handler="monthly_report.lambda_handler",
        zip_bytes=monthly_zip,
        env_vars={
            "REPORT_BUCKET": args.bucket,
            "RECORDS_TABLE": "AttendanceRecords",
        },
    )

    admin_action, admin_arn = ensure_lambda_function(
        lambda_client,
        function_name=args.admin_function,
        role_arn=role_arn,
        handler="admin_api.lambda_handler",
        zip_bytes=admin_zip,
        env_vars={
            "REPORT_BUCKET": args.bucket,
            "ATTENDANCE_RECORDS_TABLE": "AttendanceRecords",
            "ATTENDANCE_CREDENTIALS_TABLE": "AttendanceCredentials",
            "MONTHLY_REPORT_FUNCTION_NAME": args.monthly_function,
        },
    )

    api_action, api_id, api_endpoint, auth_action, authorizer_id = ensure_http_api(
        apigwv2,
        api_name=args.api_name,
        admin_lambda_arn=admin_arn,
        authorizer_name=args.authorizer_name,
        cognito_issuer=args.cognito_issuer,
        cognito_audience=args.cognito_audience,
    )
    ensure_report_bucket_cors(s3, args.bucket, api_endpoint)
    perm_action = ensure_api_invoke_permission(
        lambda_client,
        function_name=args.admin_function,
        region=args.region,
        account_id=account_id,
        api_id=api_id,
    )

    now_utc = datetime.now(timezone.utc)
    now_vn = now_utc.astimezone(timezone(timedelta(hours=7)))

    print("=== Admin API & Monthly Report Deployment ===")
    print(f"Account ID        : {account_id}")
    print(f"Checked At        : {now_vn:%Y-%m-%d %H:%M:%S UTC+7} ({now_utc:%Y-%m-%d %H:%M:%S UTC})")
    print(f"Region            : {args.region}")
    print(f"IAM Role          : {role_arn}")
    print(f"Admin HTML S3     : {html_s3_uri}")
    print(f"Monthly Lambda    : {monthly_action} -> {monthly_arn}")
    print(f"Admin Lambda      : {admin_action} -> {admin_arn}")
    print(f"API Gateway       : {api_action} ({api_id})")
    print(f"JWT Authorizer    : {auth_action}" + (f" ({authorizer_id})" if authorizer_id else ""))
    for route_key, scope in ROUTE_SCOPES.items():
        print(f"Required scope    : {route_key} -> {scope}")
    print(f"Invoke Permission : {perm_action}")
    print(f"Invoke URL        : {api_endpoint}")
    print(f"Admin Page        : {api_endpoint}/admin")
    print(f"Attendance API    : {api_endpoint}/attendance?month=2026-12")
    print(f"Monthly Report API: {api_endpoint}/reports/monthly")
    print("Status            : PASS")


if __name__ == "__main__":
    main()
