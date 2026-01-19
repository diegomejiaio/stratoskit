"""Utility functions for shared library."""

import uuid
from datetime import datetime
from typing import Any


def generate_id(prefix: str) -> str:
    """Generate a prefixed unique ID.

    Args:
        prefix: ID prefix (e.g., "batch", "job", "comp")

    Returns:
        Prefixed ID like "batch-a1b2c3d4e5f6"
    """
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def generate_batch_id() -> str:
    """Generate unique batch ID."""
    return generate_id("batch")


def generate_job_id() -> str:
    """Generate unique job ID."""
    return generate_id("job")


def calculate_progress(completed: int, total: int) -> int:
    """Calculate progress percentage.

    Args:
        completed: Number of completed items
        total: Total number of items

    Returns:
        Progress as integer percentage (0-100)
    """
    if total == 0:
        return 0
    return int((completed / total) * 100)


def format_datetime_utc(dt: Any) -> str | None:
    """Format datetime to ISO 8601 with UTC timezone indicator.

    Ensures dates are always returned with 'Z' suffix so JavaScript
    correctly interprets them as UTC.

    Args:
        dt: datetime object, string, or None

    Returns:
        ISO 8601 string with Z suffix, or None if input is None

    Examples:
        >>> format_datetime_utc(datetime(2025, 1, 15, 19, 30, 0))
        '2025-01-15T19:30:00.000Z'
        >>> format_datetime_utc("2025-01-15T19:30:00")
        '2025-01-15T19:30:00Z'
        >>> format_datetime_utc(None)
        None
    """
    if dt is None:
        return None
    if isinstance(dt, datetime):
        # Format with milliseconds, then add Z
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    if isinstance(dt, str):
        # Already a string, ensure it has Z suffix
        if not dt.endswith("Z") and "+" not in dt:
            return dt + "Z"
        return dt
    return str(dt)
