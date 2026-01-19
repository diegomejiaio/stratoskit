# Services Architecture - Backend

> **Logical service architecture document.**  
> Defines FastAPI services, responsibilities, and communication patterns.

---

## Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                           External                                   │
│  ┌──────────┐    ┌──────────┐    ┌──────────────────────┐          │
│  │ Frontend │    │  Clerk   │    │  External APIs/      │          │
│  │ (Next.js)│    │  (Auth)  │    │  Services            │          │
│  └────┬─────┘    └────┬─────┘    └──────────┬───────────┘          │
└───────┼───────────────┼─────────────────────┼──────────────────────┘
        │               │                     │
        ▼               ▼                     │
┌─────────────────────────────────────────────┼──────────────────────┐
│                    Backend Services         │                       │
│  ┌─────────────────────────────────────┐    │                       │
│  │              BFF                     │    │                       │
│  │       (Backend for Frontend)         │◄───┘                       │
│  └──────────────┬──────────────────────┘                            │
│                 │                                                    │
│                 ▼                                                    │
│  ┌─────────────────────────────────────┐                            │
│  │          Azure Queue                 │                            │
│  └──────────────┬──────────────────────┘                            │
│                 │                                                    │
│       ┌─────────┼─────────┬─────────┐                               │
│       ▼         ▼         ▼         ▼                               │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                   │
│  │ Worker  │ │ Worker  │ │ Worker  │ │Scheduler│                   │
│  │   A     │ │   B     │ │   C     │ │ (Cron)  │                   │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘                   │
└─────────────────────────────────────────────────────────────────────┘
        │               │               │
        ▼               ▼               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         Data Layer                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐           │
│  │ Cosmos DB│  │  Blob    │  │   Key    │  │  Azure   │           │
│  │ (MongoDB)│  │ Storage  │  │  Vault   │  │  Queue   │           │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘           │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Design Principles

| Principle | Description |
|-----------|-------------|
| **Separation of concerns** | BFF orchestrates, Workers process |
| **Async-first** | Workers process in background, non-blocking |
| **Idempotency** | Repeatable operations without side effects |
| **Observability** | Structured logging, end-to-end tracing |
| **Resilience** | Retries, circuit breakers, timeouts |

---

## Services

### 1. BFF (Backend for Frontend)

**Responsibility:** Single point of contact for frontend. Orchestrates worker calls and data access.

| Aspect | Detail |
|--------|--------|
| **Port** | 8000 (local) / 8080 (cloud) |
| **Base path** | `/api/v1` |
| **Auth** | Clerk JWT (cloud) / X-Dev-Tenant header (local) |
| **Responsibilities** | Validation, authorization, orchestration |
| **Does NOT** | Heavy processing, scraping, external API calls |

**Main endpoints:**

```
/api/v1
├── /tenants                 # CRUD tenants (organizations)
├── /companies               # CRUD companies/entities
├── /sync                    # Trigger synchronization
│   └── POST /trigger
├── /batches                 # Batch tracking (admin)
├── /jobs                    # Job tracking (admin)
├── /webhooks                # External webhooks
│   └── POST /clerk          # Clerk org/user events
└── /health                  # Health check
```

---

### 2. Scheduler (ACA Jobs)

**Responsibility:** Execute scheduled tasks (cron jobs) to automate processes.

| Aspect | Detail |
|--------|--------|
| **Type** | Azure Container Apps Job (Scheduled) |
| **Cron** | Configurable in Bicep (UTC) |
| **Timeout** | 600s (10 min) |
| **Retry** | 1 (ACA built-in) |
| **Invocation** | `python main.py {task-name}` |
| **Does NOT** | Heavy processing (delegates to Workers) |

**Flow:**

1. ACA Job triggers by cron
2. Scheduler queries active tenants
3. For each tenant, queries entities with credentials
4. Creates `sync_batch` + `sync_jobs` in DB
5. Enqueues messages to Azure Queue
6. Exit 0 (Workers process async)

---

### 3. Workers

**Responsibility:** Process heavy tasks asynchronously from queue messages.

**Architecture:** Workers consume messages from Azure Queue Storage via polling. HTTP endpoints exist only for testing/debugging.

| Aspect | Detail |
|--------|--------|
| **Port** | 800X (local) / 8080 (cloud) |
| **Invocation** | `QueueConsumer` polling Azure Queue Storage |
| **Processing** | Synchronous (one job per message) |
| **Polling interval** | 5 seconds when queue empty |
| **Visibility timeout** | 10 minutes |
| **Max retries** | 3 (via dequeue_count) |

**Queue consumption:**

```python
class QueueConsumer:
    async def start(self):
        while self._running:
            message = await receive_message(self.queue_name)
            if message:
                await self._process_job(message.content)
                await delete_message(message)
            else:
                await asyncio.sleep(5)  # Poll interval
```

**Job states:**

```
[*] --> Pending: BFF creates job + enqueues message
Pending --> Running: Worker consumes message
Running --> Completed: Success
Running --> Failed: Error
Failed --> Pending: Retry (visibility timeout, if dequeue_count < 3)
Completed --> [*]
Failed --> [*]: Max retries (dequeue_count >= 3)
```

---

## Security: Credential Encryption

Sensitive credentials are encrypted using **Azure Key Vault** with RSA-OAEP-256.

**Flow:**

1. **BFF receives credentials** in `PATCH /companies/{id}/credentials`
2. **BFF encrypts** password with `encrypt_credential()` → Key Vault
3. **BFF stores** encrypted value + `encryption_key_id` in DB
4. **Worker receives** only `tenant_id` + `company_id`
5. **Worker queries** entity from DB
6. **Worker decrypts** with `decrypt_credential()` → Key Vault
7. **Worker uses** credentials

**Required RBAC:** `Key Vault Crypto Officer` role on Key Vault

---

## Service Communication

### Azure Queue Storage

```
BFF ──► 1. Creates batch + jobs ──► DB
    ──► 2. Enqueues messages ──► Azure Queue
                                     │
Azure Queue ──► 3. Consume ──► Worker
                                     │
Worker ──► 4. Process ──► External APIs
       ──► 5. Updates ──► DB
```

**Queues:** Create one queue per process type (e.g., `queue-sync-type-a`, `queue-sync-type-b`)

**Configuration:**
| Param | Value |
|-------|-------|
| Visibility timeout | 600s |
| Message TTL | 7 days |
| Max retries | 3 (`dequeue_count`) |

**Cancellation:** Worker checks `batch.status == cancelled` before processing.

---

## Project Structure

```
back/
├── shared/                        # Shared library (project-shared)
│   ├── pyproject.toml
│   └── project_shared/
│       ├── __init__.py            # Public exports
│       ├── auth.py                # AuthContext
│       ├── constants.py           # Enums, constants
│       ├── db.py                  # MongoDB (sync + async)
│       ├── exceptions.py          # Custom exceptions
│       ├── jobs.py                # Job tracking utilities
│       ├── keyvault.py            # Azure Key Vault (encrypt/decrypt)
│       ├── queue.py               # Azure Queue Storage
│       ├── storage.py             # Azure Blob Storage
│       ├── utils.py               # Helpers (IDs, dates, etc.)
│       └── models/                # Pydantic models
│
├── bff/                           # Backend for Frontend
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── dockerfile
│   ├── pyproject.toml
│   ├── api/                       # FastAPI routers
│   │   ├── companies.py
│   │   ├── tenants.py
│   │   ├── sync.py
│   │   ├── batches.py
│   │   ├── jobs.py
│   │   ├── webhooks.py
│   │   └── health.py
│   ├── services/
│   │   ├── auth.py                # Auth dependency
│   │   └── clerk_auth.py          # Clerk JWT validation
│   └── tests/
│
├── scheduler/                     # Scheduler: Cron Jobs (ACA Job)
│   ├── main.py                    # CLI entry point (click)
│   ├── config.py
│   ├── database.py
│   ├── dockerfile
│   ├── pyproject.toml
│   └── tasks/
│       ├── __init__.py
│       ├── base.py                # Base task class
│       └── sync_task.py           # Example sync task
│
└── worker-template/               # Worker Template
    ├── main.py
    ├── config.py
    ├── database.py
    ├── dockerfile
    ├── pyproject.toml
    ├── api/
    │   ├── worker.py              # POST /worker/process (testing)
    │   └── health.py
    └── services/
        ├── queue_consumer.py      # QueueConsumer (polling)
        └── processor.py           # Business logic
```

---

## Container Apps YAML (Example)

### BFF

```yaml
properties:
  configuration:
    activeRevisionsMode: Single
    ingress:
      external: true
      targetPort: 8000
      transport: http
    secrets:
      - name: database-url
        keyVaultUrl: https://<keyvault>.vault.azure.net/secrets/database-url
        identity: system
      - name: clerk-secret-key
        keyVaultUrl: https://<keyvault>.vault.azure.net/secrets/clerk-secret-key
        identity: system
  template:
    containers:
      - name: bff
        image: <acr>.azurecr.io/project/bff:latest
        resources:
          cpu: 0.5
          memory: 1Gi
        probes:
          - type: Liveness
            httpGet:
              path: /health
              port: 8000
    scale:
      minReplicas: 1
      maxReplicas: 5
      rules:
        - name: http-scaling
          http:
            metadata:
              concurrentRequests: "50"
```

### Worker

```yaml
properties:
  configuration:
    activeRevisionsMode: Single
    ingress:
      external: false              # Internal access only
      targetPort: 8001
  template:
    containers:
      - name: worker
        image: <acr>.azurecr.io/project/worker:latest
        resources:
          cpu: 1.0
          memory: 2Gi
    scale:
      minReplicas: 1
      maxReplicas: 3
```

---

## Environment Variables

### Common

```env
DATABASE_URL=mongodb://...
DATABASE_NAME=project_dev
LOG_LEVEL=INFO
KEY_VAULT_URI=https://<keyvault>.vault.azure.net/
AZURE_STORAGE_CONNECTION_STRING=...
```

### BFF Specific

```env
BFF_PORT=8000
CLERK_SECRET_KEY=sk_live_xxx
DEV_MODE=false
```

### Worker Specific

```env
WORKER_PORT=8001
MAX_CONCURRENT_JOBS=5
JOB_TIMEOUT_SECONDS=300
```

---

## Health Checks

All services expose:

```
GET /health
```

**Response:**

```json
{
  "status": "healthy",
  "service": "bff",
  "version": "1.0.0",
  "checks": {
    "database": "ok",
    "storage": "ok"
  }
}
```

---

## Deployment

### Container Apps vs AKS

| Aspect | Container Apps | AKS |
|--------|----------------|-----|
| **Definition** | Simplified YAML or Bicep | Kubernetes manifests |
| **Complexity** | Low | High |
| **Scaling** | Automatic (KEDA integrated) | Manual or with HPA |
| **Cost** | Pay-per-use | Dedicated nodes |
| **Recommendation** | ✅ For microservices | Overkill for simple services |

### CI/CD (GitHub Actions)

```yaml
name: Deploy Backend

on:
  push:
    branches: [main]
    paths:
      - 'back/**'

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Login to Azure
        uses: azure/login@v1
        with:
          creds: ${{ secrets.AZURE_CREDENTIALS }}
      
      - name: Build and push
        run: |
          az acr login --name ${{ vars.ACR_NAME }}
          docker build -t ${{ vars.ACR_NAME }}.azurecr.io/project/bff:${{ github.sha }} \
            -f back/bff/Dockerfile back/
          docker push ${{ vars.ACR_NAME }}.azurecr.io/project/bff:${{ github.sha }}
      
      - name: Deploy to Container Apps
        run: |
          az containerapp update \
            --name bff \
            --resource-group ${{ vars.RESOURCE_GROUP }} \
            --image ${{ vars.ACR_NAME }}.azurecr.io/project/bff:${{ github.sha }}
```
