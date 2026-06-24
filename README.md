# Event-Driven Serverless Data Processing Pipeline

An AWS serverless data pipeline that ingests CSV/JSONL files from S3, validates and transforms records through decoupled Lambda functions and SQS, persists results to DynamoDB, and exposes processed data through API Gateway.

| | |
|---|---|
| **IaC** | AWS SAM |
| **Runtime** | Python 3.11 (ARM64) |
| **Status** | Unit tests pass locally; deploy to AWS to collect real metrics |

---

## Architecture

```text
Client uploads file
        |
        v
   S3 bucket  ---- event notification ---->  ingest_lambda
                                                    |
                                                    v
                                              SQS main queue
                                                    |
                                                    v
                                             process_lambda
                                                    |
                                                    v
                                          DynamoDB (ProcessedItems)
                                                    ^
Client ----> API Gateway ----> read_lambda ----------+

Failed messages (after max receives) --> SQS DLQ
CloudWatch logs / metrics / alarms / dashboard
```

---

## Problem statement

Batch data files arrive unpredictably and must be validated, enriched, and stored for downstream querying. A tightly coupled design (S3 directly triggering synchronous writes) creates brittle failure modes and poor spike handling.

This project implements an **event-driven, decoupled pipeline** with explicit retry boundaries, dead-letter isolation, least-privilege IAM, and observability suitable for production-style serverless workloads.

---

## AWS services used

| Service | Role |
|---------|------|
| **S3** | Durable upload store; triggers ingestion on object creation |
| **Lambda** | Ingest, process, and read functions |
| **SQS** | Buffer between ingest and process; retry + DLQ |
| **DynamoDB** | Processed item store with category GSI |
| **API Gateway (HTTP API)** | REST endpoints for querying data |
| **CloudWatch** | Logs, metrics, alarms, dashboard |
| **IAM** | Least-privilege roles per Lambda |

---

## Why this architecture

1. **Decoupling** — Ingest completes quickly by enqueueing work; slow or failing writes do not block uploads.
2. **Buffering** — SQS absorbs upload spikes while process Lambda scales independently.
3. **Retry handling** — SQS visibility timeout + `maxReceiveCount` + DLQ provide structured failure recovery.
4. **Failure isolation** — Invalid rows are logged and skipped at ingest; poison messages land in the DLQ without blocking the queue.
5. **Cost awareness** — Pay-per-use components; no always-on compute for sporadic file uploads.
6. **Operational visibility** — Per-function alarms, DLQ depth alarm, and a CloudWatch dashboard.

See [docs/serverless_vs_ecs_tradeoff.md](docs/serverless_vs_ecs_tradeoff.md) for when to choose ECS instead.

---

## Event flow

1. Client uploads `*.csv` or `*.jsonl` to the S3 upload bucket under `uploads/`.
2. S3 invokes **ingest_lambda**, which reads the object, parses rows, validates fields, and sends each valid record to SQS.
3. **process_lambda** consumes SQS batches (batch size 10, partial batch failure reporting), computes `total_value = price * quantity`, and writes to DynamoDB.
4. Client calls **API Gateway** → **read_lambda** to list items, fetch by `item_id`, or retrieve aggregate stats.
5. Messages that fail processing after 3 receives move to the **DLQ** for inspection.

---

## Failure and retry behavior

| Stage | Failure | Behavior |
|-------|---------|----------|
| Ingest | Invalid row | Logged as structured warning; row skipped |
| Ingest | Unsupported file type | Lambda error; CloudWatch alarm |
| Process | Transient DynamoDB error | Message returns to queue after visibility timeout |
| Process | Permanent bad payload | Retries until `maxReceiveCount=3`, then DLQ |
| Read | Missing item | HTTP 404 |
| Read | Unhandled exception | HTTP 500; CloudWatch alarm |

SQS configuration:

- **Visibility timeout**: 60 seconds (≥ process Lambda timeout)
- **Max receive count**: 3 before DLQ redrive
- **Batch size**: 10 with `ReportBatchItemFailures`

---

## IAM least privilege

Each Lambda receives only the permissions it needs via SAM policy templates:

| Function | Permissions |
|----------|-------------|
| `ingest_lambda` | `s3:GetObject` on upload bucket; `sqs:SendMessage` on main queue |
| `process_lambda` | `sqs:ReceiveMessage/DeleteMessage` on main queue; DynamoDB write on `ProcessedItems` |
| `read_lambda` | DynamoDB read on `ProcessedItems` (including GSI) |

No wildcard admin policies. API Gateway invokes `read_lambda` via SAM-generated invoke permissions.

---

## DynamoDB schema

**Table**: `ProcessedItems`

| Attribute | Key | Description |
|-----------|-----|-------------|
| `item_id` | Partition key | Unique record identifier |
| `name` | | Item name |
| `category` | GSI hash key | Category for filtered queries |
| `price` | | Unit price |
| `quantity` | | Quantity |
| `total_value` | | Derived: price × quantity |
| `event_time` | | Source event timestamp |
| `processed_at` | GSI range key | Processing timestamp |
| `source_file` | | S3 URI of source file |

**GSI**: `category-index` on (`category`, `processed_at`) for category-filtered reads via `GET /items?category=electronics`.

---

## Local testing

No AWS account required for unit tests, SAM validation, or local builds.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
sam validate --lint
sam build
```

Tests cover CSV/JSONL parsing, validation, transformation, DynamoDB mapping, and handler behavior with **moto** mocks.

**Recruiter verification:** see [docs/VERIFICATION.md](docs/VERIFICATION.md) and [results/cost_estimate_local.md](results/cost_estimate_local.md).

---

## Deployment

### Prerequisites

- AWS CLI configured (`aws configure`)
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- Python 3.11+

### Build and deploy

```bash
cp samconfig.toml.example samconfig.toml   # optional; or use --guided once
sam build
sam deploy --guided
```

Suggested stack name: `event-driven-serverless-data-pipeline`

Capture outputs:

```bash
aws cloudformation describe-stacks \
  --stack-name event-driven-serverless-data-pipeline \
  --query 'Stacks[0].Outputs'
```

---

## Sample upload and query demo

```bash
# 1. Generate sample CSV
python scripts/generate_sample_data.py --count 100 --output data/sample.csv

# 2. Upload to S3 (triggers ingest Lambda)
chmod +x scripts/*.sh
./scripts/upload_sample_file.sh data/sample.csv

# 3. Wait ~30–60s for SQS drain, then query API
./scripts/query_api.sh
./scripts/query_api.sh 1

# 4. Inspect queues and DLQ
./scripts/check_dlq.sh
```

---

## Metrics template

After a real deployment run, fill in [results/metrics_template.md](results/metrics_template.md) with measured values. **Do not invent metrics.**

---

## Cost estimate

Use the included calculator (list-price assumptions for us-east-1):

```bash
python scripts/estimate_cost.py --records 1000
python scripts/estimate_cost.py --records 1000000 --json
```

Replace estimates with AWS Cost Explorer and CloudWatch invocation counts after deployment.

---

## Teardown

```bash
# Empty S3 bucket first (SAM delete may fail if bucket is non-empty)
BUCKET=$(aws cloudformation describe-stacks \
  --stack-name event-driven-serverless-data-pipeline \
  --query "Stacks[0].Outputs[?OutputKey=='UploadBucketName'].OutputValue" \
  --output text)
aws s3 rm "s3://${BUCKET}" --recursive

sam delete --stack-name event-driven-serverless-data-pipeline --no-prompts
```

---

## Project layout

```text
event-driven-serverless-data-pipeline/
├── template.yaml              # SAM infrastructure
├── src/
│   ├── common/                # Parser, validation, transform, logging
│   ├── ingest/                # S3-triggered ingest handler
│   ├── process/               # SQS-triggered process handler
│   └── read/                  # API Gateway read handler
├── tests/                     # pytest + moto
├── scripts/                   # Sample data, upload, query, DLQ, cost
├── docs/serverless_vs_ecs_tradeoff.md
└── results/metrics_template.md
```

---

## Resume bullet templates

Use placeholders only — fill after measuring real deployment metrics:

```text
Designed and deployed an event-driven serverless data pipeline using S3, Lambda, SQS, DynamoDB, and API Gateway, processing ___ records/min with ___ second upload-to-query latency and DLQ-based failure isolation.
```

```text
Implemented least-privilege IAM, SQS redrive policies, partial batch failure handling, and CloudWatch alarms/dashboards for a Python 3.11 SAM pipeline ingesting CSV/JSONL batch files at ___ cost per 1,000 records.
```

```text
Built decoupled ingest/process/read Lambda functions with SQS buffering and DynamoDB GSI queries, achieving ___% invalid-row skip rate at ingest and zero DLQ messages under nominal load.
```

---

## License

MIT
