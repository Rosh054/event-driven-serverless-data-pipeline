# Local Cost Model (Zero AWS Deployment)

This file records **estimated** AWS costs from `scripts/estimate_cost.py`.
It does **not** represent live deployment billing.

## Validation performed (no AWS account required)

| Check | Command | Purpose |
|-------|---------|---------|
| Unit tests | `pytest` | 19 tests with moto mocks |
| SAM lint | `sam validate --lint` | Infrastructure template validation |
| SAM build | `sam build` | Local packaging of Lambda artifacts |

## Cost estimates (us-east-1 list-price model)

| Volume | Estimated total | Per-unit cost |
|--------|-----------------|---------------|
| 1,000 records | $0.004904 | $0.004904 / 1K records |
| 1,000,000 records | $4.9037 | $4.90 / million records |

### Breakdown (1,000 records)

| Component | Estimated cost |
|-----------|----------------|
| ingest_lambda | $0.000044 |
| process_lambda | $0.002333 |
| read_lambda | $0.000047 |
| sqs | $0.000800 |
| dynamodb_writes | $0.001250 |
| dynamodb_reads | $0.000005 |
| s3 | $0.000405 |
| api_gateway | $0.000020 |

## How to reproduce

```bash
python scripts/estimate_cost.py --records 1000
python scripts/estimate_cost.py --records 1000000
```

## What is not claimed

- Live AWS deployment metrics
- Upload-to-query latency from production
- DLQ depth under real load

Fill `results/metrics_template.md` only after an optional `sam deploy` and real workload.
