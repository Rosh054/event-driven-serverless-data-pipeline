import json
import os
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from ingest import app as ingest_app


@pytest.fixture
def aws_env():
    with mock_aws():
        os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
        os.environ["QUEUE_URL"] = "https://sqs.us-east-1.amazonaws.com/123456789012/test-queue"
        sqs = boto3.client("sqs", region_name="us-east-1")
        queue = sqs.create_queue(QueueName="test-queue")
        os.environ["QUEUE_URL"] = queue["QueueUrl"]
        ingest_app._sqs_client = None
        ingest_app.QUEUE_URL = queue["QueueUrl"]
        yield


def test_ingest_handler_enqueues_valid_rows(aws_env, s3_event, sample_csv):
    with patch.object(ingest_app, "get_s3_client") as mock_get_s3:
        mock_s3 = mock_get_s3.return_value
        mock_s3.get_object.return_value = {"Body": type("Body", (), {"read": lambda self: sample_csv.encode()})()}
        result = ingest_app.handler(s3_event, None)

    assert result["valid_count"] == 2
    assert result["invalid_count"] == 0

    messages = ingest_app.get_sqs_client().receive_message(
        QueueUrl=os.environ["QUEUE_URL"],
        MaxNumberOfMessages=10,
        WaitTimeSeconds=1,
    )
    assert len(messages.get("Messages", [])) == 2


def test_ingest_handler_skips_invalid_rows(aws_env, s3_event, invalid_csv):
    with patch.object(ingest_app, "get_s3_client") as mock_get_s3:
        mock_s3 = mock_get_s3.return_value
        mock_s3.get_object.return_value = {"Body": type("Body", (), {"read": lambda self: invalid_csv.encode()})()}
        result = ingest_app.handler(s3_event, None)

    assert result["valid_count"] == 0
    assert result["invalid_count"] == 1
