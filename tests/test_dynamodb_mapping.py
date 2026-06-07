from decimal import Decimal

from common.transform import to_dynamodb_item, transform_record


def test_dynamodb_item_has_required_attributes(validated_record):
    transformed = transform_record(validated_record, source_file="s3://bucket/file.csv")
    item = to_dynamodb_item(transformed)
    expected_keys = {
        "item_id",
        "name",
        "category",
        "price",
        "quantity",
        "total_value",
        "event_time",
        "processed_at",
        "source_file",
    }
    assert set(item.keys()) == expected_keys
    assert item["total_value"]["N"] == str(Decimal("99.98"))
