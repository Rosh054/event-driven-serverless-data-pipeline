import pytest

from common.validation import ValidationError, validate_record


def test_validate_record_success(validated_record):
    raw = {
        "_row_num": 2,
        "item_id": "1",
        "name": "Keyboard",
        "category": "electronics",
        "price": "49.99",
        "quantity": "2",
        "event_time": "2026-01-01T10:00:00Z",
    }
    result = validate_record(raw)
    assert result["item_id"] == validated_record["item_id"]
    assert result["price"] == validated_record["price"]


def test_validate_record_missing_fields():
    with pytest.raises(ValidationError) as exc:
        validate_record({"item_id": "1"})
    assert "Missing required fields" in exc.value.message


def test_validate_record_negative_price():
    with pytest.raises(ValidationError):
        validate_record(
            {
                "item_id": "1",
                "name": "Keyboard",
                "category": "electronics",
                "price": "-1",
                "quantity": "2",
                "event_time": "2026-01-01T10:00:00Z",
            }
        )
