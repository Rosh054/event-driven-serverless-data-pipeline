#!/usr/bin/env bash
set -euo pipefail

STACK_NAME="${STACK_NAME:-event-driven-serverless-data-pipeline}"
REGION="${AWS_REGION:-us-east-1}"
ITEM_ID="${1:-}"

API_URL=$(aws cloudformation describe-stacks \
  --stack-name "$STACK_NAME" \
  --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='ApiEndpoint'].OutputValue" \
  --output text)

if [[ -z "$ITEM_ID" ]]; then
  echo "GET ${API_URL}/items"
  curl -sS "${API_URL}/items" | python3 -m json.tool
  echo
  echo "GET ${API_URL}/stats"
  curl -sS "${API_URL}/stats" | python3 -m json.tool
else
  echo "GET ${API_URL}/items/${ITEM_ID}"
  curl -sS "${API_URL}/items/${ITEM_ID}" | python3 -m json.tool
fi
