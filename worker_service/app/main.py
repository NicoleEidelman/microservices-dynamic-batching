import asyncio
from fastapi import FastAPI
from common.logging_conf import setup_logging
from app.routes.health import router as health_router
from app.worker.consumer import worker_loop

log = setup_logging("worker-service")

app = FastAPI(title="Worker Service")

app.include_router(health_router)

@app.on_event("startup")
async def startup():
    log.info("worker_service_started")
    asyncio.create_task(worker_loop())