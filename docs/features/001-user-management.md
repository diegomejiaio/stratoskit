# User Management

> Feature specification for user management within organizations.

## Overview

Allow organization admins to invite, manage, and remove users from their tenant.

## User Stories

### As an Admin
- I want to invite new users to my organization
- I want to see all users in my organization
- I want to change user roles (admin/member)
- I want to remove users from my organization

### As a Member
- I want to see my profile information
- I want to update my profile settings

## Data Model

```typescript
interface User {
  _id: string           // usr-{ulid}
  tenant_id: string     // tnnt-{clerk_org_id}
  clerk_user_id: string // Clerk user ID
  email: string
  name: string
  role: 'admin' | 'member'
  status: 'active' | 'pending' | 'disabled'
  invited_by: string    // User ID who invited
  invited_at: Date
  joined_at: Date | null
  last_seen_at: Date
  created_at: Date
  updated_at: Date
  deleted_at: Date | null
}
```

## API Endpoints

### List Users
```
GET /v1/users?limit=50&cursor={last_id}
Response: { items: User[], total_count: number, next_cursor: string, has_more: boolean }
```

### Invite User
```
POST /v1/users/invite
Body: { email: string, role: 'admin' | 'member' }
Response: { id: string, status: 'pending' }
```

### Update User Role
```
PATCH /v1/users/{id}
Body: { role: 'admin' | 'member' }
Response: User
```

### Remove User
```
DELETE /v1/users/{id}
Response: { success: true }
```

## UI Components

### Users List Page (`/settings/users`)
- Table with columns: Name, Email, Role, Status, Joined
- Search by name/email
- Filter by role, status
- Pagination

### Invite User Dialog
- Email input with validation
- Role selector (admin/member)
- Send invitation button

### User Actions Menu
- Change role
- Resend invitation (if pending)
- Remove from organization

## Permissions

| Action | Admin | Member |
|--------|-------|--------|
| View users | Yes | No |
| Invite users | Yes | No |
| Change roles | Yes | No |
| Remove users | Yes | No |
| View own profile | Yes | Yes |

## Implementation Tasks

1. [ ] Backend: Create user endpoints in BFF
2. [ ] Backend: Add Clerk webhook for user sync
3. [ ] Frontend: Create users list page
4. [ ] Frontend: Create invite dialog component
5. [ ] Frontend: Add user actions menu
6. [ ] Tests: API endpoint tests
7. [ ] Tests: Component tests

## Notes

- User data syncs from Clerk via webhooks
- Soft delete only (set `deleted_at`)
- All queries filter by `tenant_id`
