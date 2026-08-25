// KAVAN v6.0 — Platform type definitions

export type KavanRole = 'SUPER_ADMIN' | 'TENANT_ADMIN' | 'SECURITY_ANALYST' | 'DEVELOPER' | 'END_USER';
export type Severity   = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO';
export type TenantStatus = 'ACTIVE' | 'SUSPENDED' | 'TRIAL' | 'DELETED';
export type TenantPlan   = 'FREE' | 'STARTER' | 'PRO' | 'ENTERPRISE';
export type DeviceStatus = 'ONLINE' | 'OFFLINE' | 'UNRESPONSIVE' | 'BLOCKED' | 'PENDING';
export type IncidentStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED';

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  plan: TenantPlan;
  status: TenantStatus;
  max_users: number;
  user_count?: number;
  primary_domain?: string;
  logo_url?: string;
  created_at: string;
}

export interface UserProfile {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: KavanRole;
  status: string;
  last_login_at?: string;
  mfa_enabled?: boolean;
  display_name?: string;
  tenant_id?: string;
}

export interface Device {
  id: string;
  device_id: string;
  hostname: string;
  os: string;
  agent_version: string;
  ip_address?: string;
  last_seen?: string;
  status: DeviceStatus;
  risk_score: number;
  risk_level: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  is_trusted: boolean;
  created_at: string;
}

export interface SecurityEvent {
  id: string;
  event_type: string;
  severity: Severity;
  source_ip?: string;
  description: string;
  is_resolved: boolean;
  created_at: string;
  tenant?: string;
  user?: string;
}

export interface Incident {
  id: string;
  title: string;
  description?: string;
  severity: Severity;
  status: IncidentStatus;
  assigned_to?: string;
  resolved_at?: string;
  created_at: string;
}

export interface Policy {
  id: string;
  name: string;
  description?: string;
  policy_type: string;
  conditions: Record<string, unknown>;
  actions: Record<string, unknown>;
  priority: number;
  is_active: boolean;
  created_at: string;
}

export interface DashboardStats {
  total_tenants: number;
  active_tenants: number;
  total_users: number;
  active_users: number;
  online_devices: number;
  total_devices: number;
  security_alerts: number;
  critical_incidents: number;
  threat_breakdown: {
    critical: number;
    high: number;
    medium: number;
    low: number;
  };
}

export interface ActivityEvent {
  id: string;
  event_type: string;
  user_email: string;
  ip_address?: string;
  success: boolean;
  created_at: string;
}

// ── Product Registry (Phase 7) ─────────────────────────────────────────────

export type ProductType = 'SECURITY' | 'MONITORING' | 'COMPLIANCE' | 'NETWORK' | 'IDENTITY' | 'OTHER';
export type VersionStatus = 'DRAFT' | 'PUBLISHED' | 'DEPRECATED' | 'YANKED';
export type AssignmentStatus = 'ACTIVE' | 'SUSPENDED' | 'TRIAL';
export type HealthStatus = 'HEALTHY' | 'DEGRADED' | 'DOWN' | 'UNKNOWN';

export interface ProductCategory {
  id: string;
  name: string;
  slug: string;
  description?: string;
}

export interface ProductVersionLight {
  id: string;
  version: string;
  status: VersionStatus;
  published_at?: string;
}

export interface Product {
  id: string;
  name: string;
  slug: string;
  description?: string;
  product_type: ProductType;
  category?: ProductCategory;
  current_version?: ProductVersionLight;
  is_active: boolean;
  created_at: string;
}

export interface ProductVersion {
  id: string;
  product: string;
  version: string;
  release_notes?: string;
  status: VersionStatus;
  published_at?: string;
  created_at: string;
}

export interface TenantProductAssignment {
  id: string;
  product: string;
  tenant: string;
  assigned_version?: string;
  status: AssignmentStatus;
  created_at: string;
}


// -- Marketplace & Subscriptions (Phase 8) -----------------------------------

export type ProductPlanStatus = 'DRAFT' | 'ACTIVE' | 'ARCHIVED';
export type BillingInterval = 'MONTHLY' | 'YEARLY' | 'ONE_TIME';
export type SubscriptionStatus = 'PENDING' | 'TRIALING' | 'ACTIVE' | 'PAST_DUE' | 'PAUSED' | 'CANCELED' | 'EXPIRED';

export interface ProductPlan {
  id: string;
  product: string;
  product_name?: string;
  name: string;
  slug: string;
  description?: string;
  price: string;
  currency: string;
  billing_interval: BillingInterval;
  trial_days: number;
  status: ProductPlanStatus;
  created_at: string;
  updated_at?: string;
}

export interface Subscription {
  id: string;
  tenant: string;
  tenant_name?: string;
  plan: string;
  plan_name?: string;
  product_name?: string;
  status: SubscriptionStatus;
  start_date?: string;
  end_date?: string;
  trial_start?: string;
  trial_end?: string;
  cancel_at_period_end: boolean;
  canceled_at?: string;
  billing_customer_id?: string;
  billing_subscription_id?: string;
  created_at: string;
  updated_at?: string;
}

export interface ProductLicense {
  id: string;
  tenant: string;
  tenant_name?: string;
  product: string;
  product_name?: string;
  plan: string;
  plan_name?: string;
  subscription: string;
  license_key: string;
  is_active: boolean;
  expires_at?: string;
  created_at: string;
  updated_at?: string;
}
