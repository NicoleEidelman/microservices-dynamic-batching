import json
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis
import structlog

from common.schemas import JobCreate, JobOut
from common.db import get_session
from common.models import Job
from common.settings import settings

router = APIRouter(prefix="/jobs", tags=["jobs"])
log = structlog.get_logger()

@router.post("", response_model=JobOut, status_code=201)
async def create_job(
    body: JobCreate,
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new job and enqueue it for processing.
    Implements idempotency - if job_id exists, returns existing job.
    """
    # Check if job already exists (idempotency)
    result = await session.execute(select(Job).where(Job.id == body.id))
    existing = result.scalar_one_or_none()
    
    if existing:
        log.info("job_already_exists", job_id=body.id)
        return existing

    # Create new job
    job = Job(id=body.id, payload=body.payload, status="queued")
    session.add(job)
    await session.commit()
    await session.refresh(job)

    # Enqueue to Redis
    r = redis.from_url(settings.redis_url, decode_responses=True)
    await r.lpush(settings.queue_name, json.dumps({"job_id": body.id}))
    
    log.info("job_created_and_enqueued", job_id=body.id)
    
    return job

@router.get("/{job_id}", response_model=JobOut)
async def get_job(
    job_id: str,
    session: AsyncSession = Depends(get_session)
):
    """Get job status and result"""
    result = await session.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return job