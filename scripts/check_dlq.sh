#!/usr/bin/env bash
set -euo pipefail

STACK_NAME="${STACK_NAME:-event-driven-serverless-data-pipeline}"
REGION="${AWS_REGION:-us-east-1}"

DLQ_URL=$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='DeadLetterQueueUrl'].OutputValue" \
  --output text)

QUEUE_URL=$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='ProcessingQueueUrl'].OutputValue" \
  --output text)

echo "Main queue attributes:"
aws sqs get-queue-attributes \
  --queue-url "$QUEUE_URL" \
  --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible \
  --region "$REGION" \
  --output table

echo
echo "DLQ attributes:"
aws sqs get-queue-attributes \
  --queue-url "$DLQ_URL" \
  --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesDelayed \
  --region "$REGION" \
  --output table

MSG_COUNT=$(aws sqs get-queue-attributes \
  --queue-url "$DLQ_URL" \
  --attribute-names ApproximateNumberOfMessages \
  --region "$REGION" \
  --query "Attributes.ApproximateNumberOfMessages" \
  --output text)

if [[ "$MSG_COUNT" != "0" ]]; then
  echo
  echo "Sample DLQ messages (up to 5):"
  RECEIPT=$(aws sqs receive-message \
    --queue-url "$DLQ_URL" \
    --max-number-of-messages 5 \
    --visibility-timeout 0 \
    --region "$REGION" \
    --output json)
  echo "$RECEIPT" | python3 -m json.tool
fi
