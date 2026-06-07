"""S3-triggered ingestion Lambda: parse uploads and enqueue valid records."""

from __future__ import annotations

import json
import os
from typing import Any

import boto3

from common.logging_utils import StructuredLogger
from common.parser import detect_format, parse_file_content
from common.validation import ValidationError, validate_record

logger = StructuredLogger("ingest_lambda")

QUEUE_URL = os.environ.get("QUEUE_URL", "")

_s3_client = None
_sqs_client = None


def get_s3_client():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client("s3")
    return _s3_client


def get_sqs_client():
    global _sqs_client
    if _sqs_client is None:
        _sqs_client = boto3.client("sqs")
    return _sqs_client


def _send_to_sqs(record: dict[str, Any], source_file: str) -> None:
    body = {
        "item_id": record["item_id"],
        "name": record["name"],
        "category": record["category"],
        "price": str(record["price"]),
        "quantity": record["quantity"],
        "event_time": record["event_time"],
        "source_file": source_file,
    }
    get_sqs_client().send_message(
        QueueUrl=os.environ["QUEUE_URL"],
        MessageBody=json.dumps(body),
        MessageAttributes={
            "item_id": {"DataType": "String", "StringValue": record["item_id"]},
            "source_file": {"DataType": "String", "StringValue": source_file},
        },
    )


def process_s3_object(bucket: str, key: str) -> dict[str, int]:
    detect_format(key)
    response = get_s3_client().get_object(Bucket=bucket, Key=key)
    content = response["Body"].read().decode("utf-8")
    source_file = f"s3://{bucket}/{key}"

    valid_count = 0
    invalid_count = 0
    rows = parse_file_content(key, content)

    for raw in rows:
        try:
            validated = validate_record(raw)
            _send_to_sqs(validated, source_file)
            valid_count += 1
        except ValidationError as exc:
            invalid_count += 1
            logger.warning(
                "invalid_record_skipped",
                bucket=bucket,
                key=key,
                row_num=exc.row_num,
                error=exc.message,
            )

    logger.info(
        "ingest_complete",
        bucket=bucket,
        key=key,
        valid_count=valid_count,
        invalid_count=invalid_count,
    )
    return {"valid_count": valid_count, "invalid_count": invalid_count}


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    totals = {"valid_count": 0, "invalid_count": 0, "files_processed": 0}

    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = record["s3"]["object"]["key"]
        result = process_s3_object(bucket, key)
        totals["valid_count"] += result["valid_count"]
        totals["invalid_count"] += result["invalid_count"]
        totals["files_processed"] += 1

    return totals
