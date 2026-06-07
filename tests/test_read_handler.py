import json
import os
from decimal import Decimal

import boto3
import pytest
from moto import mock_aws

from read import app as read_app


@pytest.fixture
def populated_table():
    with mock_aws():
        os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
        os.environ["TABLE_NAME"] = "ProcessedItems"
        os.environ["CATEGORY_INDEX_NAME"] = "category-index"
        read_app._table = None
        read_app._dynamodb = None
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        resource.create_table(
            TableName="ProcessedItems",
            KeySchema=[{"AttributeName": "item_id", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "item_id", "AttributeType": "S"},
                {"AttributeName": "category", "AttributeType": "S"},
                {"AttributeName": "processed_at", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "category-index",
                    "KeySchema": [
                        {"AttributeName": "category", "KeyType": "HASH"},
                        {"AttributeName": "processed_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table = resource.Table("ProcessedItems")
        table.put_item(
            Item={
                "item_id": "1",
                "name": "Keyboard",
                "category": "electronics",
                "price": Decimal("49.99"),
                "quantity": 2,
                "total_value": Decimal("99.98"),
                "event_time": "2026-01-01T10:00:00+00:00",
                "processed_at": "2026-01-01T10:01:00+00:00",
                "source_file": "s3://bucket/sample.csv",
            }
        )
        read_app.dynamodb = resource
        read_app.table = table
        yield table


def test_get_items(populated_table):
    event = {"httpMethod": "GET", "path": "/items", "pathParameters": None, "queryStringParameters": None}
    response = read_app.handler(event, None)
    body = json.loads(response["body"])
    assert response["statusCode"] == 200
    assert body["count"] == 1


def test_get_item_by_id(populated_table):
    event = {"httpMethod": "GET", "path": "/items/1", "pathParameters": {"item_id": "1"}}
    response = read_app.handler(event, None)
    body = json.loads(response["body"])
    assert response["statusCode"] == 200
    assert body["item_id"] == "1"


def test_get_stats(populated_table):
    event = {"httpMethod": "GET", "path": "/stats", "pathParameters": None}
    response = read_app.handler(event, None)
    body = json.loads(response["body"])
    assert response["statusCode"] == 200
    assert body["total_items"] == 1
