# Setup Guide

Complete setup instructions for the multi-tenant SaaS template.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Project Structure](#project-structure)
3. [Local Development Setup](#local-development-setup)
4. [AI Tools Setup](#ai-tools-setup)
5. [Environment Variables](#environment-variables)
6. [Database Setup](#database-setup)
7. [Authentication Setup (Clerk)](#authentication-setup-clerk)
8. [Azure Deployment](#azure-deployment)
9. [Adding New Services](#adding-new-services)
10. [Customization Guide](#customization-guide)
11. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

| Software | Version | Installation |
|----------|---------|--------------|
| Node.js | 22+ | [nodejs.org](https://nodejs.org/) or `brew install node` |
| pnpm | 9+ | `npm install -g pnpm` |
| Python | 3.12+ | [python.org](https://python.org/) or `brew install python@3.12` |
| uv | latest | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Docker | latest | [docker.com](https://docker.com/) |
| Azure CLI | latest | `brew install azure-cli` |
| Git | latest | `brew install git` |

### Optional (for Azure deployment)

| Software | Purpose |
|----------|---------|
| Bicep CLI | Included with Azure CLI |
| Azure subscription | For cloud deployment |
| Clerk account | For production authentication |

### Verify Installation

```bash
node --version      # v22.x.x
pnpm --version      # 9.x.x
python --version    # 3.12.x
uv --version        # 0.x.x
docker --version    # Docker version 27.x.x
az --version        # azure-cli 2.x.x
```

---

## Project Structure

```
.
├── AGENTS.md              # AI agent guidelines
├── README.md              # Project overview
├── SETUP.md               # This file
├── .gitignore
│
├── .opencode/             # OpenCode configuration
│   ├── agent/             # Custom agents (reviewer, planner, etc.)
│   ├── command/           # Custom commands
│   └── package.json       # OpenCode plugins
│
├── .github/               # GitHub configuration
│   ├── copilot-instructions.md  # Copilot context
│   ├── prompts/           # Reusable prompts
│   └── workflows/         # CI/CD workflows
│
├── front/                 # Next.js frontend (static export)
│   ├── src/
│   │   ├── app/           # App router pages
│   │   ├── components/    # UI components (shadcn/ui)
│   │   ├── hooks/         # TanStack Query hooks
│   │   ├── lib/           # Utilities (api, dates, env)
│   │   ├── providers/     # Context providers
│   │   └── types/         # TypeScript interfaces
│   ├── .env.example       # Environment template
│   ├── package.json
│   └── next.config.ts
│
├── back/
│   ├── shared/            # Shared Python library (project_shared)
│   │   └── project_shared/
│   │       ├── auth.py    # AuthContext dataclass
│   │       ├── constants.py # Enums (UserRole, BatchStatus, etc.)
│   │       ├── db.py      # Database connections (sync/async)
│   │       ├── exceptions.py # Custom exceptions
│   │       ├── queue.py   # Azure Queue utilities
│   │       └── utils.py   # ID generators, timezone helpers
│   │
│   ├── bff/               # Backend for Frontend (main API)
│   │   ├── api/           # API routes
│   │   ├── services/      # Business logic & dependencies
│   │   ├── main.py        # FastAPI application
│   │   ├── config.py      # Settings (pydantic-settings)
│   │   └── database.py    # Database re-exports
│   │
│   ├── scheduler/         # Cron job service (Azure Container Apps Job)
│   │   ├── tasks/         # Scheduled tasks
│   │   ├── main.py        # Click CLI application
│   │   └── config.py      # Settings
│   │
│   └── worker-template/   # Worker template for queue processing
│       ├── api/           # Health endpoint
│       ├── services/      # Queue consumer logic
│       ├── main.py        # FastAPI with background consumer
│       └── config.py      # Settings
│
├── infra/                 # Azure infrastructure (Bicep)
│   ├── main.bicep         # Main deployment (subscription-scoped)
│   ├── modules/
│   │   ├── shared.bicep   # Shared resources (Log Analytics, ACR, Cosmos DB)
│   │   └── environment.bicep # Per-env resources (Container Apps, Storage, etc.)
│   └── deploy.sh          # Deployment script
│
└── docs/                  # Documentation
    ├── architecture/      # System design docs
    │   ├── services.md    # Services architecture
    │   ├── api-design.md  # REST API conventions
    │   └── data-model.md  # MongoDB schema patterns
    └── guidelines/        # Development standards
        ├── nextjs.md      # Frontend guidelines
        ├── clerk.md       # Auth integration
        └── logging.md     # Structured logging
```

---

## Local Development Setup

### Step 1: Clone and Configure

```bash
# Clone the repository
git clone <your-repo-url>
cd <project-folder>

# Copy environment files
cp front/.env.example front/.env.local
cp back/bff/.env.example back/bff/.env
cp back/scheduler/.env.example back/scheduler/.env
cp back/worker-template/.env.example back/worker-template/.env
```

### Step 2: Install Dependencies

```bash
# Frontend
cd front
pnpm install
cd ..

# Backend services
cd back/bff && uv sync && cd ../..
cd back/scheduler && uv sync && cd ../..
cd back/worker-template && uv sync && cd ../..

# Install shared library in editable mode (for all services)
cd back/bff && uv pip install -e ../shared && cd ../..
cd back/scheduler && uv pip install -e ../shared && cd ../..
cd back/worker-template && uv pip install -e ../shared && cd ../..
```

### Step 3: Start Services

**Terminal 1 - Database (MongoDB via Docker):**
```bash
docker run -d --name mongodb -p 27017:27017 mongo:7
```

**Terminal 2 - Frontend:**
```bash
cd front
pnpm dev
# Runs on http://localhost:3000
```

**Terminal 3 - BFF API:**
```bash
cd back/bff
uv run uvicorn main:app --reload --port 8000
# Runs on http://localhost:8000
# API docs at http://localhost:8000/docs
```

**Terminal 4 - Worker (optional):**
```bash
cd back/worker-template
uv run uvicorn main:app --reload --port 8001
# Runs on http://localhost:8001
```

### Step 4: Verify Setup

```bash
# Check BFF health
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy","environment":"dev","database":"connected"}

# Check frontend
open http://localhost:3000
```

---

## AI Tools Setup

This project is configured for AI-assisted development with OpenCode, GitHub Copilot, and spec-kit.

### OpenCode

OpenCode is a CLI tool for AI-assisted coding. The project includes pre-configured agents and commands in `.opencode/`.

**Installation:**
```bash
# Install OpenCode globally
npm install -g @anthropic-ai/opencode

# Or use npx
npx @anthropic-ai/opencode
```

**Usage:**
```bash
# Start OpenCode in the project directory
opencode

# Available agents (in .opencode/agent/):
# - reviewer: Code review against project conventions
# - planner: Feature planning and architecture design
# - feature: Create and refine feature specs
# - debugger: Debug issues across services
# - infra: Azure infrastructure help
```

**Install OpenCode plugins:**
```bash
cd .opencode
bun install  # or npm install
```

### GitHub Copilot

GitHub Copilot is configured via `.github/copilot-instructions.md` which contains project conventions and guidelines.

**Setup:**
1. Install GitHub Copilot extension in your IDE (VS Code, JetBrains, etc.)
2. The extension automatically reads `.github/copilot-instructions.md`
3. Use `.github/prompts/*.prompt.md` files for specific tasks

**Available prompts (in .github/prompts/):**
- `new-feature.prompt.md` - Create feature specifications
- `conventions.prompt.md` - Project coding conventions

### spec-kit

spec-kit is a specification and planning toolkit that integrates with OpenCode and GitHub Copilot.

**Installation:**
```bash
# Install spec-kit
npx speckit init

# This will:
# - Create .specify/ directory with templates
# - Add spec-kit commands to .opencode/command/
# - Add spec-kit agents to .github/agents/
```

**After installation, follow spec-kit's own documentation for usage.**

The spec-kit workflows may change between versions, so refer to the latest spec-kit documentation for:
- Available commands (`/speckit.plan`, `/speckit.specify`, etc.)
- Workflow templates
- Constitution and checklist features

---

## Environment Variables

### Frontend (`front/.env.local`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | Yes | - | BFF API URL (e.g., `http://localhost:8000`) |
| `NEXT_PUBLIC_DEV_MODE` | No | `false` | Bypass Clerk auth in development |
| `NEXT_PUBLIC_DEV_TENANT_ID` | No | - | Mock tenant ID when DEV_MODE=true |
| `NEXT_PUBLIC_DEV_USER_ID` | No | - | Mock user ID when DEV_MODE=true |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | Prod | - | Clerk public key |
| `CLERK_SECRET_KEY` | Prod | - | Clerk secret key |
| `NEXT_PUBLIC_APP_VERSION` | No | `0.1.0` | App version for display |

### BFF (`back/bff/.env`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `APP_ENV` | No | `dev` | Environment name |
| `LOG_LEVEL` | No | `INFO` | Logging level |
| `DEV_MODE` | No | `false` | Bypass auth (NEVER in prod!) |
| `DEV_DEFAULT_TENANT` | No | - | Mock tenant when DEV_MODE=true |
| `DEV_DEFAULT_USER` | No | - | Mock user when DEV_MODE=true |
| `DEV_DEFAULT_ROLE` | No | `member` | Mock role when DEV_MODE=true |
| `DATABASE_URL` | Yes | - | MongoDB connection string |
| `DATABASE_NAME` | Yes | - | Database name |
| `KEY_VAULT_URL` | Prod | - | Azure Key Vault URL |
| `CLERK_SECRET_KEY` | Prod | - | Clerk backend secret |
| `STORAGE_ACCOUNT_NAME` | Prod | - | Azure Storage account name |
| `ENABLE_CORS` | No | `true` | Enable CORS |
| `ALLOWED_ORIGINS` | No | `[]` | CORS allowed origins (JSON array) |

### Scheduler (`back/scheduler/.env`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ENVIRONMENT` | No | `dev` | Environment name |
| `LOG_LEVEL` | No | `DEBUG` | Logging level |
| `COSMOS_CONNECTION_STRING` | Yes | - | MongoDB/Cosmos connection string |
| `DATABASE_NAME` | Yes | - | Database name |
| `STORAGE_ACCOUNT_NAME` | Prod | - | Azure Storage for queues |
| `KEY_VAULT_NAME` | Prod | - | Key Vault name |
| `KEY_VAULT_URI` | Prod | - | Key Vault URI |
| `AZURE_CLIENT_ID` | Prod | - | Managed Identity client ID |

### Worker (`back/worker-template/.env`)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ENVIRONMENT` | No | `dev` | Environment name |
| `APP_ENV` | No | `dev` | App environment |
| `LOG_LEVEL` | No | `INFO` | Logging level |
| `COSMOS_CONNECTION_STRING` | Yes | - | MongoDB/Cosmos connection string |
| `DATABASE_NAME` | Yes | - | Database name |
| `KEY_VAULT_URI` | Prod | - | Key Vault URI |
| `STORAGE_ACCOUNT_NAME` | Prod | - | Azure Storage for queues |
| `AZURE_CLIENT_ID` | Prod | - | Managed Identity client ID |
| `WORKER_CONCURRENCY` | No | `2` | Number of concurrent workers |

---

## Database Setup

### Option 1: Local MongoDB (Recommended for Development)

```bash
# Start MongoDB with Docker
docker run -d \
  --name mongodb \
  -p 27017:27017 \
  -v mongodb_data:/data/db \
  mongo:7

# Connection string for .env files:
DATABASE_URL=mongodb://localhost:27017/
DATABASE_NAME=myapp_dev

# Or for services using COSMOS_CONNECTION_STRING:
COSMOS_CONNECTION_STRING=mongodb://localhost:27017/
```

### Option 2: Azure Cosmos DB Emulator

```bash
# Start Cosmos DB Emulator with Docker
docker run -d \
  --name cosmosdb-emulator \
  -p 8081:8081 \
  -p 10251:10251 \
  -p 10252:10252 \
  -p 10253:10253 \
  -p 10254:10254 \
  mcr.microsoft.com/cosmosdb/linux/azure-cosmos-emulator

# Wait for startup (check https://localhost:8081/_explorer/index.html)

# Connection string (use --tlsAllowInvalidCertificates for local dev):
DATABASE_URL=mongodb://localhost:C2y6yDjf5/R+ob0N8A7Cgv30VRDJIWEHLM+4QDU5DE2nQ9nDuVTqobD4b8mGGyPMbIZnqyMsEcaGQy67XIw/Jw==@localhost:10255/admin?ssl=true
```

### Option 3: Azure Cosmos DB (Production)

1. Create Cosmos DB account in Azure Portal (MongoDB API, Serverless)
2. Get connection string from "Connection String" blade
3. Use connection string in environment variables

---

## Authentication Setup (Clerk)

### Development Mode (No Clerk Required)

For local development without Clerk, enable DEV_MODE:

**Frontend (`front/.env.local`):**
```bash
NEXT_PUBLIC_DEV_MODE=true
NEXT_PUBLIC_DEV_TENANT_ID=tnnt-dev-tenant
NEXT_PUBLIC_DEV_USER_ID=user_dev_001
```

**Backend (`back/bff/.env`):**
```bash
DEV_MODE=true
DEV_DEFAULT_TENANT=tnnt-dev-tenant
DEV_DEFAULT_USER=user_dev_001
DEV_DEFAULT_ROLE=master
```

### Production Setup (Clerk Required)

1. **Create Clerk Application:**
   - Go to [clerk.com](https://clerk.com) and create an account
   - Create a new application
   - Choose authentication methods (email, social, etc.)

2. **Configure Clerk:**
   - In Clerk Dashboard > Sessions, add custom claims for multi-tenancy:
   ```json
   {
     "metadata": "{{user.public_metadata}}"
   }
   ```

3. **Get API Keys:**
   - Copy "Publishable Key" (starts with `pk_`)
   - Copy "Secret Key" (starts with `sk_`)

4. **Update Environment Variables:**

   **Frontend:**
   ```bash
   NEXT_PUBLIC_DEV_MODE=false
   NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_live_xxx
   CLERK_SECRET_KEY=sk_live_xxx
   ```

   **Backend:**
   ```bash
   DEV_MODE=false
   CLERK_SECRET_KEY=sk_live_xxx
   ```

5. **Set User Metadata:**
   - When creating users, set `publicMetadata`:
   ```json
   {
     "tenant_id": "tnnt-xxx",
     "role": "admin"
   }
   ```

---

## Azure Deployment

### Prerequisites

1. Azure subscription
2. Azure CLI logged in: `az login`
3. Clerk account configured (for production)

### Step 1: Configure Deployment

Edit `infra/deploy.sh` parameters or pass them as arguments:

```bash
# Default values in deploy.sh:
ENV=dev           # Environment: dev, staging, prod
PROJECT_NAME=myapp # Your project name
LOCATION=eastus    # Azure region
```

### Step 2: Deploy Infrastructure

```bash
cd infra
chmod +x deploy.sh  # (Already done)
./deploy.sh dev myapp eastus
```

This creates:
- **Shared Resource Group (`rg-myapp-shared`):**
  - Log Analytics Workspace
  - Azure Container Registry (ACR)
  - Cosmos DB Account (Serverless, MongoDB API)

- **Environment Resource Group (`rg-myapp-dev`):**
  - Storage Account (for queues)
  - Key Vault (for secrets)
  - Container Apps Environment
  - Container App: BFF API
  - Container App: Worker
  - Container Apps Job: Scheduler
  - Static Web App: Frontend
  - Managed Identity (for secure resource access)

### Step 3: Configure Secrets in Key Vault

```bash
RESOURCE_GROUP="rg-myapp-dev"
KEY_VAULT_NAME="kv-myapp-dev"  # Check actual name in Azure Portal

# Add Clerk secret
az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name "clerk-secret-key" \
  --value "sk_live_xxx"

# Add any other secrets
az keyvault secret set \
  --vault-name $KEY_VAULT_NAME \
  --name "some-api-key" \
  --value "xxx"
```

### Step 4: Build and Deploy Containers

```bash
# Get ACR login server
ACR_NAME="acrmyappshared"  # Check actual name
az acr login --name $ACR_NAME

# Build and push BFF
cd back/bff
docker build -t $ACR_NAME.azurecr.io/bff:v1 .
docker push $ACR_NAME.azurecr.io/bff:v1

# Build and push Worker
cd ../worker-template
docker build -t $ACR_NAME.azurecr.io/worker:v1 .
docker push $ACR_NAME.azurecr.io/worker:v1

# Build and push Scheduler
cd ../scheduler
docker build -t $ACR_NAME.azurecr.io/scheduler:v1 .
docker push $ACR_NAME.azurecr.io/scheduler:v1

# Update Container Apps with new images
az containerapp update \
  --name ca-bff-dev \
  --resource-group rg-myapp-dev \
  --image $ACR_NAME.azurecr.io/bff:v1

az containerapp update \
  --name ca-worker-dev \
  --resource-group rg-myapp-dev \
  --image $ACR_NAME.azurecr.io/worker:v1

az containerapp job update \
  --name job-scheduler-dev \
  --resource-group rg-myapp-dev \
  --image $ACR_NAME.azurecr.io/scheduler:v1
```

### Step 5: Deploy Frontend

```bash
cd front
pnpm build

# Get SWA deployment token from Azure Portal
# Static Web App > Manage deployment token

az staticwebapp deploy \
  --name swa-myapp-dev \
  --resource-group rg-myapp-dev \
  --source ./out \
  --token <deployment-token>
```

---

## Adding New Services

### Adding a New Worker

1. **Copy the template:**
   ```bash
   cp -r back/worker-template back/worker-notifications
   ```

2. **Update `pyproject.toml`:**
   ```toml
   [project]
   name = "worker-notifications"
   description = "Notifications worker service"
   ```

3. **Configure queue name in `back/shared/project_shared/queue.py`:**
   ```python
   QUEUE_NAMES: dict[str, str] = {
       "notifications": "queue-notifications",
   }
   ```

4. **Update `services/queue_consumer.py`:**
   - Change `QUEUE_NAME` constant
   - Implement `process_job()` function

5. **Add to infrastructure (`infra/modules/environment.bicep`):**
   - Add new Container App resource
   - Add queue to Storage Account

### Adding a New Scheduled Task

1. **Create task file in `back/scheduler/tasks/`:**
   ```python
   # tasks/daily_cleanup.py
   import structlog
   from datetime import datetime, timedelta

   logger = structlog.get_logger(__name__)

   async def run_daily_cleanup(db) -> dict:
       """Clean up old records."""
       cutoff = datetime.utcnow() - timedelta(days=30)
       result = await db.temp_data.delete_many({"created_at": {"$lt": cutoff}})
       logger.info("Cleanup complete", deleted=result.deleted_count)
       return {"deleted": result.deleted_count}
   ```

2. **Register in `back/scheduler/main.py`:**
   ```python
   @cli.command()
   @click.pass_context
   def daily_cleanup(ctx):
       """Run daily cleanup task."""
       async def _run():
           db = await get_async_database()
           from tasks.daily_cleanup import run_daily_cleanup
           return await run_daily_cleanup(db)
       
       result = asyncio.run(_run())
       click.echo(f"Result: {result}")
   ```

3. **Configure cron schedule in Azure:**
   - Update Container Apps Job cron expression
   - Or create a new Job for different schedule

### Adding API Routes to BFF

1. **Create route file in `back/bff/api/`:**
   ```python
   # api/items.py
   from fastapi import APIRouter, Depends
   from services.auth import get_auth_context
   from project_shared.auth import AuthContext

   router = APIRouter(prefix="/v1/items", tags=["items"])

   @router.get("")
   async def list_items(auth: AuthContext = Depends(get_auth_context)):
       # tenant_id from auth ensures multi-tenant isolation
       return {"items": [], "tenant_id": auth.tenant_id}
   ```

2. **Register in `back/bff/main.py`:**
   ```python
   from api.items import router as items_router
   app.include_router(items_router)
   ```

---

## Customization Guide

### Renaming the Project

1. **Update `back/shared/pyproject.toml`:**
   ```toml
   [project]
   name = "yourproject-shared"
   ```

2. **Rename package directory:**
   ```bash
   mv back/shared/project_shared back/shared/yourproject_shared
   ```

3. **Update all imports:**
   ```python
   # Before
   from project_shared import ...
   # After
   from yourproject_shared import ...
   ```

4. **Update `infra/deploy.sh`:**
   ```bash
   PROJECT_NAME=${2:-yourproject}
   ```

### Configuring Queue Names

Edit `back/shared/project_shared/queue.py`:

```python
QUEUE_NAMES: dict[str, str] = {
    "notifications": "queue-notifications",
    "email": "queue-email",
    "data_sync": "queue-data-sync",
    "reports": "queue-reports",
}
```

### Configuring Timezone

Edit `back/shared/project_shared/utils.py`:

```python
# Change default timezone
DEFAULT_TZ = ZoneInfo("America/New_York")  # or your timezone
```

### Adding Database Collections

1. **Define schema in `docs/architecture/data-model.md`**

2. **Create indexes in BFF startup (`back/bff/main.py`):**
   ```python
   @app.on_event("startup")
   async def create_indexes():
       db = await get_async_database()
       await db.your_collection.create_index([("tenant_id", 1), ("created_at", -1)])
   ```

---

## Troubleshooting

### Common Issues

**1. "Module project_shared not found"**
```bash
# Install shared library in editable mode
cd back/bff
uv pip install -e ../shared
```

**2. "Connection refused" to MongoDB**
```bash
# Check if MongoDB is running
docker ps | grep mongo

# Start if not running
docker start mongodb
```

**3. "CORS error" in browser**
```bash
# Ensure CORS is configured in back/bff/.env
ENABLE_CORS=true
ALLOWED_ORIGINS=["http://localhost:3000"]
```

**4. "Unauthorized" errors with DEV_MODE**
```bash
# Ensure DEV_MODE is enabled in BOTH frontend and backend
# Frontend: NEXT_PUBLIC_DEV_MODE=true
# Backend: DEV_MODE=true
```

**5. Azure deployment fails**
```bash
# Check Azure CLI is logged in
az account show

# Check correct subscription
az account set --subscription <subscription-id>

# View deployment errors
az deployment sub show --name <deployment-name> --query "properties.error"
```

### Getting Help

1. Check `/docs/` for detailed architecture documentation
2. Review `AGENTS.md` for coding conventions
3. Check Azure Portal for resource-specific logs
4. Use `az containerapp logs show` for container logs

---

## Next Steps

After setup, consider:

1. **Set up AI tools** - Install OpenCode and spec-kit for AI-assisted development
2. **Create your first API route** - See "Adding API Routes to BFF"
3. **Set up CI/CD** - GitHub Actions workflows for automated deployment
4. **Configure monitoring** - Azure Application Insights integration
5. **Implement your domain** - Add your business logic and data models
6. **Enable production auth** - Configure Clerk for production use
