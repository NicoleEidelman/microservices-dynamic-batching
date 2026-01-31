# microservices-dynamic-batching

A production-ready microservices demo built around **dynamic micro-batching** — the same core optimization pattern used in GPU inference pipelines.

The system measures queue depth in real-time and adapts its batching strategy accordingly: small, fast batches under low load; large, efficient batches under high load. No static configuration, no guesswork.

---

## Architecture

```
Client
  ↓  POST /jobs
API Gateway (FastAPI :8000)
  ↓  enqueue
Redis Queue
  ↓  consume + dynamic batch
Worker Service (FastAPI :8001)
  ↓  persist
PostgreSQL
```

**API Gateway** — receives jobs, persists state to Postgres, pushes to Redis.  
**Worker** — polls Redis, measures queue depth, collects a batch, processes, writes results back.  
**Redis** — decouples ingestion from processing. The worker never blocks the API.  
**PostgreSQL** — single source of truth. Every job has a lifecycle: `queued → processing → done`.

---

## The Interesting Part: Dynamic Batching

```python
# worker/batching.py
def choose_mode(queue_len: int) -> tuple[int, int]:
    if queue_len > 50:
        return 64, 20   # high load  → big batch, 20ms window
    return 8, 5         # low load   → small batch, 5ms window
```

The worker doesn't guess. It checks `LLEN` on the Redis queue, picks a strategy, and collects messages until either the batch is full or the time window closes — whichever comes first.

This is the same trade-off that matters at the GPU level: latency vs. throughput, decided per-cycle based on actual load.

In production, swap `process_batch()` for your GPU runtime. The batching logic, state management, and observability stay exactly the same.

---

## Running It

The only dependency is Docker.

```bash
git clone https://github.com/NicoleEidelman/microservices-dynamic-batching.git
cd microservices-dynamic-batching
docker compose up --build
```

Interactive API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Testing

**Create a job:**
```bash
curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d '{"id":"job-1","payload":"hello world"}'
```

**Check result** (after ~1 second):
```bash
curl http://localhost:8000/jobs/job-1
# {"id":"job-1","payload":"hello world","status":"done","result":"HELLO WORLD"}
```

**Trigger high-load mode** — send 100 jobs rapidly and watch batch_size jump to 64 in the logs:
```bash
for /L %i in (1,1,100) do curl -X POST http://localhost:8000/jobs \
  -H "Content-Type: application/json" \
  -d "{\"id\":\"load-%i\",\"payload\":\"test %i\"}"
```

---

## Observability

Every request and batch operation is logged as structured JSON with a correlation ID:

```json
{
  "service": "worker-service",
  "event": "batch_collected",
  "batch_size": 64,
  "queue_len": 87,
  "timestamp": "2026-01-31T18:35:06Z",
  "level": "info"
}
```

Prometheus metrics are exposed at `/metrics` on both services — ready to wire into Grafana or any standard monitoring stack.

---

## Project Structure

```
├── common/                   # Shared across services
│   ├── settings.py           # Pydantic config (from .env)
│   ├── db.py                 # Async SQLAlchemy session
│   ├── models.py             # Job ORM model
│   ├── schemas.py            # Pydantic request/response DTOs
│   └── logging_conf.py       # structlog JSON setup
│
├── migrations/               # Alembic — schema versioning
│
├── api_gateway/
│   └── app/
│       ├── main.py
│       ├── middleware/       # Request logging + correlation IDs
│       └── routes/           # POST /jobs, GET /jobs/{id}, /health, /metrics
│
├── worker_service/
│   └── app/
│       ├── main.py
│       └── worker/
│           ├── batching.py   # Dynamic batch size + time window logic
│           └── consumer.py   # Redis consumer loop
│
├── docker-compose.yml
├── .env
└── README.md
```

---

## Why This Pattern Matters

The expensive part of running AI workloads isn't the compute — it's the **utilization**. A GPU sitting at 30% occupancy while waiting for the next request is wasted money. The fix isn't always "add more GPUs." Often it's "batch smarter."

| This demo | GPU equivalent |
|-----------|----------------|
| Redis queue | Work queue |
| Worker loop | Kernel launch loop |
| `queue_len > 50` | Occupancy threshold |
| batch_size 8 → 64 | Launch configuration |
| 5ms → 20ms window | Scheduling latency budget |

---

## What's Deliberately Excluded

Kept the scope tight so the core pattern is clear:

- Dead Letter Queue / retry logic
- Auth / rate limiting
- Distributed tracing (OpenTelemetry)
- Grafana dashboard

Each of these is a straightforward extension on top of what's here.

---

## Stack

FastAPI · SQLAlchemy (async) · Alembic · Redis · PostgreSQL · structlog · Prometheus · Docker Compose