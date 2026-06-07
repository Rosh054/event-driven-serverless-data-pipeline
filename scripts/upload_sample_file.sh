#!/usr/bin/env bash
set -euo pipefail

STACK_NAME="${STACK_NAME:-event-driven-serverless-data-pipeline}"
REGION="${AWS_REGION:-us-east-1}"
FILE="${1:-data/sample.csv}"
S3_PREFIX="${S3_PREFIX:-uploads}"

if [[ ! -f "$FILE" ]]; then
  echo "File not found: $FILE" >&2
  echo "Generate one with: python scripts/generate_sample_data.py --count 100" >&2
  exit 1
fi

BUCKET=$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='UploadBucketName'].OutputValue" \
  --output text)

KEY="${S3_PREFIX}/$(basename "$FILE")"

echo "Uploading $FILE to s3://${BUCKET}/${KEY}"
aws s3 cp "$FILE" "s3://${BUCKET}/${KEY}" --region "$REGION"
echo "Upload complete. Ingest Lambda should trigger automatically."
