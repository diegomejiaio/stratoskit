# Project Conventions

Follow these conventions when writing code for this project.

## Language
- Code and comments: English
- UI text (user-facing): Spanish (or your locale)

## Naming

| Context | Convention | Example |
|---------|------------|---------|
| TypeScript variables | camelCase | `userData` |
| TypeScript components | PascalCase | `UserCard` |
| Python all | snake_case | `user_data` |
| Database collections | snake_case, plural | `users`, `sync_jobs` |
| IDs | Semantic prefixes | `tnnt-`, `comp-`, `batch-`, `job-` |

## Frontend (Next.js + React)

1. Always use `'use client'` directive (no SSR)
2. Use shadcn/ui components - don't create custom if shadcn has it
3. Use TanStack Query for data fetching - never useEffect + fetch
4. Always use typed interfaces - never `any`
5. Use Zod for form validation with react-hook-form

```tsx
// GOOD
'use client'
import { useQuery } from '@tanstack/react-query'
const { data } = useQuery({ queryKey: ['users'], queryFn: fetchUsers })

// BAD
useEffect(() => { fetch('/api/users').then(setUsers) }, [])
```

## Backend (Python + FastAPI)

1. Always use async functions (Motor, httpx)
2. Always add type hints
3. Use structlog for logging - never print()
4. Always filter by `tenant_id` for multi-tenant isolation
5. Use soft delete (`deleted_at`) - never hard delete

```python
# GOOD
async def get_user(id: str, tenant_id: str) -> User | None:
    return await db.users.find_one({"_id": id, "tenant_id": tenant_id})

# BAD
def get_user(id):
    return db.users.find_one({"_id": id})
```

## API Design

1. REST with `/v1` prefix
2. Use `PATCH` for updates (not PUT)
3. Cursor-based pagination: `?limit=50&cursor={last_id}`
4. Error format: `{ "error": { "code": "...", "message": "..." } }`
