"""Parse CSV and JSONL input files into record dictionaries."""

from __future__ import annotations

import csv
import io
import json
from typing import Iterator


REQUIRED_FIELDS = ("item_id", "name", "category", "price", "quantity", "event_time")
SUPPORTED_EXTENSIONS = {".csv", ".jsonl"}


def detect_format(key: str) -> str:
    lowered = key.lower()
    if lowered.endswith(".csv"):
        return "csv"
    if lowered.endswith(".jsonl"):
        return "jsonl"
    raise ValueError(f"Unsupported file type for key: {key}")


def parse_csv(content: str) -> Iterator[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        return
    for row_num, row in enumerate(reader, start=2):
        yield {"_row_num": row_num, **{k: (v or "").strip() for k, v in row.items()}}


def parse_jsonl(content: str) -> Iterator[dict[str, str]]:
    for row_num, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        record = json.loads(stripped)
        if not isinstance(record, dict):
            raise ValueError(f"JSONL line {row_num} is not a JSON object")
        yield {"_row_num": row_num, **{k: str(v) for k, v in record.items()}}


def parse_file_content(key: str, content: str) -> list[dict[str, str]]:
    file_format = detect_format(key)
    if file_format == "csv":
        return list(parse_csv(content))
    return list(parse_jsonl(content))
