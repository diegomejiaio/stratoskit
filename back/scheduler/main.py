"""Scheduler - Azure Container Apps Job entry point.

This is a CLI application that runs as an ACA Job (scheduled).
It queries tenants, creates batches, and enqueues jobs for processing.

Usage:
    uv run python main.py example-task [--tenant-id ID] [--dry-run]
    uv run python main.py --help

Best Practices (ACA Jobs):
- Exit code 0 = success, 1 = failure, 2 = config error
- No health endpoint needed (ACA Jobs use exit codes)
- replicaTimeout controls max execution time
- replicaRetryLimit controls retries on failure

To add a new scheduled task:
1. Create tasks/my_task.py with run_my_task() function
2. Add CLI command in this file
3. Update tasks/__init__.py
"""

import asyncio
import sys

import click
import structlog

from config import settings
from tasks.example_task import run_example_task

# Configure structlog for JSON output (ACA Log Analytics compatible)
structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(settings.LOG_LEVEL),
)

logger = structlog.get_logger()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Scheduler - Background job scheduler for scheduled tasks."""
    pass


@cli.command()
@click.option("--tenant-id", default=None, help="Process specific tenant only (for testing)")
@click.option("--dry-run", is_flag=True, help="Show what would be done without executing")
def example_task(tenant_id: str | None, dry_run: bool):
    """Example scheduled task - creates batches and enqueues jobs.

    This is a template task that demonstrates the scheduler pattern:
    1. Query active tenants from database
    2. For each tenant, create a sync_batch record
    3. Create sync_job records for each item to process
    4. Enqueue messages to Azure Queue for worker processing

    Customize this for your domain-specific scheduled tasks.
    """
    logger.info(
        "Scheduler started",
        task="example_task",
        triggered_by="scheduler",
        tenant_id=tenant_id,
        dry_run=dry_run,
        environment=settings.ENVIRONMENT,
    )

    try:
        # Validate configuration
        settings.validate()

        # Run the task
        result = asyncio.run(run_example_task(tenant_id=tenant_id, dry_run=dry_run))

        # Check results
        if result["tenants_processed"] == 0 and result["tenants_found"] > 0:
            logger.error(
                "All tenants failed to process",
                **result,
            )
            sys.exit(1)

        logger.info(
            "Scheduler completed successfully",
            **result,
        )
        sys.exit(0)

    except ValueError as e:
        # Configuration error
        logger.error("Configuration error", error=str(e))
        sys.exit(2)

    except Exception as e:
        logger.exception("Scheduler failed with unexpected error", error=str(e))
        sys.exit(1)


# Add more scheduled task commands here following the pattern above:
#
# @cli.command()
# @click.option("--tenant-id", default=None, help="Process specific tenant only")
# @click.option("--dry-run", is_flag=True, help="Show what would be done")
# def another_task(tenant_id: str | None, dry_run: bool):
#     """Description of another task."""
#     # ... implementation


if __name__ == "__main__":
    cli()
