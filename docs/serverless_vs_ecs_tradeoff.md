# Serverless vs ECS: Architecture Trade-offs

This document supports Solutions Architect interview discussions for the event-driven serverless data pipeline in this repository.

## When serverless is better

Serverless (S3 + Lambda + SQS + DynamoDB + API Gateway) fits workloads that are:

- **Event-driven and bursty** — files arrive unpredictably; you pay only when work runs.
- **Operationally lightweight** — no cluster patching, capacity planning, or container orchestration.
- **Fast to iterate** — SAM deploys individual functions and managed services quickly.
- **Failure-isolated** — SQS buffering and DLQs isolate bad records without stopping the whole pipeline.
- **Low baseline traffic** — idle cost is near zero aside from stored objects and DynamoDB on-demand storage.

For CSV/JSONL ingestion at modest volume (thousands to low millions of records per day), this pattern is often the fastest path to production with strong reliability primitives.

## When ECS (or EKS) is better

Container platforms make sense when:

- **Sustained high throughput** — continuous processing at high RPS where reserved compute is cheaper than per-invocation Lambda pricing.
- **Long-running jobs** — tasks that exceed Lambda timeout limits or need persistent local state.
- **Custom runtime dependencies** — heavy ML libraries, GPU workloads, or OS-level packages that are awkward in Lambda layers.
- **Predictable traffic** — steady load where Fargate/EC2 capacity can be right-sized and autoscaling tuned.
- **Unified service mesh** — multiple microservices sharing networking, service discovery, and sidecars.

An ECS-based alternative might run: ALB → Fargate ingest worker → SQS → Fargate processor → DynamoDB, with similar decoupling but higher operational surface area.

## Cold starts

| Aspect | Serverless (Lambda) | ECS Fargate |
|--------|---------------------|-------------|
| Startup | Cold start on scale-from-zero (100 ms–2 s+ depending on memory/runtime) | Task launch typically seconds; min capacity can eliminate cold path |
| Mitigation | Provisioned concurrency, smaller packages, ARM64, keep-warm (cost trade-off) | Maintain minimum task count |
| Impact here | Ingest/process Lambdas run on S3/SQS events; occasional latency spike on first invoke after idle | Steady workers avoid per-file cold start but incur baseline cost |

For batch file uploads, cold starts usually affect the **first file** after idle more than steady-state throughput.

## Operational complexity

**Serverless**

- Pros: Managed scaling, no servers, built-in integration with S3/SQS/API Gateway.
- Cons: Distributed debugging across many functions, IAM per function, observability across services, CloudWatch log correlation.

**ECS**

- Pros: Familiar container ops, single long-lived process logs, flexible networking.
- Cons: Cluster/service/task definitions, image pipelines, ALB/target groups, patching, capacity, deployment strategies (blue/green, rolling).

For portfolio and interview context: serverless demonstrates **managed-service composition**; ECS demonstrates **platform engineering**.

## Scaling behavior

- **Lambda** scales concurrency automatically per invoke; SQS back-pressure naturally throttles downstream when process Lambda concurrency limits are hit.
- **ECS** scales on CPU/memory/custom metrics; you must size tasks and queue consumers explicitly.
- **DynamoDB on-demand** scales with write/read traffic; ECS processors still need idempotent writes and retry logic (same as Lambda).

SQS between ingest and process is valuable in **both** models: it decouples upload spikes from write throughput and enables retry/DLQ policies.

## Cost at low traffic

Example: 1,000 records/month, sporadic uploads.

- **Serverless**: Likely **cents per month** — a handful of Lambda invocations, SQS messages, DynamoDB writes, minimal S3 storage.
- **ECS**: **Tens of dollars minimum** if at least one Fargate task runs continuously, plus ALB hourly charges.

Serverless wins clearly at low/idle traffic.

Use `python scripts/estimate_cost.py --records 1000` for a formula-based estimate; replace assumptions with CloudWatch billing data after deployment.

## Cost at high steady traffic

Example: 10 million records/day, continuous processing.

- **Lambda**: Process Lambda invoked once per record; cost grows linearly with invocations and GB-seconds. May exceed ECS at sustained volume unless batches are large and functions are lean.
- **ECS**: Fixed task cost amortized over high throughput; often cheaper per record when utilization stays high.
- **SQS/DynamoDB**: Significant at any scale; tuning batch sizes and write patterns matters for both architectures.

Rule of thumb for interviews: **serverless optimizes for agility and variable load**; **ECS optimizes for predictable, high utilization compute**.

## Summary

| Criterion | Prefer serverless | Prefer ECS |
|-----------|-------------------|------------|
| Traffic pattern | Bursty / event-driven | Steady / high |
| Team size | Small, IaC-focused | Platform/SRE capacity |
| Latency sensitivity | Tolerates occasional cold start | Needs warm workers |
| Job duration | Minutes or less | Long-running |
| Monthly idle cost | Must be minimal | Accept baseline spend |

This project intentionally implements the **serverless** path to showcase S3 event notifications, SQS decoupling, DLQs, least-privilege IAM, and API exposure — patterns that transfer directly to hybrid designs where ECS handles heavy processing and Lambda handles edge ingestion.
