#!/usr/bin/env python3
"""Generate sample CSV or JSONL files for pipeline testing."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

CATEGORIES = ["electronics", "office", "home", "outdoor"]
NAMES = {
    "electronics": ["Keyboard", "Mouse", "Monitor", "Headphones"],
    "office": ["Notebook", "Pen Set", "Stapler", "Desk Lamp"],
    "home": ["Mug", "Blanket", "Plant Pot", "Candle"],
    "outdoor": ["Tent", "Backpack", "Water Bottle", "Flashlight"],
}


def generate_records(count: int) -> list[dict[str, str | int | float]]:
    base_time = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
    records = []
    for i in range(1, count + 1):
        category = CATEGORIES[(i - 1) % len(CATEGORIES)]
        name = NAMES[category][(i - 1) % len(NAMES[category])]
        records.append(
            {
                "item_id": str(i),
                "name": name,
                "category": category,
                "price": round(5 + (i * 3.17) % 95, 2),
                "quantity": (i % 7) + 1,
                "event_time": (base_time + timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
    return records


def write_csv(path: Path, records: list[dict]) -> None:
    fieldnames = ["item_id", "name", "category", "price", "quantity", "event_time"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate sample pipeline input files")
    parser.add_argument("--count", type=int, default=100, help="Number of records")
    parser.add_argument("--format", choices=["csv", "jsonl"], default="csv")
    parser.add_argument("--output", type=Path, default=Path("data/sample.csv"))
    args = parser.parse_args()

    if args.format == "jsonl" and args.output.suffix != ".jsonl":
        args.output = args.output.with_suffix(".jsonl")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    records = generate_records(args.count)

    if args.format == "csv":
        write_csv(args.output, records)
    else:
        write_jsonl(args.output, records)

    print(f"Wrote {len(records)} records to {args.output}")


if __name__ == "__main__":
    main()
