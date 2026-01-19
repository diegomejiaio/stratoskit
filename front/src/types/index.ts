// ─────────────────────────────────────────────────────────────────────────────
// Base Types
// ─────────────────────────────────────────────────────────────────────────────

// Auth
export interface UserContext {
  user_id: string
  tenant_id: string
  role: 'master' | 'admin' | 'member'
  email: string
  name?: string
  assigned_companies?: string[]
}

// ─────────────────────────────────────────────────────────────────────────────
// Tenants (Multi-tenant support)
// ─────────────────────────────────────────────────────────────────────────────

export interface TenantUser {
  email: string
  user_id?: string // null until user accepts invitation
  role: 'admin' | 'member'
  status: 'pending' | 'active'
  invited_at?: string
  joined_at?: string
}

export interface Tenant {
  id: string
  name: string
  status: 'pending' | 'active' | 'suspended'
  plan?: 'basic' | 'pro' | 'enterprise'
  clerk_org_id?: string
  contact?: {
    name: string
    email: string
    phone?: string
  }
  users?: TenantUser[]
  activated_at?: string
  activated_by?: string
  created_at: string
  updated_at: string
}

export interface TenantUpdate {
  status?: 'active' | 'suspended'
  name?: string
  plan?: 'basic' | 'pro' | 'enterprise'
  contact?: {
    name: string
    email: string
    phone?: string
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Users
// ─────────────────────────────────────────────────────────────────────────────

export interface User {
  id: string
  clerk_user_id: string
  tenant_id: string
  email: string
  name?: string
  role: 'admin' | 'member'
  assigned_companies: string[]
  created_at: string
}

export interface UserUpdate {
  assigned_companies?: string[]
  role?: 'admin' | 'member'
}

// ─────────────────────────────────────────────────────────────────────────────
// Jobs & Background Tasks
// ─────────────────────────────────────────────────────────────────────────────

export type JobStatus = 'pending' | 'running' | 'completed' | 'failed'
export type BatchStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface JobStep {
  name: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped'
  started_at?: string
  completed_at?: string
  duration_ms?: number
  input?: Record<string, unknown>
  output?: Record<string, unknown>
  error?: string
}

export interface JobMetrics {
  total: number
  new: number
  skipped: number
  errors: number
  duration_ms: number
}

export interface Job {
  id: string
  tenant_id: string
  tenant_name?: string
  process: string
  status: JobStatus
  started_at?: string
  completed_at?: string
  duration_ms?: number
  metrics?: JobMetrics
  steps?: JobStep[]
  error?: string
  error_step?: string
  retry_count?: number
  created_at: string
}

export interface Batch {
  id: string
  tenant_id: string
  tenant_name?: string
  process_type: string
  status: BatchStatus
  total_jobs: number
  completed_jobs: number
  successful_jobs: number
  failed_jobs: number
  cancelled_jobs: number
  progress: number
  created_at: string
  started_at?: string
  completed_at?: string
  duration_ms?: number
  triggered_by?: string
}

// ─────────────────────────────────────────────────────────────────────────────
// API Responses & Pagination
// ─────────────────────────────────────────────────────────────────────────────

export interface ApiError {
  message: string
  code?: string
}

export interface ListResponse<T> {
  items: T[]
  count: number
}

export interface CursorPaginatedResponse<T> {
  items: T[]
  total_count?: number
  next_cursor?: string
  has_more: boolean
}

export interface PaginatedResponse<T> {
  data: T[]
  total: number
  page: number
  limit: number
}

export interface CursorPaginationParams {
  limit?: number
  cursor?: string
}

export interface OffsetPaginationParams {
  limit?: number
  skip?: number
}

// ─────────────────────────────────────────────────────────────────────────────
// Example Domain Types (customize for your app)
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Example entity - replace with your domain models
 */
export interface Entity {
  id: string
  tenant_id: string
  name: string
  description?: string
  is_active: boolean
  created_at: string
  updated_at?: string
}

export interface EntityCreate {
  name: string
  description?: string
}

export interface EntityUpdate {
  name?: string
  description?: string
  is_active?: boolean
}
