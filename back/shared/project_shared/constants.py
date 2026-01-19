"""Shared constants and enums."""

from datetime import timedelta, timezone
from enum import Enum


# Timezone constants - customize for your region
DEFAULT_TZ = timezone(timedelta(hours=-5))  # UTC-5 (e.g., Peru, Colombia, Eastern US)

# Collection names - customize for your domain
TENANTS_COLLECTION = "tenants"
USERS_COLLECTION = "users"
SYNC_JOBS_COLLECTION = "sync_jobs"
SYNC_BATCHES_COLLECTION = "sync_batches"

# TTL configuration (for Cosmos DB TTL feature)
SYNC_JOB_TTL_DAYS = 7  # Jobs auto-delete after 7 days
SYNC_BATCH_TTL_DAYS = 30  # Batches auto-delete after 30 days


# ID prefixes - customize for your domain
ID_PREFIX_TENANT = "tnnt"
ID_PREFIX_USER = "user"
ID_PREFIX_BATCH = "batch"
ID_PREFIX_JOB = "job"


class BatchStatus(str, Enum):
    """Sync batch status states."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SyncJobStatus(str, Enum):
    """Sync job status states."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(str, Enum):
    """Execution step status states.

    Used by job tracking framework to track individual step progress.
    """

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class UserRole(str, Enum):
    """User roles within a tenant.

    - MASTER: Platform administrator, can access ALL tenants
    - ADMIN: Tenant administrator, ONE tenant only
    - MEMBER: Tenant member, ONE tenant only
    """

    MASTER = "master"
    ADMIN = "admin"
    MEMBER = "member"


class TenantStatus(str, Enum):
    """Tenant lifecycle status."""

    PENDING = "pending"  # Signup done, waiting for configuration
    ACTIVE = "active"  # Configured and operational
    SUSPENDED = "suspended"  # Account suspended (billing, policy, etc.)


class TenantUserStatus(str, Enum):
    """User status within a tenant."""

    PENDING = "pending"  # Invited but not yet accepted
    ACTIVE = "active"  # Invitation accepted, fully linked
