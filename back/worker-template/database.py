"""Database re-exports from project_shared.

Worker uses the shared library for all database operations.
This module provides convenient re-exports.
"""

from project_shared import (
    close_async_database,
    get_async_database,
    init_async_database,
)
from project_shared.constants import (
    TENANTS_COLLECTION,
    SYNC_BATCHES_COLLECTION,
    SYNC_JOBS_COLLECTION,
)

# Re-export with shorter names
connect_database = init_async_database
close_database = close_async_database
get_database = get_async_database

# Collection name aliases - customize for your domain
TENANTS = TENANTS_COLLECTION
SYNC_BATCHES = SYNC_BATCHES_COLLECTION
SYNC_JOBS = SYNC_JOBS_COLLECTION

__all__ = [
    "TENANTS",
    "SYNC_BATCHES",
    "SYNC_JOBS",
    "close_database",
    "connect_database",
    "get_database",
]
