"""Record validation for pipeline input rows."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from common.parser import REQUIRED_FIELDS


class ValidationError(Exception):
    def __init__(self, message: str, row_num: int | None = None) -> None:
        super().__init__(message)
        self.row_num = row_num
        self.message = message


def _parse_iso8601(value: str) -> str:
    normalized = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValidationError(f"Invalid event_time: {value}") from exc
    return parsed.astimezone().isoformat()


def validate_record(raw: dict[str, Any]) -> dict[str, Any]:
    row_num = raw.get("_row_num")
    missing = [field for field in REQUIRED_FIELDS if not str(raw.get(field, "")).strip()]
    if missing:
        raise ValidationError(
            f"Missing required fields: {', '.join(missing)}",
            row_num=row_num,
        )

    item_id = str(raw["item_id"]).strip()
    name = str(raw["name"]).strip()
    category = str(raw["category"]).strip()

    try:
        price = Decimal(str(raw["price"]))
        quantity = int(str(raw["quantity"]))
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError("price must be decimal and quantity must be integer", row_num=row_num) from exc

    if price < 0:
        raise ValidationError("price must be non-negative", row_num=row_num)
    if quantity < 0:
        raise ValidationError("quantity must be non-negative", row_num=row_num)

    event_time = _parse_iso8601(str(raw["event_time"]).strip())

    return {
        "item_id": item_id,
        "name": name,
        "category": category,
        "price": price,
        "quantity": quantity,
        "event_time": event_time,
        "_row_num": row_num,
    }
