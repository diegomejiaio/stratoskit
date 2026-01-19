# Clerk Authentication Guidelines

Authentication and authorization guide with Clerk Organizations for multi-tenant SaaS.

## Data Model

### Clerk → System Mapping

| Clerk | System | Description |
|-------|--------|-------------|
| **Organization** | Tenant | Organization using the SaaS |
| **User** | User | Person with access |
| **Role** | Role | Permission level |
| **Permission** | Permission | Specific allowed action |

### Hierarchical Structure

```
┌─────────────────────────────────────────────────────────────┐
│                      StratosKit (SaaS)                       │
│                                                              │
│  ┌─────────────────┐  ┌─────────────────┐                   │
│  │   Tenant A      │  │   Tenant B      │  ...              │
│  │                 │  │                 │                   │
│  │ ┌─────────────┐ │  │ ┌─────────────┐ │                   │
│  │ │ Entity 1    │ │  │ │ Entity X    │ │                   │
│  │ │ Entity 2    │ │  │ │ Entity Y    │ │                   │
│  │ └─────────────┘ │  │ └─────────────┘ │                   │
│  │                 │  │                 │                   │
│  │ Users:          │  │ Users:          │                   │
│  │ - Admin (owner) │  │ - Admin         │                   │
│  │ - Member x3     │  │ - Member x2     │                   │
│  └─────────────────┘  └─────────────────┘                   │
│                                                              │
│  Super Users (Admin): Platform team                          │
└──────────────────────────────────────────────────────────────┘
```

---

## System Roles

### Configure in Clerk Dashboard

| Role Key | Name | Description | Access |
|----------|------|-------------|--------|
| `org:admin` | Owner | Organization administrator | Full within their Org |
| `org:member` | Member | Organization employee | Limited, by permissions |
| `org:master` | **Platform Admin** | Platform owner team | **All Organizations** |

---

## Custom Permissions

### Create in Clerk Dashboard → Features & Permissions

```
Feature: entities
├── org:entities:create    → Create entities
├── org:entities:read      → View entities
├── org:entities:update    → Edit entities
└── org:entities:delete    → Delete entities

Feature: reports
├── org:reports:read       → View reports
└── org:reports:export     → Export reports

Feature: config
├── org:config:read        → View configuration
└── org:config:manage      → Modify configuration

Feature: users (admin only)
├── org:users:invite       → Invite users
├── org:users:manage       → Manage users
└── org:users:remove       → Remove users
```

### Permission Matrix by Role

| Permission | Master | Admin | Member |
|------------|--------|-------|--------|
| `org:entities:create` | ✅ | ✅ | ❌ |
| `org:entities:read` | ✅ | ✅ | ✅ |
| `org:entities:update` | ✅ | ✅ | ❌ |
| `org:entities:delete` | ✅ | ✅ | ❌ |
| `org:reports:read` | ✅ | ✅ | ✅ |
| `org:reports:export` | ✅ | ✅ | ❌ |
| `org:config:read` | ✅ | ✅ | ❌ |
| `org:config:manage` | ✅ | ✅ | ❌ |
| `org:users:invite` | ✅ | ✅ | ❌ |
| `org:users:manage` | ✅ | ✅ | ❌ |
| `org:users:remove` | ✅ | ✅ | ❌ |

---

## Next.js Configuration

### 1. Install Clerk

```bash
pnpm add @clerk/nextjs
```

### 2. Environment Variables

```env
# .env.local
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_xxx
CLERK_SECRET_KEY=sk_test_xxx

# Redirect URLs
NEXT_PUBLIC_CLERK_SIGN_IN_URL=/sign-in
NEXT_PUBLIC_CLERK_SIGN_UP_URL=/sign-up
NEXT_PUBLIC_CLERK_AFTER_SIGN_IN_URL=/dashboard
NEXT_PUBLIC_CLERK_AFTER_SIGN_UP_URL=/onboarding
```

### 3. Middleware (middleware.ts)

```typescript
import { clerkMiddleware, createRouteMatcher } from '@clerk/nextjs/server'

const isPublicRoute = createRouteMatcher([
  '/',
  '/sign-in(.*)',
  '/sign-up(.*)',
  '/api/webhooks(.*)',
])

const isOrgRoute = createRouteMatcher([
  '/dashboard(.*)',
  '/entities(.*)',
  '/reports(.*)',
  '/settings(.*)',
])

export default clerkMiddleware(async (auth, req) => {
  if (isPublicRoute(req)) return

  await auth.protect()

  if (isOrgRoute(req)) {
    const { orgId } = await auth()
    if (!orgId) {
      return Response.redirect(new URL('/select-org', req.url))
    }
  }
})

export const config = {
  matcher: [
    '/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)',
    '/(api|trpc)(.*)',
  ],
}
```

### 4. Main Layout

```typescript
// app/layout.tsx
'use client'

import { ClerkProvider } from '@clerk/nextjs'

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <ClerkProvider>
      <html lang="en">
        <body>{children}</body>
      </html>
    </ClerkProvider>
  )
}
```

---

## Hooks and Utilities

### Hook: useAuth (wrapper)

```typescript
// hooks/use-auth.ts
'use client'

import { useAuth as useClerkAuth, useOrganization, useUser } from '@clerk/nextjs'

export function useAuth() {
  const { isLoaded, isSignedIn, orgId, orgRole, has } = useClerkAuth()
  const { organization } = useOrganization()
  const { user } = useUser()

  const isMaster = orgRole === 'org:master'
  const isAdmin = orgRole === 'org:admin' || isMaster
  const isMember = orgRole === 'org:member'

  const hasPermission = (permission: string) => {
    if (isMaster) return true
    return has?.({ permission })
  }

  const hasRole = (role: 'master' | 'admin' | 'member') => {
    if (role === 'member') return true
    if (role === 'admin') return isAdmin
    if (role === 'master') return isMaster
    return false
  }

  return {
    isLoaded,
    isSignedIn,
    user,
    orgId,
    orgRole,
    organization,
    isMaster,
    isAdmin,
    isMember,
    hasPermission,
    hasRole,
  }
}
```

---

## Authorization Components

### RequirePermission

```typescript
// components/auth/require-permission.tsx
'use client'

import { useAuth } from '@/hooks/use-auth'
import type { ReactNode } from 'react'

interface RequirePermissionProps {
  permission: string
  children: ReactNode
  fallback?: ReactNode
}

export function RequirePermission({ 
  permission, 
  children, 
  fallback = null 
}: RequirePermissionProps) {
  const { isLoaded, hasPermission } = useAuth()

  if (!isLoaded) return null
  if (!hasPermission(permission)) return fallback

  return <>{children}</>
}

// Usage:
// <RequirePermission permission="org:entities:create">
//   <Button>Create Entity</Button>
// </RequirePermission>
```

---

## Backend Protection (FastAPI)

### Verify Clerk Token

```python
# backend/app/auth/clerk.py
from clerk_backend_api import Clerk
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def verify_clerk_token(credentials = Depends(security)):
    """Verify Clerk JWT and extract claims"""
    token = credentials.credentials
    
    clerk = Clerk(bearer_auth=os.getenv("CLERK_SECRET_KEY"))
    
    try:
        session = clerk.sessions.verify_token(token)
        
        return {
            "user_id": session.user_id,
            "clerk_org_id": session.org_id,
            "role": session.org_role,
            "tenant_id": f"tnnt-{session.org_id}",
        }
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

# Usage in endpoint
@router.get("/companies")
async def get_companies(auth = Depends(verify_clerk_token)):
    tenant_id = auth["tenant_id"]
    return await db.companies.find({"tenant_id": tenant_id}).to_list()
```

---

## Critical Rules

```
✅ ALWAYS filter data by tenant_id in queries
✅ ALWAYS verify permissions before sensitive actions
✅ ALWAYS use Clerk components for auth UI
✅ ALWAYS store tenant_id (not clerk_org_id) in MongoDB documents

❌ NEVER trust client data without verification
❌ NEVER show data from other Organizations
❌ NEVER hardcode user or role IDs
❌ NEVER expose CLERK_SECRET_KEY to client
```

---

## Implementation Checklist

- [ ] Create roles in Clerk Dashboard (admin, member, master)
- [ ] Create custom permissions (Features & Permissions)
- [ ] Configure environment variables
- [ ] Implement protection middleware
- [ ] Create authorization hooks
- [ ] Create RequirePermission/RequireRole components
- [ ] Configure auth pages (sign-in, sign-up, select-org)
- [ ] Implement backend verification
- [ ] Add tenant_id to all data models
- [ ] Test complete flow for each role
