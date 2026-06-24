.PHONY: install test build deploy upload query dlq teardown validate cost

STACK_NAME ?= event-driven-serverless-data-pipeline
REGION ?= us-east-1

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements-dev.txt

test:
	.venv/bin/pytest

validate:
	sam validate --region us-east-1

build:
	sam build

deploy: build
	sam deploy --guided

upload:
	./scripts/upload_sample_file.sh data/sample.csv

query:
	./scripts/query_api.sh

dlq:
	./scripts/check_dlq.sh

cost:
	python3 scripts/estimate_cost.py --records 1000

teardown:
	sam delete --stack-name $(STACK_NAME) --region $(REGION) --no-prompts

sample-data:
	python3 scripts/generate_sample_data.py --count 100 --output data/sample.csv
