# StratosKit - AI Agent Guidelines

Multi-tenant SaaS accelerator built with FastAPI, Next.js, and Azure. Opinionated stack for shipping fast with AI-assisted development.

## Project Structure

| Component | Location | Tech Stack |
|-----------|----------|------------|
| Frontend | `front/` | Next.js 16, React 19, TypeScript 5, Tailwind 4, shadcn/ui |
| BFF API | `back/bff/` | Python 3.12+, FastAPI, Motor (async MongoDB) |
| Workers | `back/wk-*/` | Python 3.12+, FastAPI, Playwright |
| Scheduler | `back/scheduler/` | Python 3.12+, Click CLI |
| Shared Lib | `back/shared/` | Python package `project-shared` |
| Infrastructure | `infra/` | Bicep (Azure IaC) |

## Build & Test Commands

### Frontend (`front/`)
```bash
pnpm install              # Install dependencies
pnpm dev                  # Development server (port 3000)
pnpm build                # Static export build
pnpm lint                 # ESLint check
```

### Backend (any service in `back/`)
```bash
uv sync                   # Install dependencies (use uv, not pip)
uv run uvicorn main:app --reload   # Dev server
uv run pytest             # Run all tests
uv run pytest tests/test_file.py   # Run single test file
uv run pytest tests/test_file.py::test_name  # Run single test
uv run pytest -k "test_pattern"    # Run tests matching pattern
uv run ruff check .       # Lint check
uv run ruff format .      # Format code
uv run mypy .             # Type check
```

### Infrastructure (`infra/`)
```bash
./deploy.sh               # Deploy Azure resources
./deploy-container.sh bff # Deploy specific container
```

## Code Style Guidelines

### Language Convention
- **Code & comments:** English
- **UI text (user-facing):** Spanish (or your target language)

### Naming Conventions

| Context | Convention | Example |
|---------|------------|---------|
| TypeScript variables | camelCase | `userData` |
| TypeScript components | PascalCase | `UserCard` |
| Python all | snake_case | `user_data` |
| Database collections | snake_case, plural | `users`, `sync_jobs` |
| IDs | Semantic prefixes | `tnnt-`, `usr-`, `job-` |

### TypeScript/React Rules
```tsx
// ALWAYS
'use client'                           // All pages are client components
import { useQuery } from '@tanstack/react-query'
const { data } = useQuery({ queryKey: ['key'], queryFn: fetchFn })

// NEVER
useEffect(() => { fetch('/api').then(setData) }, [])  // Use TanStack Query
const x: any = ...                     // Always use typed interfaces
```

- Use shadcn/ui components (never create custom if shadcn has it)
- TanStack Query for all remote data fetching
- Zod for form validation with react-hook-form
- No SSR/Server Components (static export only)

### Python Rules
```python
# ALWAYS
async def get_user(id: str) -> User | None:
    return await db.users.find_one({"_id": id})

# NEVER
def get_user(id):  # Missing types, sync
    return db.users.find_one({"_id": id})
```

- Async everywhere (Motor, httpx, never blocking calls)
- Type hints on all functions
- structlog for logging (never print statements)
- `project-shared` for common utilities (never duplicate)

### Imports (Python)
```python
# Standard library
import os
from contextlib import asynccontextmanager

# Third-party
import structlog
from fastapi import FastAPI, Depends
from motor.motor_asyncio import AsyncIOMotorClient

# Local
from config import get_settings
from services.user_service import UserService
```

### Logging
```python
import structlog
logger = structlog.get_logger(__name__)

# Always include operation and context
logger.info("User created", operation="create_user", user_id=id, tenant_id=tid)
logger.error("Failed", operation="create_user", error=str(e), exc_info=True)
```

### Error Handling
```python
# API errors return structured format
{"error": {"code": "VALIDATION_ERROR", "message": "Invalid input"}}

# HTTP codes: 400=validation, 401=no auth, 403=forbidden, 404=not found, 409=conflict

# Always use soft delete
await db.users.update_one({"_id": id}, {"$set": {"deleted_at": datetime.utcnow()}})
```

## API Conventions

- REST with `/v1` prefix
- `PATCH` for updates (not PUT)
- Cursor-based pagination: `?limit=50&cursor={last_id}`
- Response format: `{ items: [], total_count: N, next_cursor: "...", has_more: bool }`
- All queries filtered by `tenant_id` (multi-tenant isolation)

## Architecture Principles

1. **BFF Pattern**: Frontend → BFF only, BFF orchestrates workers
2. **Queue-based**: Heavy work goes to workers via Azure Queue
3. **Multi-tenant**: All queries filter by `tenant_id`
4. **Soft delete**: Never hard delete, use `deleted_at` timestamp
5. **Idempotent**: Deduplication by `message_id` in workers

## Key Documentation

| Topic | File |
|-------|------|
| API Design | `/docs/architecture/api-design.md` |
| Data Model | `/docs/architecture/data-model.md` |
| Services Architecture | `/docs/architecture/services.md` |
| Next.js Guidelines | `/docs/guidelines/nextjs.md` |
| Clerk Auth | `/docs/guidelines/clerk.md` |
| Logging | `/docs/guidelines/logging.md` |
| Infrastructure | `/docs/guidelines/infrastructure.md` |

**Always read the relevant doc before making changes.**

## Auth (Clerk)

- JWT from Clerk extracts `tenant_id`, `user_id`, `role`
- Roles: **Admin** (organization owner), **Member** (staff)
- Frontend uses `useAuth()` from Clerk (client-side only, no SSR)
- Backend validates JWT and extracts claims

## File Locations

- Feature specs: `/docs/features/{name}.md`
- Backend routes: `/back/bff/api/{name}.py`
- Frontend components: `/front/src/components/{domain}/`
- Frontend hooks: `/front/src/hooks/use-{name}.ts`

## Branch Naming

Format: `{spec-number}-{feature-name}` (e.g., `001-user-management`)

## PR Checklist

- [ ] Read relevant `/docs/` before implementing
- [ ] Frontend: `'use client'`, shadcn/ui, typed interfaces, TanStack Query
- [ ] Backend: async, type hints, structured logging, soft delete
- [ ] Tests for new functionality
- [ ] Appropriate language for user-facing text
