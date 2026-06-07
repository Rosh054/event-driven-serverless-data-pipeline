from common.parser import detect_format, parse_csv, parse_file_content, parse_jsonl


def test_detect_format_csv():
    assert detect_format("data/items.csv") == "csv"


def test_detect_format_jsonl():
    assert detect_format("data/items.jsonl") == "jsonl"


def test_parse_csv(sample_csv):
    rows = list(parse_csv(sample_csv))
    assert len(rows) == 2
    assert rows[0]["item_id"] == "1"
    assert rows[0]["name"] == "Keyboard"


def test_parse_jsonl():
    content = '{"item_id":"1","name":"Keyboard","category":"electronics","price":"49.99","quantity":"2","event_time":"2026-01-01T10:00:00Z"}\n'
    rows = list(parse_jsonl(content))
    assert len(rows) == 1
    assert rows[0]["category"] == "electronics"


def test_parse_file_content_csv(sample_csv):
    rows = parse_file_content("uploads/sample.csv", sample_csv)
    assert len(rows) == 2
