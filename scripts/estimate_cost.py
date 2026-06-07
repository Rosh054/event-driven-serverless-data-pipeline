#!/usr/bin/env python3
"""Estimate AWS cost for the serverless pipeline based on record volume.

Uses published US East (N. Virginia) pricing as defaults. Override with CLI flags
or environment variables after measuring real invocation counts from CloudWatch.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class PricingAssumptions:
    lambda_request_per_million: float = 0.20
    lambda_gb_second: float = 0.0000166667
    sqs_request_per_million: float = 0.40
    dynamodb_write_per_million: float = 1.25
    dynamodb_read_per_million: float = 0.25
    s3_put_per_1000: float = 0.005
    s3_get_per_1000: float = 0.0004
    api_request_per_million: float = 1.00


def estimate_cost(records: int, assumptions: PricingAssumptions) -> dict:
    """Return a cost breakdown for processing `records` through the pipeline."""

    ingest_invocations = max(1, records // 100)
    process_invocations = records
    read_invocations = max(1, records // 50)

    ingest_lambda = ingest_invocations * assumptions.lambda_request_per_million / 1_000_000
    ingest_lambda += ingest_invocations * 0.25 * assumptions.lambda_gb_second

    process_lambda = process_invocations * assumptions.lambda_request_per_million / 1_000_000
    process_lambda += process_invocations * 0.128 * assumptions.lambda_gb_second

    read_lambda = read_invocations * assumptions.lambda_request_per_million / 1_000_000
    read_lambda += read_invocations * 0.128 * assumptions.lambda_gb_second

    sqs = records * 2 * assumptions.sqs_request_per_million / 1_000_000
    dynamo_writes = records * assumptions.dynamodb_write_per_million / 1_000_000
    dynamo_reads = read_invocations * assumptions.dynamodb_read_per_million / 1_000_000
    s3 = assumptions.s3_put_per_1000 / 1000 + records * assumptions.s3_get_per_1000 / 1000
    api = read_invocations * assumptions.api_request_per_million / 1_000_000

    total = ingest_lambda + process_lambda + read_lambda + sqs + dynamo_writes + dynamo_reads + s3 + api

    return {
        "records": records,
        "estimated_total_usd": round(total, 6),
        "cost_per_1000_records_usd": round(total / records * 1000, 6) if records else 0,
        "cost_per_million_records_usd": round(total / records * 1_000_000, 4) if records else 0,
        "breakdown_usd": {
            "ingest_lambda": round(ingest_lambda, 6),
            "process_lambda": round(process_lambda, 6),
            "read_lambda": round(read_lambda, 6),
            "sqs": round(sqs, 6),
            "dynamodb_writes": round(dynamo_writes, 6),
            "dynamodb_reads": round(dynamo_reads, 6),
            "s3": round(s3, 6),
            "api_gateway": round(api, 6),
        },
        "assumptions": {
            "ingest_invocations": ingest_invocations,
            "process_invocations": process_invocations,
            "read_invocations": read_invocations,
            "region_pricing": "us-east-1 list prices (approximate)",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Estimate pipeline AWS cost")
    parser.add_argument("--records", type=int, default=1000, help="Records processed")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    result = estimate_cost(args.records, PricingAssumptions())

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print(f"Records: {result['records']:,}")
    print(f"Estimated total: ${result['estimated_total_usd']:.6f}")
    print(f"Cost per 1,000 records: ${result['cost_per_1000_records_usd']:.6f}")
    print(f"Cost per 1 million records: ${result['cost_per_million_records_usd']:.4f}")
    print("\nBreakdown:")
    for key, value in result["breakdown_usd"].items():
        print(f"  {key}: ${value:.6f}")


if __name__ == "__main__":
    main()
