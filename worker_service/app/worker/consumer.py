#microservices-demo/worker_service/app/worker/consumer.py
import asyncio
import json
from sqlalchemy import select
import redis.asyncio as redis
import structlog

from common.settings import settings
from common.db import SessionLocal
from common.models import Job
from app.worker.batching import collect_batch

log = structlog.get_logger()

async def process_batch(payloads: list[str]) -> list[str]:
    """
    Simulated batch processing.
    In production, this would call GPU runtime or other compute.
    """
    await asyncio.sleep(0.2)  # Simulate compute time
    return [p.upper() for p in payloads]

async def worker_loop():
    """
    Main worker loop:
    1. Wait for first message (blocking)
    2. Measure queue depth
    3. Collect batch dynamically
    4. Process batch
    5. Update database
    """
    r = await redis.from_url(settings.redis_url, decode_responses=True)
    log.info("worker_loop_started")

    async def pop_blocking():
        try:
            item = await r.brpop(settings.queue_name, timeout=2)
            if not item:
                return None
            _, raw = item
            return json.loads(raw)
        except Exception as e:
            log.error("pop_blocking_error", error=str(e))
            return None

    async def pop_nonblocking():
        try:
            raw = await r.rpop(settings.queue_name)
            return json.loads(raw) if raw else None
        except Exception as e:
            log.error("pop_nonblocking_error", error=str(e))
            return None

    while True:
        try:
            # Wait for first message
            first = await pop_blocking()
            if not first:
                continue

            # Measure queue and collect batch
            qlen = await r.llen(settings.queue_name)
            batch_msgs = await collect_batch(first, pop_nonblocking, qlen)
            job_ids = [m["job_id"] for m in batch_msgs]

            log.info(
                "batch_collected",
                batch_size=len(batch_msgs),
                queue_len=qlen
            )

            # Process batch
            async with SessionLocal() as session:
                # Load jobs
                result = await session.execute(select(Job).where(Job.id.in_(job_ids)))
                jobs = result.scalars().all()
                by_id = {j.id: j for j in jobs}
                ordered = [by_id[jid] for jid in job_ids if jid in by_id]

                # Mark as processing
                for j in ordered:
                    j.status = "processing"
                await session.commit()

                try:
                    # Process
                    results = await process_batch([j.payload for j in ordered])
                    
                    # Mark as done
                    for j, out in zip(ordered, results):
                        j.result = out
                        j.status = "done"
                    
                    await session.commit()
                    
                    log.info(
                        "batch_processed_successfully",
                        batch_size=len(ordered),
                        queue_len=qlen
                    )

                except Exception as e:
                    # Mark as failed
                    for j in ordered:
                        j.status = "failed"
                    await session.commit()
                    
                    log.error(
                        "batch_processing_failed",
                        error=str(e),
                        batch_size=len(ordered)
                    )

        except Exception as e:
            log.error("worker_loop_error", error=str(e))
            await asyncio.sleep(1)  # Prevent tight loop on persistent errors