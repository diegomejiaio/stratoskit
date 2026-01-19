"""Database connection module for BFF.

This module provides database initialization and access for the BFF service.
Uses project_shared for actual connection handling.
"""

import structlog
from project_shared import (
    close_async_database,
    get_async_database,
    init_async_database,
)

logger = structlog.get_logger(__name__)


async def connect_database():
    """Initialize database connection on startup."""
    logger.info("Connecting to database", operation="db_connect")
    await init_async_database()
    logger.info("Database connected", operation="db_connected")


def close_database():
    """Close database connection on shutdown."""
    logger.info("Closing database connection", operation="db_close")
    close_async_database()
    logger.info("Database connection closed", operation="db_closed")


def get_db():
    """Get async database instance for use in route handlers."""
    return get_async_database()
