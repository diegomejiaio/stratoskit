"""Worker Service - Queue message processor.

This worker consumes messages from Azure Queue and processes them.
It runs as a FastAPI service with a background queue consumer.

Features:
- Queue-based async processing
- Idempotent processing (won't re-process completed items)
- Status tracking and error handling
- Health endpoint for monitoring

Flow:
1. Receives job_id, tenant_id from scheduler via queue
2. Fetches job details from database
3. Processes the job (customize for your domain)
4. Updates job status (completed/failed) in database
"""

import os
from contextlib import asynccontextmanager, suppress

# ============================================================
# 1. ENVIRONMENT - Must be first
# ============================================================
APP_ENV = os.getenv("APP_ENV", "dev")

# Only load dotenv in development
if APP_ENV == "dev":
    from dotenv import load_dotenv

    load_dotenv()

# ============================================================
# 2. IMPORTS - After env
# ============================================================
import asyncio
import logging

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from database import close_database, connect_database
from services.queue_consumer import QueueConsumer


# ============================================================
# 3. LOGGING SETUP
# ============================================================
def setup_logging(level: str = "INFO"):
    """Configure structured logging with structlog."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            (
                structlog.processors.JSONRenderer()
                if APP_ENV == "prod"
                else structlog.dev.ConsoleRenderer()
            ),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(message)s",
    )


setup_logging(os.getenv("LOG_LEVEL", "INFO"))
logger = structlog.get_logger(__name__)

settings = get_settings()

logger.info(
    "Worker configuration loaded",
    operation="worker_config_loaded",
    app_env=APP_ENV,
    environment=settings.environment,
)

# Global consumer instance
_queue_consumer: QueueConsumer | None = None
_consumer_task: asyncio.Task | None = None


# ============================================================
# 4. LIFESPAN - Startup and shutdown
# ============================================================
@asynccontextmanager
async def lifespan(application: FastAPI):
    """Application lifespan handler."""
    global _queue_consumer, _consumer_task

    logger.info(
        "Starting worker",
        operation="worker_startup",
        service="worker-template",
        environment=settings.environment,
    )

    # Connect to database
    await connect_database()

    # Start queue consumer in background
    # CUSTOMIZE: Change process_type to match your queue
    _queue_consumer = QueueConsumer(process_type="example_process")
    _consumer_task = asyncio.create_task(_queue_consumer.start())

    logger.info(
        "Queue consumer started in background",
        operation="queue_consumer_background_start",
    )

    logger.info(
        "Worker ready to process messages",
        operation="worker_ready",
        status="ready",
    )

    yield

    # Stop queue consumer
    if _queue_consumer:
        _queue_consumer.stop()
    if _consumer_task:
        _consumer_task.cancel()
        with suppress(asyncio.CancelledError):
            await _consumer_task

    logger.info("Queue consumer stopped", operation="queue_consumer_background_stop")

    # Cleanup database
    close_database()
    logger.info("Worker shutdown complete", operation="worker_shutdown")


# ============================================================
# 5. CREATE FASTAPI APP
# ============================================================
def create_app() -> FastAPI:
    """Create FastAPI application."""
    application = FastAPI(
        title="Worker Template",
        description="""## Worker for processing queue messages

### Features:
- Queue-based async processing
- Idempotent processing (won't re-process completed items)
- Status tracking and error handling

### Flow:
1. Receives job_id, tenant_id from scheduler via queue
2. Fetches job details from database
3. Processes the job
4. Updates job status (completed/failed) in database

### Authentication:
Internal service - secured via Azure Container Apps internal networking.
""",
        version=os.getenv("VERSION", "1.0.0"),
        docs_url="/docs" if APP_ENV == "dev" else None,
        redoc_url="/redoc" if APP_ENV == "dev" else None,
        openapi_url="/openapi.json" if APP_ENV == "dev" else None,
        lifespan=lifespan,
        openapi_tags=[
            {"name": "health", "description": "Health check endpoints"},
        ],
    )

    # ============================================================
    # 6. MIDDLEWARE
    # ============================================================
    # CORS (minimal for internal service)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ============================================================
    # 7. ROUTERS
    # ============================================================
    from api import health

    application.include_router(health.router, tags=["health"])

    return application


# ============================================================
# 8. INITIALIZATION COMPLETE
# ============================================================
app = create_app()

logger.info(
    "FastAPI application initialized",
    operation="worker_initialized",
    docs_enabled=APP_ENV == "dev",
)


# ============================================================
# 9. ENTRYPOINT
# ============================================================
if __name__ == "__main__":
    import uvicorn

    HOST = "0.0.0.0"
    PORT = 8080
    RELOAD = APP_ENV == "dev"

    logger.info(
        "Starting server",
        operation="worker_server_start",
        host=HOST,
        port=PORT,
        reload=RELOAD,
        app_env=APP_ENV,
    )

    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=RELOAD,
        log_config=None,  # Use our logging
    )
