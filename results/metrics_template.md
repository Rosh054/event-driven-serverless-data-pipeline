# Serverless Pipeline Metrics

Fill this file after deploying and running a real workload. Do not invent values.

## Deployment

- AWS region:
- Stack name:
- API Gateway URL:
- S3 bucket:
- DynamoDB table:

## Processing

- Records uploaded:
- Upload to queryable latency:
- Records processed/min:
- Failed records:
- DLQ messages:
- Lambda cold-start latency:
- Lambda warm latency:

## Cost estimate

- Cost per 1,000 records:
- Cost per 1 million records:
- Main cost drivers:

### How to collect

```bash
# Generate and upload sample data
python scripts/generate_sample_data.py --count 1000 --output data/sample.csv
./scripts/upload_sample_file.sh data/sample.csv

# Wait for pipeline to drain, then query API
time ./scripts/query_api.sh

# Check DLQ depth
./scripts/check_dlq.sh

# Cost model (adjust --records to match upload)
python scripts/estimate_cost.py --records 1000

# Lambda duration from CloudWatch (replace function name)
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Duration \
  --dimensions Name=FunctionName,Value=<process-function-name> \
  --start-time $(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
  --period 300 \
  --statistics Average Maximum \
  --extended-statistics p50 p95
```
