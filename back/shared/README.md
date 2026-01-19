# Project Shared Library

Shared models and utilities for backend services.

## Features

- Pydantic models for MongoDB/Cosmos DB documents
- Database connection utilities (sync and async)
- Azure Blob Storage utilities
- Azure Key Vault utilities for credential encryption
- Azure Queue Storage for async job processing
- Shared constants and enums

## Installation

```bash
# From project root, in a service directory (e.g., back/bff)
uv add ../shared
```

## Usage

### Database (Sync - workers/scripts)
```python
from project_shared import init_database, get_database

init_database()
db = get_database()
```

### Database (Async - FastAPI)
```python
from project_shared import init_async_database, get_async_database, close_async_database

# In lifespan
await init_async_database()

# In endpoints
db = get_async_database()
docs = await db["collection"].find({}).to_list(100)

# At shutdown
close_async_database()
```

### Auth Context
```python
from project_shared import AuthContext

auth = AuthContext(
    tenant_id="tnnt-example",
    user_id="user_123",
    role=UserRole.ADMIN,
)

if auth.can_access_tenant(target_tenant_id):
    # Allow access
    pass
```

### Queue
```python
from project_shared import send_message, receive_message, delete_message

# Send (BFF)
await send_message("my-queue", {"job_id": "job-123"})

# Receive (Worker)
result = await receive_message("my-queue")
if result:
    msg, content = result
    # process content
    await delete_message("my-queue", msg)
```
