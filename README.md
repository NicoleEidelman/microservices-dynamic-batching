# Microservices Demo - Dynamic Batching

## Overview

This project demonstrates a microservices architecture with **dynamic micro-batching** - a pattern commonly used in AI/GPU systems to improve resource utilization.

### Key Features

- ✅ **API Gateway** (FastAPI) - receives jobs, stores in Postgres, enqueues to Redis
- ✅ **Worker Service** - consumes from queue with dynamic batching
- ✅ **Redis Queue** - decouples ingestion from processing
- ✅ **PostgreSQL** - source of truth for job state
- ✅ **Alembic Migrations** - production-grade schema management
- ✅ **Structured Logging** (JSON) - observability ready
- ✅ **Dynamic Batching** - adjusts batch size based on load

---

## Why This Matters

In AI/GPU systems, the biggest cost savings come not from the compute itself, but from **how you feed it**.

This demo shows the same principle at the system level:
- Instead of scaling out immediately → improve utilization first
- Dynamic batching based on queue depth
- Measurement, not guesswork

**In production:** Replace `process_batch()` with your GPU runtime.

---

## Architecture
```
Client
  ↓
API Gateway (FastAPI:8000)
  ↓
Redis Queue
  ↓
Worker (FastAPI:8001, dynamic batching)
  ↓
PostgreSQL
```

### Dynamic Batching Logic

- **Low load** (queue < 50): batch_size=8, window=5ms → optimize latency
- **High load** (queue > 50): batch_size=64, window=20ms → optimize throughput

---

## Quick Start

### Prerequisites
- Docker & Docker Compose

### Run
```bash
docker compose up --build
```

### Create a Job
```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"id":"job-1","payload":"hello world"}'
```

### Check Status
```bash
curl http://localhost:8000/jobs/job-1
```

### Endpoints
- API Health: http://localhost:8000/health
- Worker Health: http://localhost:8001/health
- API Metrics: http://localhost:8000/metrics

---

## Project Structure
```
microservices-demo/
├── common/              # Shared code (models, schemas, config)
├── migrations/          # Alembic database migrations
├── api_gateway/         # API service
│   └── app/
│       ├── middleware/  # Logging, correlation IDs
│       └── routes/      # Endpoints
└── worker_service/      # Background worker
    └── app/
        └── worker/
            ├── batching.py   # Dynamic batch logic
            └── consumer.py   # Main worker loop
```

---

## What's Left Out (Intentionally)

To keep this focused, I've excluded:
- ❌ Dead Letter Queue (DLQ)
- ❌ Retry logic with exponential backoff
- ❌ Comprehensive metrics/tracing
- ❌ Authentication/authorization

These are natural next steps for production.

---

## Technical Stack

- **FastAPI** 0.115.6 - Modern async web framework
- **SQLAlchemy** 2.0.46 - Async ORM
- **Alembic** 1.13.3 - Database migrations
- **Redis** 7 - Queue/cache
- **PostgreSQL** 16 - Relational database
- **structlog** 24.4.0 - Structured logging
- **Prometheus** - Metrics (basic)

---

## Logs Example
```json
{
  "service": "api-gateway",
  "request_id": "8f9c1b7a",
  "path": "/jobs",
  "method": "POST",
  "event": "job_created_and_enqueued",
  "job_id": "job-1",
  "level": "info",
  "timestamp": "2026-01-31T12:01:22Z"
}
```

---

## Connection to GPU Systems

This pattern directly applies to GPU batch inference:

| System Level | GPU Level |
|--------------|-----------|
| Redis queue | Work queue |
| Worker | CUDA kernel |
| Batch size | Launch config |
| Latency vs throughput | Occupancy vs responsiveness |
| Dynamic batching | Adaptive scheduling |

---

## Next Steps

If this is relevant to your work, I can extend it with:
- Integration point for GPU runtime (replace `process_batch()`)
- More sophisticated scheduling (priority queues, SLA-aware batching)
- Distributed tracing (OpenTelemetry)
- Metrics dashboard (Grafana)

---

