"""SQS-triggered processing Lambda: transform records and write to DynamoDB."""

from __future__ import annotations

import json
import os
from decimal import Decimal
from typing import Any

import boto3
from botocore.exceptions import ClientError

from common.logging_utils import StructuredLogger
from common.transform import transform_record

logger = StructuredLogger("process_lambda")

TABLE_NAME = os.environ.get("TABLE_NAME", "ProcessedItems")

_dynamodb = None
_table = None


def get_table():
    global _dynamodb, _table
    if _table is None:
        _dynamodb = boto3.resource("dynamodb")
        _table = _dynamodb.Table(TABLE_NAME)
    return _table


def _deserialize_message(body: str) -> dict[str, Any]:
    payload = json.loads(body)
    return {
        "item_id": payload["item_id"],
        "name": payload["name"],
        "category": payload["category"],
        "price": Decimal(str(payload["price"])),
        "quantity": int(payload["quantity"]),
        "event_time": payload["event_time"],
        "source_file": payload.get("source_file", "unknown"),
    }


def process_message(message: dict[str, Any]) -> None:
    record = _deserialize_message(message["body"])
    transformed = transform_record(record, source_file=record["source_file"])
    get_table().put_item(
        Item={
            "item_id": transformed["item_id"],
            "name": transformed["name"],
            "category": transformed["category"],
            "price": transformed["price"],
            "quantity": transformed["quantity"],
            "total_value": transformed["total_value"],
            "event_time": transformed["event_time"],
            "processed_at": transformed["processed_at"],
            "source_file": transformed["source_file"],
        }
    )
    logger.info(
        "record_processed",
        item_id=transformed["item_id"],
        source_file=transformed["source_file"],
    )


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    failures: list[dict[str, str]] = []

    for message in event.get("Records", []):
        message_id = message["messageId"]
        try:
            process_message({"body": message["body"]})
        except (ClientError, KeyError, ValueError, json.JSONDecodeError) as exc:
            logger.error(
                "record_processing_failed",
                message_id=message_id,
                error=str(exc),
            )
            failures.append({"itemIdentifier": message_id})

    return {"batchItemFailures": failures}
