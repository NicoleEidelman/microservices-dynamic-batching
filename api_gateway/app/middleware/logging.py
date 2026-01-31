import time
import uuid
from fastapi import Request
import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars

log = structlog.get_logger()

async def logging_middleware(request: Request, call_next):
    """
    Add request_id to all logs and measure request duration.
    """
    request_id = str(uuid.uuid4())[:8]
    start = time.time()

    bind_contextvars(
        request_id=request_id,
        path=request.url.path,
        method=request.method,
    )

    try:
        response = await call_next(request)
        duration_ms = int((time.time() - start) * 1000)

        log.info(
            "request_completed",
            status_code=response.status_code,
            duration_ms=duration_ms,
        )
        return response

    except Exception as e:
        log.exception("request_failed", error=str(e))
        raise

    finally:
        clear_contextvars()