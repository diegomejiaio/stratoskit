# Physical Data Model

> MongoDB collections for multi-tenant SaaS.  
> **Target:** Azure Cosmos DB for MongoDB (v4.2+)

---

## Cosmos DB Considerations

| Setting | Value | Reason |
|---------|-------|--------|
| **Shard Key** | `tenant_id` | Multi-tenant isolation, even distribution |
| **Indexing** | Manual (not wildcard) | Lower RU cost on writes |
| **Consistency** | Session | Balance between consistency and performance |

**Rules:**
- All queries MUST include `tenant_id` to avoid cross-partition scans
- Create unique indexes BEFORE inserting data
- Avoid wildcard indexes in production (high write RU cost)

---

## ID Mapping Strategy

### Clerk ↔ MongoDB Relationship

```
Clerk (Auth)                    MongoDB (Data)
─────────────                   ──────────────
Organization                    Tenant
org_37SU5c...  ─────────────►  _id: tnnt-xxx
                               clerk_org_id: org_37SU5c...

User                           Tenant.users[]
user_37Qty...  ─────────────►  user_id: user_37Qty...
```

### Resolution Examples

**Admin/User Login:**
```
JWT org_id: "org_37SU5c..."
  → db.tenants.findOne({ clerk_org_id: "org_37SU5c..." })
  → tenant._id = "tnnt-xxx"
  → Use "tnnt-xxx" as tenant_id for all queries
```

**Admin with X-Tenant-Context:**
```
Header: X-Tenant-Context: tnnt-xxx
  → Use "tnnt-xxx" directly as tenant_id
```

---

## Collections

| Collection | Purpose | Shard Key |
|------------|---------|----------|
| `tenants` | Organizations + users (embedded) | `_id` |
| `companies` | Entities per tenant | `tenant_id` |
| `sync_batches` | Batch execution tracking | `tenant_id` |
| `sync_jobs` | Individual job per entity | `tenant_id` |

> **Note:** `users` are embedded within `tenants` because:
> - Few users per tenant (2-10 typical)
> - Always read together with tenant
> - Simplifies queries and reduces RUs

---

## tenants

```javascript
{
  _id: "tnnt-xxx",                    // Internal ID (prefixed string)
  clerk_org_id: "org_37SU5c...",      // Clerk Organization ID (for mapping)
  name: "Organization Name",
  status: "pending|active|suspended",
  plan: "basic|pro",
  contact: {
    name: "Admin Name",
    email: "admin@org.com",
    phone: "+1234567890"
  },
  
  // Users embedded
  users: [
    {
      email: "admin@org.com",
      user_id: "user_clerk456",        // Clerk user_id (null if pending)
      role: "admin|member",
      status: "pending|active",
      assigned_company_ids: ["comp-xxx"],
      invited_by: "user_xxx",
      invited_at: ISODate,
      activated_at: ISODate
    }
  ],
  
  activated_at: ISODate,
  activated_by: "user_xyz",
  
  created_at: ISODate,
  updated_at: ISODate,
  deleted_at: ISODate                  // soft delete
}
```

**Indexes:**
```javascript
{ status: 1 }
{ clerk_org_id: 1 }, { unique: true, sparse: true }
{ "users.email": 1 }
{ "users.user_id": 1 }, { sparse: true }
```

---

## companies

```javascript
{
  _id: "comp-abc123",
  tenant_id: "tnnt-xxx",
  code: "ENTITY001",                   // unique per tenant
  name: "Entity Name",
  email: "contact@entity.com",
  
  credentials: {
    username: "USER123",               // NOT encrypted
    password_encrypted: "base64...",   // Encrypted with Key Vault
    encryption_key_id: "https://kv-xxx.vault.azure.net/keys/...",
    encrypted_at: ISODate
  },
  credentials_valid: true,
  
  is_active: true,
  created_at: ISODate,
  updated_at: ISODate,
  deleted_at: ISODate                  // soft delete
}
```

**Indexes:**
```javascript
{ tenant_id: 1, code: 1 }, { unique: true }
{ tenant_id: 1, is_active: 1 }
{ tenant_id: 1, deleted_at: 1 }
```

---

## sync_batches

Groups N `sync_jobs` in an execution. Enables progress tracking and cancellation.

```javascript
{
  _id: "batch-a1b2c3d4",
  tenant_id: "tnnt-xxx",
  process_type: "sync_type_a",
  status: "pending|running|completed|failed|cancelled",
  
  // Counters (worker updates atomically)
  total_jobs: 10,
  completed_jobs: 8,
  successful_jobs: 7,
  failed_jobs: 1,
  cancelled_jobs: 0,
  
  // Aggregated metrics
  metrics: { 
    records_found: 120, 
    records_new: 25, 
    records_skipped: 95, 
    errors: 3 
  },
  
  created_at: ISODate,
  started_at: ISODate,
  completed_at: ISODate,
  expires_at: ISODate                  // TTL: +30 days
}
```

**Indexes:**
```javascript
{ tenant_id: 1, process_type: 1, status: 1 }
{ tenant_id: 1, created_at: -1 }
{ expires_at: 1 }, { expireAfterSeconds: 0 }
```

**Constraint:** Only one batch `pending|running` per `tenant_id + process_type`.

---

## sync_jobs

One job per entity within a batch.

```javascript
{
  _id: "job-abc123def456",
  batch_id: "batch-a1b2c3d4",
  tenant_id: "tnnt-xxx",
  company_id: "comp-xyz789",
  process: "sync_type_a",
  status: "pending|running|completed|failed|cancelled",
  
  // Denormalized for display
  code: "ENTITY001",
  name: "Entity Name",
  
  started_at: ISODate,
  completed_at: ISODate,
  
  // Execution steps
  steps: [
    { name: "credentials", status: "completed", duration_ms: 1200 },
    { name: "process", status: "completed", duration_ms: 35000, metadata: { new: 5, skipped: 45 } }
  ],
  
  // Aggregated metrics
  metrics: { 
    total: 50, 
    new: 5, 
    skipped: 45, 
    errors: 0, 
    duration_ms: 45000 
  },
  
  error: "Error message if failed",
  created_at: ISODate,
  expires_at: ISODate                  // TTL: +30 days
}
```

**Indexes:**
```javascript
{ batch_id: 1, status: 1 }
{ tenant_id: 1, company_id: 1, created_at: -1 }
{ expires_at: 1 }, { expireAfterSeconds: 0 }
```

---

## Index Summary

| Collection | Index | Type | Purpose |
|------------|-------|------|---------|
| tenants | `status` | regular | filter by status |
| tenants | `clerk_org_id` | unique, sparse | lookup by Clerk org |
| tenants | `users.email` | regular | find by user email |
| tenants | `users.user_id` | sparse | find by Clerk user_id |
| companies | `tenant_id, code` | unique | code unique per tenant |
| companies | `tenant_id, is_active` | regular | list active |
| sync_batches | `tenant_id, process_type, status` | compound | active batch check |
| sync_batches | `tenant_id, created_at` | compound | history |
| sync_batches | `expires_at` | TTL | auto-cleanup (30d) |
| sync_jobs | `batch_id, status` | compound | jobs by batch |
| sync_jobs | `tenant_id, company_id, created_at` | compound | history |
| sync_jobs | `expires_at` | TTL | auto-cleanup (30d) |

---

## Notes

**Soft Delete:** `tenants`, `companies` use `deleted_at`. Queries filter `{ deleted_at: null }`.

**No soft delete:** `sync_jobs`, `sync_batches` — historical records, not deletable.

**Users Embedded:** Users in `tenants.users[]` array. Remove user = `$pull` from array.

**TTL:** 
- `sync_jobs.expires_at` and `sync_batches.expires_at`: `created_at + 30 days`
- Cosmos DB auto-deletes expired docs.

**Encryption:** `companies.credentials.password_encrypted` encrypted with Azure Key Vault RSA-OAEP-256.

---

## Query Patterns

All queries MUST include shard key:

```javascript
// ✅ Good - includes tenant_id
db.companies.find({ tenant_id: "tnnt-xxx", code: "ENTITY001" })

// ❌ Bad - cross-partition scan
db.companies.find({ code: "ENTITY001" })
```

**Pagination:** Cursor-based with `_id`:
```javascript
// First page
db.companies.find({ 
  tenant_id: "tnnt-xxx"
}).sort({ _id: -1 }).limit(20)

// Next pages (cursor = last item's _id)
db.companies.find({ 
  tenant_id: "tnnt-xxx", 
  _id: { $lt: "comp-last-id" } 
}).sort({ _id: -1 }).limit(20)
```

**Response:** `{ items, next_cursor, has_more }`
