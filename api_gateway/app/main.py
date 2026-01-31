from fastapi import FastAPI
from common.logging_conf import setup_logging
from app.middleware.logging import logging_middleware
from app.routes.health import router as health_router
from app.routes.jobs import router as jobs_router
from app.routes.metrics import router as metrics_router

log = setup_logging("api-gateway")

app = FastAPI(
    title="API Gateway",
    description="Microservices demo with dynamic batching",
    version="1.0.0"
)

# Middleware
app.middleware("http")(logging_middleware)

# Routes
app.include_router(health_router)
app.include_router(jobs_router)
app.include_router(metrics_router)

@app.on_event("startup")
async def startup():
    log.info("api_gateway_started")