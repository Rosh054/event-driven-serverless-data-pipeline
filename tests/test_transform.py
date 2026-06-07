from datetime import datetime, timezone
from decimal import Decimal

from common.transform import compute_total_value, from_dynamodb_item, to_dynamodb_item, transform_record


def test_compute_total_value():
    assert compute_total_value(Decimal("49.99"), 2) == Decimal("99.98")


def test_transform_record(validated_record):
    processed_at = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    result = transform_record(
        validated_record,
        source_file="s3://bucket/file.csv",
        processed_at=processed_at,
    )
    assert result["total_value"] == Decimal("99.98")
    assert result["source_file"] == "s3://bucket/file.csv"
    assert result["processed_at"] == processed_at.isoformat()


def test_to_dynamodb_item_roundtrip(validated_record):
    transformed = transform_record(validated_record, source_file="s3://bucket/file.csv")
    item = to_dynamodb_item(transformed)
    plain = from_dynamodb_item(item)
    assert plain["item_id"] == "1"
    assert plain["quantity"] == 2
