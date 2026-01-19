# Project Guidelines

## How to Use This Guide

- Start here for cross-project norms. This is a monorepo with frontend, backend, and infrastructure.
- Each component has specific guidelines in `/docs/` (e.g., `nextjs.md`, `services.md`).
- Component docs override this file when guidance conflicts.

---

## Project Overview

Multi-tenant SaaS template with Azure infrastructure.

| Component | Location | Tech Stack |
|-----------|----------|------------|
| Frontend | `front/` | Next.js 16, React 19, TypeScript 5, Tailwind 4, shadcn/ui |
| BFF API | `back/bff/` | Python 3.12+, FastAPI, Motor (async MongoDB) |
| Workers | `back/worker-*/` | Python 3.12+, FastAPI |
| Scheduler | `back/scheduler/` | Python 3.12+, Click CLI |
| Shared Lib | `back/shared/` | Python package `project-shared` |
| Infrastructure | `infra/` | Bicep (Azure IaC) |
| Documentation | `docs/` | Markdown specs and guidelines |

---

## Quick Commands

```bash
# Frontend
cd front && pnpm install
pnpm dev                          # Development server
pnpm build                        # Static export build

# Backend (any service)
cd back/bff && uv sync
uv run uvicorn main:app --reload  # Development server
uv run pytest                     # Run tests

# Infrastructure
cd infra && ./deploy.sh           # Deploy Azure resources
```

---

## Key Documentation

| Topic | File |
|-------|------|
| API Design | `/docs/architecture/api-design.md` |
| Data Model | `/docs/architecture/data-model.md` |
| Services Architecture | `/docs/architecture/services.md` |
| Next.js Guidelines | `/docs/guidelines/nextjs.md` |
| Clerk Auth | `/docs/guidelines/clerk.md` |
| Logging | `/docs/guidelines/logging.md` |
| Feature Specs | `/docs/features/*.md` |

**Always read the relevant doc before making changes.**

---

## Conventions

### Code Language
- **Code & comments:** English
- **UI text (user-facing):** Spanish (or your locale)

### Naming

| Context | Convention | Example |
|---------|------------|---------|
| TypeScript variables | camelCase | `companyData` |
| TypeScript components | PascalCase | `CompanyCard` |
| Python all | snake_case | `company_data` |
| Database collections | snake_case, plural | `companies`, `sync_jobs` |
| IDs | Semantic prefixes | `tnnt-`, `comp-`, `batch-`, `job-` |

### API
- REST, prefix `/v1`
- `PATCH` for updates (not PUT)
- Pagination: cursor-based `?limit=50&cursor={last_id}`
- Soft delete: `deleted_at` timestamp (never hard delete)
- Errors: `{ "error": { "code": "...", "message": "..." } }`

### Auth
- Clerk JWT -> extracts `tenant_id`, `user_id`, `role`
- Roles: **Master** (platform admins), **Admin** (tenant owner), **Member** (staff)

### Branches
- Format: `{spec-number}-{feature-name}`
- Example: `003-user-management`

### Files Location
- Feature specs: `/docs/features/{name}.md`
- Backend routes: `/back/bff/api/{name}.py`
- Frontend components: `/front/src/components/{domain}/`
- Frontend hooks: `/front/src/hooks/use-{name}.ts`

---

## Frontend Rules (Next.js)

| ALWAYS | NEVER |
|--------|-------|
| `'use client'` in pages | SSR/Server Components |
| shadcn/ui for UI components | Custom UI if shadcn has it |
| Typed interfaces | `any` in TypeScript |
| TanStack Query for remote data | `useEffect` + `fetch` |

```tsx
// BAD
useEffect(() => { fetch('/api').then(setData) }, [])

// GOOD
const { data } = useQuery({ queryKey: ['key'], queryFn: fetchFn })
```

---

## Backend Rules (Python)

| ALWAYS | NEVER |
|--------|-------|
| Async operations (Motor, httpx) | Sync blocking calls |
| `project-shared` for common code | Duplicate utilities |
| Structured logging (structlog) | Print statements |
| Type hints everywhere | Missing type annotations |
| `uv` as package manager | pip directly |

```python
# BAD
def get_item(id):
    return db.items.find_one({"_id": id})

# GOOD
async def get_item(id: str) -> Item | None:
    return await db.items.find_one({"_id": id})
```

---

## Architecture Principles

1. **BFF Pattern**: Frontend talks only to BFF, BFF orchestrates everything
2. **Queue-based processing**: Heavy work goes to workers via Azure Queue
3. **Multi-tenant isolation**: All queries filtered by `tenant_id`
4. **Soft delete**: Never hard delete, use `deleted_at` timestamp
5. **Idempotent operations**: Deduplication by `message_id` in workers

---

## PR Checklist

- [ ] Read relevant `/docs/` before implementing
- [ ] Follow naming conventions
- [ ] Frontend: `'use client'`, shadcn/ui, typed interfaces
- [ ] Backend: async, type hints, structured logging
- [ ] Tests for new functionality
