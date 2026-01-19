# Logging Guide

Structured logging for BFF, workers, and services.

---

## Quick Start

```python
import structlog
logger = structlog.get_logger(__name__)

# In services
logger.info("Entity created", 
    operation="create_entity",
    entity_id="ent-abc123", 
    tenant_id="tnnt-xxx",
    code="ENTITY001"
)

# On errors
logger.error("Sync failed", 
    operation="sync_entities",
    entity_id="ent-abc123",
    error="Invalid credentials",
    exc_info=True
)
```

Logs go to Console + Application Insights with structured JSON format.

---

## Log Levels

| Level | When to use | Visible in Production |
|-------|-------------|----------------------|
| **DEBUG** | Variables, internal flows, debugging | No |
| **INFO** | Successful operations, important business events | Yes |
| **WARNING** | Recoverable problems, failed validations | Yes |
| **ERROR** | Failures affecting current operation | Yes |
| **CRITICAL** | System compromised, requires immediate intervention | Yes + Alert |

**Rule:** In production use `LOG_LEVEL=INFO`. Only use `DEBUG` in development.

---

## Fields by Operation

| Operation | Required Fields | Optional |
|-----------|----------------|----------|
| Sync | `entity_id`, `tenant_id`, `operation` | `batch_id`, `job_id`, `duration_ms` |
| Queue | `queue_name`, `operation`, `message_id` | `dequeue_count`, `visibility_timeout` |
| API | `endpoint`, `method`, `tenant_id`, `operation` | `status_code`, `duration_ms` |

---

## Universal Pattern

```python
logger.info("Clear description",
    operation="operation_name",  # ALWAYS
    entity_id=entity_id,         # For correlation
    **additional_fields
)
```

---

## Error Logging

```python
try:
    result = await sync_entities(entity_id)
    logger.info("Entities synced successfully",
        operation="sync_entities_success",
        entity_id=entity_id,
        tenant_id=tenant_id,
        records_new=result.new_count,
        records_skipped=result.skipped_count
    )
except InvalidCredentialsError as e:
    logger.error("Credentials invalid",
        operation="sync_credentials_invalid",
        entity_id=entity_id,
        tenant_id=tenant_id,
        error_type=type(e).__name__,
        exc_info=True  # ALWAYS in except blocks
    )
    raise
except Exception as e:
    logger.error("Unexpected error during sync",
        operation="sync_entities_error",
        entity_id=entity_id,
        tenant_id=tenant_id,
        error_type=type(e).__name__,
        exc_info=True
    )
    raise
```

---

## Configuration

```python
# settings.py
import structlog
import logging

def setup_logging(level: str = "INFO"):
    structlog.configure(
        processors=[
            structlog.timestamper.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer()
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(message)s",
    )
```

---

## Examples

```python
# Sync start
logger.info("Syncing entities",
    operation="sync_start",
    entity_id="ent-abc123",
    tenant_id="tnnt-xxx",
    batch_id="batch-xyz789"
)

# Successful operation
logger.info("Data scraped",
    operation="scrape_success",
    entity_id="ent-abc123",
    tenant_id="tnnt-xxx",
    record_count=150,
    duration_ms=4500
)

# Credential error
logger.error("Login failed",
    operation="login_failed",
    entity_id="ent-abc123",
    tenant_id="tnnt-xxx",
    error_type="InvalidCredentials",
    exc_info=True
)

# Job completed
logger.info("Sync job completed",
    operation="job_completed",
    job_id="job-abc123",
    entity_id="ent-abc123",
    tenant_id="tnnt-xxx",
    status="completed",
    duration_seconds=45
)
```

---

## Checklist

- [ ] `structlog.get_logger(__name__)` - not `logging.getLogger()`
- [ ] `operation` field always present
- [ ] `tenant_id` in all multi-tenant operations
- [ ] `entity_id` in entity-level operations
- [ ] `exc_info=True` in except blocks
- [ ] NEVER log sensitive data (passwords, credentials, tokens)
- [ ] Use snake_case for field names
- [ ] Semantic ID prefixes: `ent-`, `tnnt-`, `job-`, `batch-`
- [ ] JSON format for automatic parsing

---

## Environment Variables

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `LOG_LEVEL` | Logging level | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Azure App Insights | - | Connection string from Azure Portal |

In development use `LOG_LEVEL=DEBUG` for more detail. Logs go to Console and Application Insights automatically.
