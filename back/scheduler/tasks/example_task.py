"""Example scheduled task - template for creating batch jobs.

This task demonstrates the standard scheduler pattern:
1. Queries all active tenants
2. For each tenant, finds items to process
3. Creates a sync_batch and sync_jobs
4. Enqueues messages to Azure Queue for worker processing

Copy this file and customize for your domain-specific tasks.
"""

from datetime import datetime, timedelta, timezone

import structlog

from project_shared import (
    init_async_database,
    get_async_database,
    send_message,
    get_queue_name,
    generate_batch_id,
    generate_job_id,
)
from project_shared.constants import (
    BatchStatus,
    SyncJobStatus,
    SYNC_BATCH_TTL_DAYS,
    SYNC_JOB_TTL_DAYS,
)

logger = structlog.get_logger()

# Process type for this task - must match a key in QUEUE_NAMES
# Update this and add corresponding entry in project_shared/queue.py QUEUE_NAMES
PROCESS_TYPE = "example_process"


async def run_example_task(
    tenant_id: str | None = None,
    dry_run: bool = False,
) -> dict:
    """
    Main task: query tenants, create batches, enqueue jobs.

    Args:
        tenant_id: Optional specific tenant to process (for testing)
        dry_run: If True, only log what would be done without creating records

    Returns:
        dict with execution stats
    """
    started_at = datetime.now(timezone.utc)
    stats = {
        "tenants_found": 0,
        "tenants_processed": 0,
        "tenants_skipped": 0,
        "batches_created": 0,
        "total_jobs": 0,
        "dry_run": dry_run,
    }

    # Initialize database
    await init_async_database()
    db = get_async_database()

    # 1. Query tenants
    tenant_filter: dict = {"status": "active", "deleted_at": None}
    if tenant_id:
        tenant_filter["_id"] = tenant_id

    tenants = await db.tenants.find(tenant_filter).to_list(None)
    stats["tenants_found"] = len(tenants)

    logger.info(
        "Found tenants",
        count=len(tenants),
        filter=tenant_filter,
        task="example_task",
    )

    if not tenants:
        logger.warning("No active tenants found", task="example_task")
        stats["duration_ms"] = _calculate_duration_ms(started_at)
        return stats

    # 2. Process each tenant
    for tenant in tenants:
        try:
            result = await _process_tenant(db, tenant, dry_run)
            if result["skipped"]:
                stats["tenants_skipped"] += 1
                logger.info(
                    "Tenant skipped",
                    tenant_id=tenant["_id"],
                    reason=result["reason"],
                    task="example_task",
                )
            else:
                stats["tenants_processed"] += 1
                stats["batches_created"] += 1
                stats["total_jobs"] += result["jobs_count"]
        except Exception as e:
            logger.exception(
                "Tenant processing failed",
                tenant_id=tenant["_id"],
                error=str(e),
                task="example_task",
            )
            # Continue with next tenant - don't fail entire job

    stats["duration_ms"] = _calculate_duration_ms(started_at)
    return stats


async def _process_tenant(db, tenant: dict, dry_run: bool) -> dict:
    """Process single tenant: create batch and enqueue jobs.

    Args:
        db: Database instance
        tenant: Tenant document
        dry_run: If True, only log without creating records

    Returns:
        dict with processing result
    """
    tenant_id = tenant["_id"]

    # Check for active batch (pending or running)
    existing = await db.sync_batches.find_one(
        {
            "tenant_id": tenant_id,
            "process_type": PROCESS_TYPE,
            "status": {"$in": [BatchStatus.PENDING.value, BatchStatus.RUNNING.value]},
        }
    )

    if existing:
        logger.warning(
            "Batch already active, skipping",
            tenant_id=tenant_id,
            batch_id=existing["_id"],
            status=existing["status"],
            task="example_task",
        )
        return {"skipped": True, "reason": "active_batch", "jobs_count": 0}

    # Find items to process for this tenant
    # CUSTOMIZE: Change this query to match your domain
    # Example: find users, companies, orders, etc. that need processing
    items = await db.items.find(
        {
            "tenant_id": tenant_id,
            "is_active": True,
            "deleted_at": None,
            # Add your specific filters here
        }
    ).to_list(None)

    if not items:
        logger.info(
            "No items to process",
            tenant_id=tenant_id,
            task="example_task",
        )
        return {"skipped": True, "reason": "no_items", "jobs_count": 0}

    # Dry run - just log what would happen
    if dry_run:
        logger.info(
            "[DRY RUN] Would create batch",
            tenant_id=tenant_id,
            items_count=len(items),
            task="example_task",
        )
        return {"skipped": False, "jobs_count": len(items)}

    # Create batch
    now = datetime.now(timezone.utc)
    batch_id = generate_batch_id()

    batch_doc = {
        "_id": batch_id,
        "tenant_id": tenant_id,
        "process_type": PROCESS_TYPE,
        "triggered_by": "scheduler",
        "status": BatchStatus.PENDING.value,
        "total_jobs": len(items),
        "completed_jobs": 0,
        "successful_jobs": 0,
        "failed_jobs": 0,
        "cancelled_jobs": 0,
        "metrics": {
            "records_found": 0,
            "records_new": 0,
            "records_skipped": 0,
            "errors": 0,
        },
        "created_at": now,
        "started_at": None,
        "completed_at": None,
        "expires_at": now + timedelta(days=SYNC_BATCH_TTL_DAYS),
    }

    await db.sync_batches.insert_one(batch_doc)

    # Create jobs and enqueue messages
    jobs_to_insert = []
    queue_name = get_queue_name(PROCESS_TYPE)

    for item in items:
        job_id = generate_job_id()

        job_doc = {
            "_id": job_id,
            "batch_id": batch_id,
            "tenant_id": tenant_id,
            "item_id": item["_id"],  # CUSTOMIZE: Reference to processed item
            "process": PROCESS_TYPE,
            "status": SyncJobStatus.PENDING.value,
            "records_found": 0,
            "records_new": 0,
            "records_skipped": 0,
            "error": None,
            "steps": [],
            "created_at": now,
            "started_at": None,
            "completed_at": None,
            "expires_at": now + timedelta(days=SYNC_JOB_TTL_DAYS),
        }
        jobs_to_insert.append(job_doc)

        # Enqueue message for worker
        # CUSTOMIZE: Add fields needed by your worker
        message = {
            "job_id": job_id,
            "batch_id": batch_id,
            "tenant_id": tenant_id,
            "item_id": item["_id"],
            # Add more fields as needed by your worker
        }
        await send_message(queue_name, message)

    # Insert all jobs
    if jobs_to_insert:
        await db.sync_jobs.insert_many(jobs_to_insert)

    logger.info(
        "Batch created and jobs enqueued",
        tenant_id=tenant_id,
        batch_id=batch_id,
        jobs_count=len(jobs_to_insert),
        task="example_task",
    )

    return {"skipped": False, "jobs_count": len(jobs_to_insert)}


def _calculate_duration_ms(started_at: datetime) -> int:
    """Calculate duration in milliseconds."""
    return int((datetime.now(timezone.utc) - started_at).total_seconds() * 1000)
