"""Project shared library for multi-service reuse.

This package provides:
- Pydantic models for MongoDB/Cosmos DB documents
- Database connection utilities (sync and async)
- Azure Queue Storage utilities for async job processing
- Shared constants and enums
- Authentication context

Usage (sync - workers/scripts):
    from project_shared import init_database, get_database

    init_database()
    db = get_database()

Usage (async - FastAPI):
    from project_shared import init_async_database, get_async_database, close_async_database

    # In lifespan
    await init_async_database()

    # In endpoints
    db = get_async_database()
    docs = await db["collection"].find({}).to_list(100)

Usage (Auth Context):
    from project_shared import AuthContext, UserRole

    auth = AuthContext(
        tenant_id="tnnt-example",
        user_id="user_123",
        role=UserRole.ADMIN,
    )

    if auth.can_access_tenant(target_tenant_id):
        # Allow access
        pass
"""

from project_shared.auth import AuthContext
from project_shared.constants import (
    DEFAULT_TZ,
    UserRole,
    TenantStatus,
    TenantUserStatus,
    BatchStatus,
    SyncJobStatus,
    StepStatus,
    ID_PREFIX_TENANT,
    ID_PREFIX_USER,
    ID_PREFIX_BATCH,
    ID_PREFIX_JOB,
    TENANTS_COLLECTION,
    USERS_COLLECTION,
    SYNC_JOBS_COLLECTION,
    SYNC_BATCHES_COLLECTION,
)
from project_shared.db import (
    # Sync (workers/scripts)
    close_database,
    get_database,
    init_database,
    # Async (FastAPI)
    close_async_database,
    get_async_database,
    init_async_database,
)
from project_shared.exceptions import (
    CredentialsError,
    DateParseError,
    ServiceError,
)
from project_shared.queue import (
    delete_message,
    get_queue_client,
    get_queue_length,
    get_queue_name,
    receive_message,
    send_message,
    send_messages_batch,
)
from project_shared.utils import (
    calculate_progress,
    format_datetime_utc,
    generate_batch_id,
    generate_id,
    generate_job_id,
)

__all__ = [
    # Auth
    "AuthContext",
    # Constants
    "DEFAULT_TZ",
    "UserRole",
    "TenantStatus",
    "TenantUserStatus",
    "BatchStatus",
    "SyncJobStatus",
    "StepStatus",
    # ID Prefixes
    "ID_PREFIX_TENANT",
    "ID_PREFIX_USER",
    "ID_PREFIX_BATCH",
    "ID_PREFIX_JOB",
    # Collection names
    "TENANTS_COLLECTION",
    "USERS_COLLECTION",
    "SYNC_JOBS_COLLECTION",
    "SYNC_BATCHES_COLLECTION",
    # Exceptions
    "DateParseError",
    "CredentialsError",
    "ServiceError",
    # Utils
    "format_datetime_utc",
    "generate_id",
    "generate_batch_id",
    "generate_job_id",
    "calculate_progress",
    # Database - Sync
    "init_database",
    "get_database",
    "close_database",
    # Database - Async
    "init_async_database",
    "get_async_database",
    "close_async_database",
    # Queue
    "get_queue_client",
    "get_queue_name",
    "send_message",
    "send_messages_batch",
    "receive_message",
    "delete_message",
    "get_queue_length",
]

__version__ = "0.1.0"
