import os

import boto3
import pytest
from moto import mock_aws

from process import app as process_app


@pytest.fixture
def dynamodb_table():
    with mock_aws():
        os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
        os.environ["TABLE_NAME"] = "ProcessedItems"
        process_app._table = None
        process_app._dynamodb = None
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        resource.create_table(
            TableName="ProcessedItems",
            KeySchema=[{"AttributeName": "item_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "item_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        process_app.dynamodb = resource
        process_app.table = resource.Table("ProcessedItems")
        yield resource


def test_process_handler_writes_item(dynamodb_table, sqs_event):
    result = process_app.handler(sqs_event, None)
    assert result["batchItemFailures"] == []

    item = process_app.get_table().get_item(Key={"item_id": "1"})["Item"]
    assert item["name"] == "Keyboard"
    assert float(item["total_value"]) == 99.98


def test_process_handler_partial_failure(dynamodb_table):
    bad_event = {
        "Records": [
            {"messageId": "bad-1", "body": "not-json"},
        ]
    }
    result = process_app.handler(bad_event, None)
    assert result["batchItemFailures"] == [{"itemIdentifier": "bad-1"}]
