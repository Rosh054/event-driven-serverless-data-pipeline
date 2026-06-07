"""API Gateway Lambda: read processed records from DynamoDB."""

from __future__ import annotations

import json
import os
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key

from common.logging_utils import StructuredLogger

logger = StructuredLogger("read_lambda")

TABLE_NAME = os.environ.get("TABLE_NAME", "ProcessedItems")
CATEGORY_INDEX = os.environ.get("CATEGORY_INDEX_NAME", "category-index")

_dynamodb = None
_table = None


def get_table():
    global _dynamodb, _table
    if _table is None:
        _dynamodb = boto3.resource("dynamodb")
        _table = _dynamodb.Table(TABLE_NAME)
    return _table


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def _response(status_code: int, body: dict[str, Any] | list[Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def list_items(limit: int = 50) -> dict[str, Any]:
    response = get_table().scan(Limit=limit)
    items = response.get("Items", [])
    return {"count": len(items), "items": items}


def get_item(item_id: str) -> dict[str, Any]:
    response = get_table().get_item(Key={"item_id": item_id})
    item = response.get("Item")
    if not item:
        return _response(404, {"error": "Item not found", "item_id": item_id})
    return _response(200, item)


def get_stats() -> dict[str, Any]:
    response = get_table().scan()
    items = response.get("Items", [])
    total_value = sum(Decimal(str(item.get("total_value", 0))) for item in items)
    categories: dict[str, int] = {}
    for item in items:
        category = item.get("category", "unknown")
        categories[category] = categories.get(category, 0) + 1
    return _response(
        200,
        {
            "total_items": len(items),
            "total_value": total_value,
            "categories": categories,
        },
    )


def list_by_category(category: str, limit: int = 50) -> dict[str, Any]:
    response = get_table().query(
        IndexName=CATEGORY_INDEX,
        KeyConditionExpression=Key("category").eq(category),
        Limit=limit,
    )
    items = response.get("Items", [])
    return _response(200, {"count": len(items), "category": category, "items": items})


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    try:
        method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method")
        path = event.get("path") or event.get("rawPath", "")
        path_params = event.get("pathParameters") or {}
        query_params = event.get("queryStringParameters") or {}

        logger.info("api_request", method=method, path=path)

        if method == "GET" and path.endswith("/stats"):
            return get_stats()

        if method == "GET" and path.endswith("/items"):
            category = query_params.get("category") if query_params else None
            if category:
                return list_by_category(category)
            return _response(200, list_items())

        if method == "GET" and "item_id" in path_params:
            return get_item(path_params["item_id"])

        return _response(404, {"error": "Not found", "path": path})
    except Exception as exc:
        logger.error("read_handler_error", error=str(exc))
        return _response(500, {"error": "Internal server error"})
