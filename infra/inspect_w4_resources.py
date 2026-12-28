"""Read-only issue #24 inventory. Writes a local JSON report, never changes AWS."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Config(connect_timeout=5, read_timeout=10, retries={"total_max_attempts": 2})


def safe(fn):
    try:
        return fn()
    except ClientError as exc:
        return {"unavailable": exc.response["Error"]["Code"], "message": exc.response["Error"]["Message"]}
    except Exception as exc:
        return {"unavailable": type(exc).__name__, "message": str(exc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/evidence/week-4/tv1-w4-03-inventory.json")
    args = parser.parse_args()
    os.environ.setdefault("AWS_SHARED_CREDENTIALS_FILE", str(ROOT / ".aws/credentials"))
    session = boto3.Session(profile_name="default", region_name="us-east-1")

    def client(service, region="us-east-1"):
        return session.client(service, region_name=region, config=CONFIG)

    account = client("sts").get_caller_identity()["Account"]
    if account != "511321204334":
        raise SystemExit("Wrong account; no inventory saved")
    now = datetime.now(timezone.utc)

    def relevant(name):
        return any(v in name.lower() for v in ("rfid", "attendance")) or name.startswith("w1-")

    def regional(region):
        result = {}
        lam = client("lambda", region)
        result["lambda"] = []
        for page in lam.get_paginator("list_functions").paginate():
            for f in page["Functions"]:
                if not relevant(f["FunctionName"]):
                    continue
                cfg = lam.get_function_configuration(FunctionName=f["FunctionName"])
                keys = ("FunctionName", "FunctionArn", "Runtime", "Role", "Handler", "Timeout", "MemorySize", "State", "LastUpdateStatus", "LastModified", "CodeSha256")
                entry = {k: cfg.get(k) for k in keys}
                allowed = ("CREDENTIAL_TABLE", "RECORDS_TABLE", "LATE_ALERT_TOPIC_ARN", "HOLIDAY_DATES", "REPORT_BUCKET", "MONTHLY_REPORT_FUNCTION_NAME", "ATTENDANCE_RECORDS_TABLE", "ATTENDANCE_CREDENTIALS_TABLE", "ADMIN_HTML_KEY", "BUCKET_NAME")
                entry["publicEnvironment"] = {k: v for k, v in cfg.get("Environment", {}).get("Variables", {}).items() if k in allowed}
                entry["tags"] = safe(lambda: lam.list_tags(Resource=f["FunctionArn"]).get("Tags", {}))
                result["lambda"].append(entry)
        db = client("dynamodb", region)
        result["dynamodb"] = []
        for page in db.get_paginator("list_tables").paginate():
            for name in page["TableNames"]:
                if relevant(name):
                    table = db.describe_table(TableName=name)["Table"]
                    entry = {k: table.get(k) for k in ("TableName", "TableArn", "TableStatus", "KeySchema", "AttributeDefinitions", "BillingModeSummary", "ItemCount", "TableSizeBytes")}
                    entry["countNote"] = "ItemCount and TableSizeBytes are approximate describe-table metadata, not a live query"
                    entry["tags"] = safe(lambda: db.list_tags_of_resource(ResourceArn=table["TableArn"])["Tags"])
                    result["dynamodb"].append(entry)
        api = client("apigatewayv2", region)
        result["apiGateway"] = []
        pool_ids = set()
        for a in api.get_apis().get("Items", []):
            if not relevant(a["Name"]):
                continue
            entry = {k: a.get(k) for k in ("ApiId", "Name", "ApiEndpoint", "ProtocolType", "CorsConfiguration", "Tags")}
            entry["authorizers"] = api.get_authorizers(ApiId=a["ApiId"]).get("Items", [])
            entry["routes"] = [{k: r.get(k) for k in ("RouteKey", "RouteId", "AuthorizationType", "AuthorizationScopes", "AuthorizerId", "Target")} for r in api.get_routes(ApiId=a["ApiId"]).get("Items", [])]
            entry["integrations"] = [{k: i.get(k) for k in ("IntegrationId", "IntegrationType", "IntegrationUri", "PayloadFormatVersion")} for i in api.get_integrations(ApiId=a["ApiId"]).get("Items", [])]
            entry["stages"] = [{k: st.get(k) for k in ("StageName", "AutoDeploy", "Tags")} for st in api.get_stages(ApiId=a["ApiId"]).get("Items", [])]
            for auth in entry["authorizers"]:
                issuer = auth.get("JwtConfiguration", {}).get("Issuer", "")
                if issuer:
                    pool_ids.add(issuer.rsplit("/", 1)[-1])
            result["apiGateway"].append(entry)
        cog = client("cognito-idp", region)
        result["cognito"] = []
        for page in cog.get_paginator("list_user_pools").paginate(MaxResults=60):
            for pool in page["UserPools"]:
                # Follow JWT issuer even when the pool has a generic name.
                if pool["Id"] not in pool_ids and not relevant(pool["Name"]):
                    continue
                p = cog.describe_user_pool(UserPoolId=pool["Id"])["UserPool"]
                entry = {k: p.get(k) for k in ("Id", "Name", "Arn", "Domain", "CustomDomain", "UserPoolTags", "AdminCreateUserConfig", "MfaConfiguration", "EstimatedNumberOfUsers")}
                entry["clients"] = []
                for cp in cog.get_paginator("list_user_pool_clients").paginate(UserPoolId=p["Id"], MaxResults=60):
                    for c in cp["UserPoolClients"]:
                        full = cog.describe_user_pool_client(UserPoolId=p["Id"], ClientId=c["ClientId"])["UserPoolClient"]
                        keys = ("ClientName", "ClientId", "CallbackURLs", "LogoutURLs", "AllowedOAuthFlows", "AllowedOAuthScopes", "SupportedIdentityProviders", "PreventUserExistenceErrors", "AccessTokenValidity", "TokenValidityUnits")
                        entry["clients"].append(dict({k: full.get(k) for k in keys}, hasClientSecret=bool(full.get("ClientSecret"))))
                result["cognito"].append(entry)
        iot = client("iot", region)
        result["iotThings"] = []
        for page in iot.get_paginator("list_things").paginate():
            for thing in page["things"]:
                if not relevant(thing["thingName"]):
                    continue
                name = thing["thingName"]
                entry = dict(name=name, arn=thing["thingArn"], tagNote="Thing tags not exposed by ListTagsForResource; recording thing attributes separately", attributes=thing.get("attributes", {}), certificates=[])
                for arn in iot.list_thing_principals(thingName=name)["principals"]:
                    cert = iot.describe_certificate(certificateId=arn.rsplit("/", 1)[-1])["certificateDescription"]
                    policies = iot.list_attached_policies(target=arn)["policies"]
                    entry["certificates"].append(dict(arn=arn, status=cert["status"], tags=safe(lambda: iot.list_tags_for_resource(resourceArn=arn).get("tags", [])), policies=[dict(name=p["policyName"], arn=p["policyArn"], tags=safe(lambda: iot.list_tags_for_resource(resourceArn=p["policyArn"]).get("tags", [])), document=iot.get_policy(policyName=p["policyName"])["policyDocument"]) for p in policies]))
                result["iotThings"].append(entry)
        result["iotRules"] = []
        for page in iot.get_paginator("list_topic_rules").paginate():
            for rule in page["rules"]:
                if relevant(rule["ruleName"]):
                    detail = iot.get_topic_rule(ruleName=rule["ruleName"])["rule"]
                    result["iotRules"].append(dict(name=rule["ruleName"], arn=rule["ruleArn"], disabled=detail["ruleDisabled"], sql=detail["sql"], actions=detail["actions"], tags=safe(lambda: iot.list_tags_for_resource(resourceArn=rule["ruleArn"]).get("tags", []))))
        sns = client("sns", region)
        result["sns"] = []
        for page in sns.get_paginator("list_topics").paginate():
            for topic in page["Topics"]:
                arn = topic["TopicArn"]
                if relevant(arn):
                    subs = [sub for sp in sns.get_paginator("list_subscriptions_by_topic").paginate(TopicArn=arn) for sub in sp["Subscriptions"]]
                    result["sns"].append(dict(arn=arn, tags=safe(lambda: sns.list_tags_for_resource(ResourceArn=arn).get("Tags", [])), confirmedEmailSubscriptions=sum(x["Protocol"] == "email" and x["SubscriptionArn"] != "PendingConfirmation" for x in subs)))
        logs = client("logs", region)
        result["logs"] = []
        for page in logs.get_paginator("describe_log_groups").paginate(logGroupNamePrefix="/aws/lambda/"):
            for group in page["logGroups"]:
                if relevant(group["logGroupName"]):
                    result["logs"].append(dict({k: group.get(k) for k in ("logGroupName", "logGroupArn", "retentionInDays", "storedBytes")}, tags=safe(lambda: logs.list_tags_for_resource(resourceArn=group["logGroupArn"]).get("tags", {}))))
        return result

    def buckets():
        c = client("s3")
        out = []
        for page in c.get_paginator("list_buckets").paginate():
            for bucket in page["Buckets"]:
                name = bucket["Name"]
                if relevant(name):
                    loc = safe(lambda: c.get_bucket_location(Bucket=name).get("LocationConstraint") or "us-east-1")
                    out.append(dict(name=name, region=loc, tags=safe(lambda: c.get_bucket_tagging(Bucket=name)["TagSet"]), publicAccessBlock=safe(lambda: c.get_public_access_block(Bucket=name)["PublicAccessBlockConfiguration"]), versioning=safe(lambda: c.get_bucket_versioning(Bucket=name).get("Status", "not enabled")), objectSummary=safe(lambda: {"count": sum(len(p.get("Contents", [])) for p in c.get_paginator("list_objects_v2").paginate(Bucket=name))})))
        return out

    def costs():
        start = now.date().replace(day=1).isoformat()
        end = (now.date() + timedelta(days=1)).isoformat()
        c = client("ce")
        response = c.get_cost_and_usage(TimePeriod={"Start": start, "End": end}, Granularity="MONTHLY", Metrics=["UnblendedCost"], GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}])
        periods = response["ResultsByTime"]
        total = sum(Decimal(g["Metrics"]["UnblendedCost"]["Amount"]) for p in periods for g in p["Groups"])
        return dict(scope="entire AWS account; not isolated by project tag", metric="UnblendedCost", endExclusive=True, periods=periods, totalUSD=str(total))

    def budgets():
        c = client("budgets")
        return [{k: b.get(k) for k in ("BudgetName", "BudgetType", "BudgetLimit", "CalculatedSpend")} for page in c.get_paginator("describe_budgets").paginate(AccountId=account) for b in page.get("Budgets", [])]

    report = dict(account=account, startedAt=now.isoformat(), mode="READ ONLY; no AWS resource changes", commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    # Each section preserves its error instead of reporting inaccessible data as zero.
    jobs = {"us-east-1": lambda: regional("us-east-1"), "us-west-2": lambda: regional("us-west-2"), "s3": buckets, "costExplorer": costs, "budgets": budgets}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        for name, value in executor.map(lambda item: (item[0], safe(item[1])), jobs.items()):
            report[name] = value
            print(name, "UNAVAILABLE" if isinstance(value, dict) and "unavailable" in value else "OK", flush=True)
    report["finishedAt"] = datetime.now(timezone.utc).isoformat()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf8")
    print("Saved", args.output, flush=True)


if __name__ == "__main__":
    main()
