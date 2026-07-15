export interface User {
  id: string
  email: string
  full_name: string
  role: string
  is_active: boolean
  mfa_enabled: boolean
  created_at: string
  organization_id?: string
}

export interface Organization {
  id: string
  name: string
  slug: string
  subscription_tier: string
  subscription_status: string
  created_at: string
  updated_at: string
  member_count?: number
  owner_id: string
  settings?: Record<string, unknown>
}

export interface Conversation {
  id: string
  title: string
  model: string
  total_tokens: number
  created_at: string
  updated_at: string
  user_id: string
  organization_id?: string
  messages?: Message[]
}

export interface Message {
  id: string
  conversation_id: string
  role: "user" | "assistant" | "system"
  content: string
  tokens: number
  created_at: string
  metadata?: Record<string, unknown>
}

export interface Document {
  id: string
  title: string
  file_name: string
  file_size: number
  mime_type: string
  created_at: string
  updated_at: string
  user_id: string
  organization_id?: string
  status: "processing" | "ready" | "error"
  metadata?: Record<string, unknown>
}

export interface Subscription {
  tier: "free" | "pro" | "team" | "enterprise"
  status: "active" | "trialing" | "past_due" | "canceled" | "unpaid"
  current_period_end: string
  trial_end?: string
  cancel_at_period_end: boolean
  features: string[]
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}

export interface DashboardMetrics {
  total_users: number
  active_sessions: number
  total_revenue: number
  ai_requests: number
  user_growth: number
  revenue_growth: number
  request_growth: number
  active_sessions_change: number
  daily_requests: { date: string; count: number }[]
  revenue_history: { month: string; amount: number }[]
  model_usage: { model: string; count: number; percentage: number }[]
}

export interface AuditLog {
  id: string
  action: string
  resource_type: string
  user_id: string
  details: Record<string, unknown>
  created_at: string
  ip_address: string
  user?: {
    email: string
    full_name: string
  }
}

export interface FeatureFlag {
  key: string
  enabled: boolean
  name: string
  description?: string
}

export interface ApiKey {
  id: string
  name: string
  prefix: string
  permissions: string[]
  created_at: string
  last_used_at?: string
  expires_at?: string
}

export interface PromptTemplate {
  id: string
  name: string
  content: string
  description?: string
  variables: string[]
  category: string
  created_at: string
  updated_at: string
}

export interface Invitation {
  id: string
  email: string
  role: string
  status: "pending" | "accepted" | "expired"
  created_at: string
  expires_at: string
}

export interface Webhook {
  id: string
  url: string
  events: string[]
  is_active: boolean
  created_at: string
  last_triggered_at?: string
  secret?: string
}

export interface BillingInvoice {
  id: string
  amount: number
  currency: string
  status: "paid" | "open" | "void" | "uncollectible"
  period_start: string
  period_end: string
  paid_at?: string
  pdf_url?: string
}

export type PaginationParams = {
  page: number
  size: number
  sort?: string
  order?: "asc" | "desc"
}

export type ApiListParams = PaginationParams & {
  search?: string
  filters?: Record<string, string | string[]>
}
