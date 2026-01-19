"""BFF - Backend for Frontend Service"""

import os
from contextlib import asynccontextmanager

# ============================================================
# 1. ENVIRONMENT - Must be first
# ============================================================
APP_ENV = os.getenv("APP_ENV", "dev")

# Only load dotenv in development
if APP_ENV == "dev":
    from dotenv import load_dotenv

    load_dotenv()

# ============================================================
# 2. IMPORTS - After env (noqa: E402 because dotenv must load first)
# ============================================================
import logging  # noqa: E402

import structlog  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.openapi.utils import get_openapi  # noqa: E402

from api import health  # noqa: E402
from config import get_settings  # noqa: E402
from database import close_database, connect_database  # noqa: E402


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
    "Application configuration loaded",
    operation="bff_config_loaded",
    app_env=APP_ENV,
)


# ============================================================
# 4. LIFESPAN - Startup and shutdown
# ============================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Starting BFF service", operation="bff_startup", env=settings.app_env)

    # DEV_MODE warning - critical security notice
    if settings.dev_mode:
        logger.warning(
            "DEV_MODE ENABLED - Authentication is bypassed!",
            operation="dev_mode_warning",
            dev_mode=True,
            default_tenant=settings.dev_default_tenant,
            default_user=settings.dev_default_user,
            default_role=settings.dev_default_role,
        )
        if settings.app_env not in ("dev", "local"):
            logger.critical(
                "DEV_MODE is enabled in non-dev environment! This is a security risk!",
                operation="dev_mode_security_alert",
                env=settings.app_env,
            )

    await connect_database()

    logger.info("Application ready to receive requests", operation="bff_ready", status="ready")

    yield

    logger.info("Shutting down BFF service", operation="bff_shutdown")
    close_database()
    logger.info("Application shutdown complete", operation="bff_shutdown_complete")


# ============================================================
# 5. CREATE FASTAPI APP
# ============================================================
def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title="API",
        description="""## Backend for Frontend

### Authentication:
All endpoints require a valid JWT token from Clerk.
The `Authorization: Bearer <token>` header is required.

### Security:
- Database connection via Managed Identity
- Storage with RBAC (no exposed secrets)
""",
        version=os.getenv("VERSION", "1.0.0"),
        docs_url="/docs" if APP_ENV == "dev" else None,
        redoc_url="/redoc" if APP_ENV == "dev" else None,
        openapi_url="/openapi.json" if APP_ENV == "dev" else None,
        lifespan=lifespan,
        openapi_tags=[
            {"name": "Health", "description": "Health check endpoints"},
        ],
        swagger_ui_parameters={"persistAuthorization": True},
    )

    # Custom OpenAPI schema with Bearer authentication
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        openapi_schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
            tags=app.openapi_tags,
        )
        openapi_schema["components"]["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "Enter your JWT token (without 'Bearer ' prefix)",
            }
        }
        # Apply security globally to all endpoints
        openapi_schema["security"] = [{"BearerAuth": []}]
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]

    # ============================================================
    # 6. MIDDLEWARE - Order matters (LIFO)
    # ============================================================
    # CORS last (executes first)
    if settings.enable_cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.allowed_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # ============================================================
    # 7. ROUTERS
    # ============================================================
    app.include_router(health.router, tags=["Health"])
    # Add your routers here:
    # app.include_router(tenants.router, prefix="/api/v1/tenants", tags=["Tenants"])

    return app


# ============================================================
# 8. INITIALIZATION COMPLETE
# ============================================================
app = create_app()

logger.info(
    "FastAPI application initialized",
    operation="bff_initialized",
    cors_enabled=settings.enable_cors,
    docs_enabled=APP_ENV == "dev",
)


# ============================================================
# 9. ENTRYPOINT
# ============================================================
if __name__ == "__main__":
    import uvicorn

    HOST = "0.0.0.0"
    PORT = 8000
    RELOAD = APP_ENV == "dev"

    logger.info(
        "Starting server",
        operation="bff_server_start",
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
