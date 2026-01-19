"""Azure Queue Storage service for async job processing.

This module provides:
- Queue client initialization (Managed Identity)
- Send messages to queue
- Receive and delete messages (for workers)
- Queue name mapping by process type

Usage:
    from project_shared.queue import (
        get_queue_client,
        get_queue_name,
        send_message,
        receive_messages,
        delete_message,
    )

    # Get queue name for a process type
    queue_name = get_queue_name("my_process")

    # Send (BFF)
    await send_message(
        queue_name=queue_name,
        message={"job_id": "job-123", "batch_id": "batch-456"},
    )

    # Receive (Worker)
    result = await receive_message(queue_name)
    if result:
        msg, content = result
        process(content)
        await delete_message(queue_name, msg)
"""

import json
import os
from typing import Any

import structlog
from azure.identity import DefaultAzureCredential
from azure.storage.queue.aio import (
    QueueServiceClient as AsyncQueueServiceClient,
    QueueClient as AsyncQueueClient,
)

logger = structlog.get_logger(__name__)

# Queue names by process_type - customize for your domain
# Maps process_type (used in code) to actual Azure Queue name
QUEUE_NAMES: dict[str, str] = {
    # Add your queue mappings here, e.g.:
    # "notifications": "queue-notifications",
    # "email": "queue-email",
    # "data_sync": "queue-data-sync",
}

# Configuration
VISIBILITY_TIMEOUT = 600  # 10 minutes
MESSAGE_TTL = 604800  # 7 days in seconds

# Module-level clients (singleton pattern)
_queue_service_client: AsyncQueueServiceClient | None = None


def get_queue_name(process_type: str) -> str:
    """
    Get queue name for a process type.

    Args:
        process_type: Process type (e.g., "notifications", "email")

    Returns:
        Queue name (e.g., "queue-notifications")

    Raises:
        ValueError: If process_type is not configured in QUEUE_NAMES
    """
    if process_type not in QUEUE_NAMES:
        raise ValueError(
            f"Unknown process_type: {process_type}. "
            f"Valid types: {list(QUEUE_NAMES.keys())}. "
            f"Add mapping to QUEUE_NAMES in project_shared/queue.py"
        )
    return QUEUE_NAMES[process_type]


def _get_account_url() -> str | None:
    """Build queue account URL from storage account name."""
    account_name = os.getenv("STORAGE_ACCOUNT_NAME")
    if account_name:
        return f"https://{account_name}.queue.core.windows.net"
    return None


async def get_queue_service_client() -> AsyncQueueServiceClient | None:
    """
    Get Azure Queue Service client (singleton) using Managed Identity.

    Returns:
        AsyncQueueServiceClient or None if not configured
    """
    global _queue_service_client

    if _queue_service_client is not None:
        return _queue_service_client

    account_url = _get_account_url()

    if not account_url:
        logger.warning("Azure Queue Storage not configured - STORAGE_ACCOUNT_NAME not set")
        return None

    credential = DefaultAzureCredential()
    _queue_service_client = AsyncQueueServiceClient(
        account_url=account_url,
        credential=credential,  # type: ignore[arg-type]
    )
    logger.info("Queue service client initialized", method="managed_identity", url=account_url)
    return _queue_service_client


async def get_queue_client(queue_name: str) -> AsyncQueueClient | None:
    """
    Get a queue client for a specific queue.

    Args:
        queue_name: Name of the queue

    Returns:
        AsyncQueueClient or None if not configured
    """
    service_client = await get_queue_service_client()
    if not service_client:
        return None

    return service_client.get_queue_client(queue_name)


async def send_message(
    queue_name: str,
    message: dict[str, Any],
    visibility_timeout: int | None = None,
    time_to_live: int | None = None,
) -> str | None:
    """
    Send a message to a queue.

    Args:
        queue_name: Name of the queue
        message: Message payload (will be JSON serialized)
        visibility_timeout: Seconds before message becomes visible (default: 0)
        time_to_live: Seconds before message expires (default: 7 days)

    Returns:
        Message ID or None if failed
    """
    queue_client = await get_queue_client(queue_name)
    if not queue_client:
        logger.error("Failed to send message - queue client not available", queue=queue_name)
        return None

    try:
        message_json = json.dumps(message)
        result = await queue_client.send_message(
            message_json,
            visibility_timeout=visibility_timeout or 0,
            time_to_live=time_to_live or MESSAGE_TTL,
        )
        logger.debug(
            "Message sent to queue",
            queue=queue_name,
            message_id=result.id,
            job_id=message.get("job_id"),
        )
        return result.id
    except Exception as e:
        logger.error("Failed to send message to queue", queue=queue_name, error=str(e))
        raise


async def send_messages_batch(
    queue_name: str,
    messages: list[dict[str, Any]],
) -> list[str]:
    """
    Send multiple messages to a queue.

    Args:
        queue_name: Name of the queue
        messages: List of message payloads

    Returns:
        List of message IDs
    """
    message_ids = []
    for message in messages:
        msg_id = await send_message(queue_name, message)
        if msg_id:
            message_ids.append(msg_id)

    logger.info(
        "Batch messages sent to queue",
        queue=queue_name,
        total=len(messages),
        sent=len(message_ids),
    )
    return message_ids


async def receive_message(
    queue_name: str,
    visibility_timeout: int | None = None,
) -> tuple[Any, dict[str, Any]] | None:
    """
    Receive a single message from a queue.

    Args:
        queue_name: Name of the queue
        visibility_timeout: Seconds to hide message from other consumers

    Returns:
        Tuple of (raw_message, parsed_content) or None if no messages
    """
    queue_client = await get_queue_client(queue_name)
    if not queue_client:
        return None

    try:
        messages = queue_client.receive_messages(
            max_messages=1,
            visibility_timeout=visibility_timeout or VISIBILITY_TIMEOUT,
        )

        async for msg in messages:
            content = json.loads(msg.content)
            logger.debug(
                "Message received from queue",
                queue=queue_name,
                message_id=msg.id,
                dequeue_count=msg.dequeue_count,
                job_id=content.get("job_id"),
            )
            return (msg, content)

        return None
    except Exception as e:
        logger.error("Failed to receive message from queue", queue=queue_name, error=str(e))
        raise


async def delete_message(queue_name: str, message: Any) -> bool:
    """
    Delete a message from a queue (after successful processing).

    Args:
        queue_name: Name of the queue
        message: Raw message object from receive_message

    Returns:
        True if deleted successfully
    """
    queue_client = await get_queue_client(queue_name)
    if not queue_client:
        return False

    try:
        await queue_client.delete_message(message)
        logger.debug("Message deleted from queue", queue=queue_name, message_id=message.id)
        return True
    except Exception as e:
        logger.error("Failed to delete message", queue=queue_name, error=str(e))
        return False


async def get_queue_length(queue_name: str) -> int:
    """
    Get approximate number of messages in queue.

    Args:
        queue_name: Name of the queue

    Returns:
        Approximate message count
    """
    queue_client = await get_queue_client(queue_name)
    if not queue_client:
        return 0

    try:
        properties = await queue_client.get_queue_properties()
        return properties.approximate_message_count or 0
    except Exception as e:
        logger.error("Failed to get queue length", queue=queue_name, error=str(e))
        return 0
