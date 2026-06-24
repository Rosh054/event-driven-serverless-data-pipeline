# Verification Guide (for recruiters & interviewers)

How to **authenticate** project claims without trusting README text alone.
**No AWS account or spend required** for the checks below.

## Quick verification (~3 minutes)

```bash
git clone https://github.com/Rosh054/event-driven-serverless-data-pipeline.git
cd event-driven-serverless-data-pipeline
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
sam validate --region us-east-1
sam build
```

Expected: **19 pytest tests pass**, SAM template validates, build completes.

## What the tests cover

| Area | Evidence |
|------|----------|
| CSV/JSONL parsing | `tests/test_validation.py` |
| Ingest handler (S3 → SQS) | `tests/test_ingest_handler.py` (moto) |
| Process handler (SQS → DynamoDB) | `tests/test_process_handler.py` (moto) |
| Read handler (API → DynamoDB) | `tests/test_read_handler.py` (moto) |

## Cost model (estimated, not live billing)

| Claim | Evidence file |
|-------|----------------|
| ~$0.005 per 1,000 records | `results/cost_estimate_local.md` |
| ~$4.90 per million records | `results/cost_estimate_local.md` |

Reproduce:

```bash
python scripts/estimate_cost.py --records 1000
python scripts/estimate_cost.py --records 1000000
```

## CI authenticity

Workflow: `.github/workflows/ci.yml`

- Runs `pytest` on every push/PR
- Runs `sam validate --lint`
- Runs `sam build`
- **Does not deploy** (no AWS credentials required)

## Architecture evidence

| Component | Source |
|-----------|--------|
| S3 → Lambda → SQS → Lambda → DynamoDB | `template.yaml` |
| DLQ + redrive policy | `template.yaml` (SQS `RedrivePolicy`) |
| DynamoDB GSI (`category-index`) | `template.yaml` |
| Least-privilege IAM | SAM policy templates per function |

## What is NOT claimed without `sam deploy`

- Live API Gateway URL
- Production upload-to-query latency
- CloudWatch invocation metrics
- DLQ depth under real load

Optional deploy steps are documented in `README.md` for users with an AWS account.
