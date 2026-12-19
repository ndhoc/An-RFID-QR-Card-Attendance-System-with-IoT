"""Create the late check-in SNS topic and email subscription in Learner Lab."""

from __future__ import annotations

import argparse

import boto3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True, help="Administrator email address")
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--topic", default="rfid-qr-attendance-late-alerts")
    args = parser.parse_args()

    sns = boto3.client("sns", region_name=args.region)
    topic_arn = sns.create_topic(
        Name=args.topic,
        Tags=[
            {"Key": "Project", "Value": "RFID-QR-Attendance"},
            {"Key": "Owner", "Value": "cloud-attendance-team"},
        ],
    )["TopicArn"]

    subscriptions = sns.get_paginator("list_subscriptions_by_topic").paginate(TopicArn=topic_arn)
    existing = next(
        (
            item for page in subscriptions for item in page.get("Subscriptions", [])
            if item["Protocol"] == "email" and item["Endpoint"].casefold() == args.email.casefold()
        ),
        None,
    )
    if existing is None:
        subscription_arn = sns.subscribe(
            TopicArn=topic_arn,
            Protocol="email",
            Endpoint=args.email,
            ReturnSubscriptionArn=True,
        )["SubscriptionArn"]
    else:
        subscription_arn = existing["SubscriptionArn"]

    print(f"Topic ARN: {topic_arn}")
    print(f"Subscription ARN: {subscription_arn}")
    if subscription_arn == "pending confirmation":
        print("Open the confirmation email and select Confirm subscription before using the alert.")


if __name__ == "__main__":
    main()
