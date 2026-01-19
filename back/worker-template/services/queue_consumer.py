"""Queue consumer for processing job messages.

This module provides a background consumer that:
1. Polls Azure Queue Storage for job messages
2. Processes each job using the job processor
3. Updates job status in database
4. Handles retries and idempotency

Customize the _process_job method for your domain-specific logic.
"""

import asyncio
from datetime import UTC, datetime
from typing import Any

import structlog
from project_shared import delete_message, get_queue_name, receive_message
from project_shared.constants import SyncJobStatus, BatchStatus

from config import get_settings
from database import get_database, SYNC_JOBS, SYNC_BATCHES

logger = structlog.get_logger(__name__)

# Configuration
MAX_RETRIES = 3
POLL_INTERVAL_SECONDS = 5  # When queue is empty
VISIBILITY_TIMEOUT = 300  # 5 minutes

# Terminal statuses - don't process if already in one of these
TERMINAL_STATUSES = {
    SyncJobStatus.COMPLETED.value,
    SyncJobStatus.FAILED.value,
    SyncJobStatus.CANCELLED.value,
}


class QueueConsumer:
    """Background consumer for processing queue messages."""

    def __init__(self, process_type: str):
        """Initialize consumer for a specific process type.

        Args:
            process_type: Process type (must match a key in QUEUE_NAMES)
        """
        self.process_type = process_type
        self.queue_name = get_queue_name(process_type)
        self._running = False
        self._settings: Any = None

    async def start(self):
        """Start consuming messages from the queue."""
        self._running = True
        self._settings = get_settings()

        logger.info(
            "Queue consumer started",
            queue=self.queue_name,
            process_type=self.process_type,
            operation="queue_consumer_start",
        )

        while self._running:
            try:
                await self._process_next_message()
            except asyncio.CancelledError:
                logger.info("Queue consumer cancelled", operation="queue_consumer_cancelled")
                break
            except Exception as e:
                logger.error(
                    "Queue consumer error",
                    error=str(e),
                    operation="queue_consumer_error",
                    exc_info=True,
                )
                # Wait before retrying
                await asyncio.sleep(POLL_INTERVAL_SECONDS)

    def stop(self):
        """Stop the consumer gracefully."""
        self._running = False
        logger.info("Queue consumer stopping", operation="queue_consumer_stop")

    async def _process_next_message(self):
        """Process the next message from the queue."""
        result = await receive_message(
            self.queue_name,
            visibility_timeout=VISIBILITY_TIMEOUT,
        )

        if not result:
            # No messages, wait before polling again
            await asyncio.sleep(POLL_INTERVAL_SECONDS)
            return

        raw_message, content = result
        job_id = content.get("job_id")
        tenant_id = content.get("tenant_id")
        batch_id = content.get("batch_id")

        logger.info(
            "Processing queue message",
            job_id=job_id,
            tenant_id=tenant_id,
            batch_id=batch_id,
            dequeue_count=raw_message.dequeue_count,
            operation="queue_message_received",
        )

        try:
            # Check max retries
            if raw_message.dequeue_count > MAX_RETRIES:
                logger.warning(
                    "Max retries exceeded",
                    job_id=job_id,
                    dequeue_count=raw_message.dequeue_count,
                    operation="job_max_retries_exceeded",
                )
                await self._fail_job(
                    job_id=job_id,
                    batch_id=batch_id,
                    error_message=f"Max retries exceeded after {MAX_RETRIES} attempts",
                )
                await delete_message(self.queue_name, raw_message)
                return

            # Process the job
            await self._process_job(job_id, batch_id, tenant_id, content)

            # Delete message on success
            await delete_message(self.queue_name, raw_message)

        except KeyError as e:
            # Invalid message format - fail immediately, don't retry
            logger.error(
                "Invalid message format",
                job_id=job_id,
                error=str(e),
                operation="queue_message_invalid_format",
                exc_info=True,
            )
            await self._fail_job(
                job_id=job_id,
                batch_id=batch_id,
                error_message=f"Invalid message format: missing key {e}",
            )
            await delete_message(self.queue_name, raw_message)

        except Exception as e:
            logger.error(
                "Job processing failed",
                job_id=job_id,
                error=str(e),
                operation="job_processing_failed",
                exc_info=True,
            )
            # Check if we should retry or fail permanently
            if raw_message.dequeue_count >= MAX_RETRIES:
                await self._fail_job(
                    job_id=job_id,
                    batch_id=batch_id,
                    error_message=f"Failed after {raw_message.dequeue_count} attempts: {e}",
                )
                await delete_message(self.queue_name, raw_message)
            # Otherwise, message will reappear after visibility timeout for retry

    async def _process_job(
        self,
        job_id: str,
        batch_id: str,
        tenant_id: str,
        message_content: dict,
    ):
        """Process a single job.

        This method:
        1. Fetches the job from DB
        2. Checks idempotency (skip if already processed)
        3. Updates status to RUNNING
        4. Executes the job logic (CUSTOMIZE THIS)
        5. Updates status to COMPLETED or FAILED

        CUSTOMIZE: Override or modify this method for your domain logic.
        """
        db = get_database()
        now = datetime.now(UTC)

        # 1. Fetch job
        job = await db[SYNC_JOBS].find_one({"_id": job_id})

        if not job:
            logger.warning(
                "Job not found",
                job_id=job_id,
                operation="job_not_found",
            )
            return  # Nothing to do, delete message

        # 2. Idempotency check - skip if already in terminal state
        current_status = job.get("status")
        if current_status in TERMINAL_STATUSES:
            logger.info(
                "Job already processed",
                job_id=job_id,
                status=current_status,
                operation="job_already_processed",
            )
            return

        # 3. Update status to RUNNING
        await db[SYNC_JOBS].update_one(
            {"_id": job_id},
            {
                "$set": {
                    "status": SyncJobStatus.RUNNING.value,
                    "started_at": now,
                    "updated_at": now,
                }
            },
        )

        # Also update batch status if this is the first job
        await db[SYNC_BATCHES].update_one(
            {"_id": batch_id, "status": BatchStatus.PENDING.value},
            {"$set": {"status": BatchStatus.RUNNING.value, "started_at": now}},
        )

        # 4. Execute job logic
        # ==============================================
        # CUSTOMIZE: Add your domain-specific logic here
        # ==============================================
        # Example:
        # item_id = message_content.get("item_id")
        # item = await db["items"].find_one({"_id": item_id})
        # result = await process_item(item)
        # records_found = result.get("found", 0)
        # records_new = result.get("new", 0)

        # Placeholder result
        records_found = 0
        records_new = 0

        logger.info(
            "Job processed",
            job_id=job_id,
            tenant_id=tenant_id,
            records_found=records_found,
            records_new=records_new,
            operation="job_processed",
        )

        # 5. Update status to COMPLETED
        completed_at = datetime.now(UTC)
        await db[SYNC_JOBS].update_one(
            {"_id": job_id},
            {
                "$set": {
                    "status": SyncJobStatus.COMPLETED.value,
                    "records_found": records_found,
                    "records_new": records_new,
                    "completed_at": completed_at,
                    "updated_at": completed_at,
                }
            },
        )

        # Update batch counters
        await self._update_batch_counters(batch_id, success=True)

        logger.info(
            "Job completed",
            job_id=job_id,
            tenant_id=tenant_id,
            operation="job_completed",
        )

    async def _fail_job(
        self,
        job_id: str | None,
        batch_id: str | None,
        error_message: str,
    ):
        """Mark a job as failed."""
        if not job_id:
            return

        db = get_database()
        now = datetime.now(UTC)

        await db[SYNC_JOBS].update_one(
            {"_id": job_id},
            {
                "$set": {
                    "status": SyncJobStatus.FAILED.value,
                    "error": error_message,
                    "completed_at": now,
                    "updated_at": now,
                }
            },
        )

        if batch_id:
            await self._update_batch_counters(batch_id, success=False)

        logger.error(
            "Job marked as failed",
            job_id=job_id,
            error_message=error_message,
            operation="job_failed",
        )

    async def _update_batch_counters(self, batch_id: str, success: bool):
        """Update batch counters after job completion."""
        db = get_database()
        now = datetime.now(UTC)

        # Increment counters
        inc_fields = {"completed_jobs": 1}
        if success:
            inc_fields["successful_jobs"] = 1
        else:
            inc_fields["failed_jobs"] = 1

        await db[SYNC_BATCHES].update_one(
            {"_id": batch_id},
            {"$inc": inc_fields},
        )

        # Check if batch is complete
        batch = await db[SYNC_BATCHES].find_one({"_id": batch_id})
        if batch and batch.get("completed_jobs", 0) >= batch.get("total_jobs", 0):
            # All jobs done - update batch status
            final_status = (
                BatchStatus.COMPLETED.value
                if batch.get("failed_jobs", 0) == 0
                else BatchStatus.FAILED.value
            )
            await db[SYNC_BATCHES].update_one(
                {"_id": batch_id},
                {
                    "$set": {
                        "status": final_status,
                        "completed_at": now,
                    }
                },
            )
            logger.info(
                "Batch completed",
                batch_id=batch_id,
                status=final_status,
                total_jobs=batch.get("total_jobs"),
                successful_jobs=batch.get("successful_jobs"),
                failed_jobs=batch.get("failed_jobs"),
                operation="batch_completed",
            )
