# API Design

> **Base URL**: `/v1` | **Auth**: Clerk JWT | **Tenant**: `org_id` from JWT or `X-Tenant-Context` (Admin)

## Core Endpoints

| Method | Endpoint | Roles | Description |
|--------|----------|-------|-------------|
| `GET` | `/tenants` | Admin | List tenants |
| `POST` | `/tenants` | Admin | Create tenant |
| `PATCH` | `/tenants/{id}/activate` | Admin | Activate tenant |
| `GET` | `/companies` | Admin,User | List companies |
| `POST` | `/companies` | Admin | Create company |
| `PATCH` | `/companies/{id}` | Admin | Update company |
| `PATCH` | `/companies/{id}/credentials` | Admin | Update credentials |
| `DELETE` | `/companies/{id}` | Admin | Soft delete |
| `POST` | `/sync/trigger` | Admin | Trigger sync |
| `GET` | `/sync/batches/active` | Admin | Get active batch |
| `GET` | `/sync/batches/{id}` | Admin | Get batch detail |
| `POST` | `/sync/batches/{id}/cancel` | Admin | Cancel batch |
| `GET` | `/batches` | Admin | List all batches |
| `GET` | `/jobs` | Admin | List all jobs |
| `GET` | `/jobs/{id}` | Admin | Get job detail |

**Legend:** `Admin`=Administrator, `User`=Regular user

---

## Pagination Pattern

### Request
```
GET /companies?limit=50&cursor={last_id}&search=term&is_active=true
```

### Response
```json
{
  "items": [...],
  "total_count": 114,
  "next_cursor": "comp-abc",
  "has_more": true
}
```

| Field | Description |
|-------|-------------|
| `total_count` | Total count (for stats), not just loaded |
| `next_cursor` | ID for next page |
| `has_more` | Boolean if more exists |

### Backend Pattern
```python
@router.get("")
async def list_items(
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=True),
    limit: int = Query(default=50, le=100),
    cursor: str | None = Query(default=None),
):
    query = {"tenant_id": auth.tenant_id, "deleted_at": None}
    
    if is_active is not None:
        query["is_active"] = is_active
    
    if search:
        query["$or"] = [
            {"code": {"$regex": f"^{search}"}},
            {"name": {"$regex": search, "$options": "i"}},
        ]
    
    # total_count WITHOUT page filters
    total_count = await collection.count_documents(base_filter)
```

---

## Filters: Always Backend

| Param | Backend | Why |
|-------|---------|-----|
| `is_active` | ✅ | Affects pagination |
| `search` | ✅ | Data not loaded |
| `date_range` | ✅ | Large datasets |

---

## Auth Flows

| Role | X-Tenant-Context |
|------|------------------|
| `admin` | ✅ Accepts |
| `user` | ❌ Ignores, uses JWT |

---

## Sync & Batches

### POST /sync/trigger
```json
{ "process": "sync_type_a" }
```

| Field | Required | Description |
|-------|----------|-------------|
| `process` | ✅ | Process type identifier |
| `company_id` | ❌ | Single company sync. If omitted, syncs all |

**Response 200:**
```json
{ "batch_id": "batch-abc123", "total_jobs": 5 }
```

**Error 409:** Batch already running for `tenant + process`

### GET /sync/batches/active?process=sync_type_a
Returns active batch or **204 No Content** if none.

### GET /sync/batches/{id}
Returns batch detail with embedded jobs list.

### POST /sync/batches/{id}/cancel
Cancels pending jobs. Running jobs complete normally.

---

## Admin Endpoints

### GET /batches
```
?tenant_id=xxx&process=sync_type_a&status=completed&limit=20&cursor=xxx
```
Paginated batch history across tenants.

### GET /jobs
```
?tenant_id=xxx&batch_id=xxx&status=failed&limit=50&cursor=xxx
```
Paginated job history across tenants.

---

## Errors

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "Invalid input" } }
```

HTTP: `400` validation | `401` no auth | `403` forbidden | `404` not found | `409` conflict

---

## Access Control

| Resource | Admin | User |
|----------|-------|------|
| Tenants | CRUD | - |
| Companies | CRUD | Read |
| Credentials | CRUD | - |
| Sync/Batches | All | - |
| Jobs (Admin) | All | - |

---

## Date Handling

- All dates stored as UTC `ISODate`
- API accepts/returns ISO 8601 format with `Z` suffix
- Frontend converts to local timezone for display

---

## Query Parameters

| Type | Format | Example |
|------|--------|---------|
| Date | ISO 8601 | `2025-01-15T05:00:00Z` |
| Boolean | `true`/`false` | `is_active=true` |
| Array | Comma-separated | `company_ids=comp-a,comp-b` |
| Cursor | String ID | `cursor=comp-abc123` |
