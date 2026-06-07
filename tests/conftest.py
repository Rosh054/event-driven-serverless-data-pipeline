"""Pytest fixtures for local unit tests (no real AWS)."""

from __future__ import annotations

import json
import os
from decimal import Decimal

import pytest


@pytest.fixture(autouse=True)
def _aws_region():
    os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
    os.environ.setdefault("QUEUE_URL", "https://sqs.us-east-1.amazonaws.com/123456789012/test-queue")
    os.environ.setdefault("TABLE_NAME", "ProcessedItems")
    os.environ.setdefault("CATEGORY_INDEX_NAME", "category-index")


SAMPLE_CSV = """item_id,name,category,price,quantity,event_time
1,Keyboard,electronics,49.99,2,2026-01-01T10:00:00Z
2,Notebook,office,3.50,10,2026-01-02T11:00:00Z
"""

INVALID_CSV = """item_id,name,category,price,quantity,event_time
,bad,,not-a-number,x,invalid-time
"""


@pytest.fixture
def sample_csv() -> str:
    return SAMPLE_CSV


@pytest.fixture
def invalid_csv() -> str:
    return INVALID_CSV


@pytest.fixture
def validated_record() -> dict:
    return {
        "item_id": "1",
        "name": "Keyboard",
        "category": "electronics",
        "price": Decimal("49.99"),
        "quantity": 2,
        "event_time": "2026-01-01T10:00:00+00:00",
        "_row_num": 2,
    }


@pytest.fixture
def sqs_event(validated_record) -> dict:
    body = {
        "item_id": validated_record["item_id"],
        "name": validated_record["name"],
        "category": validated_record["category"],
        "price": str(validated_record["price"]),
        "quantity": validated_record["quantity"],
        "event_time": validated_record["event_time"],
        "source_file": "s3://test-bucket/uploads/sample.csv",
    }
    return {
        "Records": [
            {
                "messageId": "msg-1",
                "body": json.dumps(body),
            }
        ]
    }


@pytest.fixture
def s3_event() -> dict:
    return {
        "Records": [
            {
                "s3": {
                    "bucket": {"name": "test-bucket"},
                    "object": {"key": "uploads/sample.csv"},
                }
            }
        ]
    }
