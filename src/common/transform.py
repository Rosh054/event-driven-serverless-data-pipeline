"""Transform validated records and map them to DynamoDB items."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any


def compute_total_value(price: Decimal, quantity: int) -> Decimal:
    return (price * Decimal(quantity)).quantize(Decimal("0.01"))


def transform_record(record: dict[str, Any], source_file: str, processed_at: datetime | None = None) -> dict[str, Any]:
    processed_at = processed_at or datetime.now(timezone.utc)
    total_value = compute_total_value(record["price"], record["quantity"])
    return {
        "item_id": record["item_id"],
        "name": record["name"],
        "category": record["category"],
        "price": record["price"],
        "quantity": record["quantity"],
        "total_value": total_value,
        "event_time": record["event_time"],
        "processed_at": processed_at.isoformat(),
        "source_file": source_file,
    }


def to_dynamodb_item(record: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Convert a transformed record into DynamoDB attribute format."""

    def _num(value: Decimal | int) -> dict[str, str]:
        return {"N": str(value)}

    def _str(value: str) -> dict[str, str]:
        return {"S": value}

    return {
        "item_id": _str(record["item_id"]),
        "name": _str(record["name"]),
        "category": _str(record["category"]),
        "price": _num(record["price"]),
        "quantity": _num(record["quantity"]),
        "total_value": _num(record["total_value"]),
        "event_time": _str(record["event_time"]),
        "processed_at": _str(record["processed_at"]),
        "source_file": _str(record["source_file"]),
    }


def from_dynamodb_item(item: dict[str, Any]) -> dict[str, Any]:
    """Convert a boto3 DynamoDB item into a plain Python dict."""

    def _read(value: dict[str, Any]) -> Any:
        if "S" in value:
            return value["S"]
        if "N" in value:
            number = value["N"]
            return int(number) if "." not in number else Decimal(number)
        raise ValueError(f"Unsupported DynamoDB type: {value}")

    return {key: _read(val) for key, val in item.items()}
