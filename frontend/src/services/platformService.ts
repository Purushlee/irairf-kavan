// KAVAN v6.0 — Platform API Service Layer

import { apiClient } from '@/api/apiClient';
import { ENDPOINTS } from '@/api/endpoints';
import type {
  Tenant, UserProfile, Device, SecurityEvent,
  Incident, Policy, DashboardStats, ActivityEvent,
} from '@/types/platform';

// ── Dashboard ─────────────────────────────────────────────────
export const dashboardService = {
  getStats: async (): Promise<DashboardStats> => {
    const { data } = await apiClient.get(ENDPOINTS.DASHBOARD.STATS);
    return data;
  },
  getActivity: async (): Promise<ActivityEvent[]> => {
    const { data } = await apiClient.get(ENDPOINTS.DASHBOARD.ACTIVITY);
    return Array.isArray(data?.results) ? data.results : [];
  },
};

// ── Tenants ──────────────────────────────────────────────────
export const tenantService = {
  list: async (): Promise<Tenant[]> => {
    const { data } = await apiClient.get(ENDPOINTS.TENANTS.LIST);
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.results)) return data.results;
    return [];
  },
  get: async (id: string): Promise<Tenant> => {
    const { data } = await apiClient.get(ENDPOINTS.TENANTS.DETAIL(id));
    return data;
  },
  create: async (payload: Partial<Tenant>): Promise<Tenant> => {
    const { data } = await apiClient.post(ENDPOINTS.TENANTS.LIST, payload);
    return data;
  },
  update: async (id: string, payload: Partial<Tenant>): Promise<Tenant> => {
    const { data } = await apiClient.patch(ENDPOINTS.TENANTS.DETAIL(id), payload);
    return data;
  },
  suspend: async (id: string, reason?: string): Promise<void> => {
    await apiClient.post(ENDPOINTS.TENANTS.SUSPEND(id), { reason });
  },
  activate: async (id: string): Promise<void> => {
    await apiClient.post(ENDPOINTS.TENANTS.ACTIVATE(id));
  },
};

// ── Users ─────────────────────────────────────────────────────
export const userService = {
  list: async (): Promise<UserProfile[]> => {
    const { data } = await apiClient.get(ENDPOINTS.USERS.LIST);
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.results)) return data.results;
    return [];
  },
  get: async (id: string): Promise<UserProfile> => {
    const { data } = await apiClient.get(ENDPOINTS.USERS.DETAIL(id));
    return data;
  },
  create: async (payload: Record<string, unknown>): Promise<UserProfile> => {
    const { data } = await apiClient.post(ENDPOINTS.USERS.LIST, payload);
    return data;
  },
  disable:     async (id: string) => apiClient.post(ENDPOINTS.USERS.DISABLE(id)),
  enable:      async (id: string) => apiClient.post(ENDPOINTS.USERS.ENABLE(id)),
  forceLogout: async (id: string) => apiClient.post(ENDPOINTS.USERS.FORCE_LOGOUT(id)),
  assignRole:  async (id: string, role: string) =>
    apiClient.post(ENDPOINTS.USERS.ASSIGN_ROLE(id), { role }),
  resetPassword: async (id: string, password: string) =>
    apiClient.post(ENDPOINTS.USERS.RESET_PWD(id), { password }),
};

// ── Devices ───────────────────────────────────────────────────
export const deviceService = {
  list: async (): Promise<Device[]> => {
    const { data } = await apiClient.get(ENDPOINTS.DEVICES.LIST);
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.results)) return data.results;
    return [];
  },
  get:     async (id: string): Promise<Device> => {
    const { data } = await apiClient.get(ENDPOINTS.DEVICES.DETAIL(id));
    return data;
  },
  block:   async (id: string) => apiClient.post(ENDPOINTS.DEVICES.BLOCK(id)),
  unblock: async (id: string) => apiClient.post(ENDPOINTS.DEVICES.UNBLOCK(id)),
};

// ── Security ──────────────────────────────────────────────────
export const securityService = {
  listEvents: async (params?: Record<string, string>): Promise<SecurityEvent[]> => {
    const { data } = await apiClient.get(ENDPOINTS.SECURITY.EVENTS, { params });
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.results)) return data.results;
    return [];
  },
  listIncidents: async (params?: Record<string, string>): Promise<Incident[]> => {
    const { data } = await apiClient.get(ENDPOINTS.SECURITY.INCIDENTS, { params });
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.results)) return data.results;
    return [];
  },
  createIncident: async (payload: Partial<Incident>): Promise<Incident> => {
    const { data } = await apiClient.post(ENDPOINTS.SECURITY.INCIDENTS, payload);
    return data;
  },
  getIncident: async (id: string): Promise<Incident & { notes?: any[] }> => {
    const { data } = await apiClient.get(`${ENDPOINTS.SECURITY.INCIDENTS}${id}/`);
    return data;
  },
  resolveIncident: async (id: string) =>
    apiClient.post(ENDPOINTS.SECURITY.INCIDENT_RESOLVE(id)),
  addNote: async (id: string, content: string) =>
    apiClient.post(ENDPOINTS.SECURITY.INCIDENT_NOTE(id), { content }),

  listPolicies: async (): Promise<Policy[]> => {
    const { data } = await apiClient.get(ENDPOINTS.SECURITY.POLICIES);
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.results)) return data.results;
    return [];
  },
  createPolicy: async (payload: Partial<Policy>): Promise<Policy> => {
    const { data } = await apiClient.post(ENDPOINTS.SECURITY.POLICIES, payload);
    return data;
  },
  togglePolicy: async (id: string) =>
    apiClient.post(ENDPOINTS.SECURITY.POLICY_TOGGLE(id)),
};

// ── Product Registry (Phase 7) ────────────────────────────────────────────
import type { Product, ProductCategory, ProductVersion } from '@/types/platform';

export const productService = {
  // Categories
  listCategories: async (): Promise<ProductCategory[]> => {
    const { data } = await apiClient.get(ENDPOINTS.PRODUCTS.CATEGORIES);
    if (Array.isArray(data?.data)) return data.data;
    if (Array.isArray(data?.results)) return data.results;
    if (Array.isArray(data)) return data;
    return [];
  },

  // Products
  listProducts: async (): Promise<Product[]> => {
    const { data } = await apiClient.get(ENDPOINTS.PRODUCTS.LIST);
    if (Array.isArray(data?.data)) return data.data;
    if (Array.isArray(data?.results)) return data.results;
    if (Array.isArray(data)) return data;
    return [];
  },
  getProduct: async (slug: string): Promise<Product> => {
    const { data } = await apiClient.get(ENDPOINTS.PRODUCTS.DETAIL(slug));
    return data?.data ?? data;
  },
  createProduct: async (payload: Partial<Product> & { category_id?: string }): Promise<Product> => {
    const { data } = await apiClient.post(ENDPOINTS.PRODUCTS.LIST, payload);
    return data?.data ?? data;
  },
  updateProduct: async (slug: string, payload: Partial<Product>): Promise<Product> => {
    const { data } = await apiClient.patch(ENDPOINTS.PRODUCTS.DETAIL(slug), payload);
    return data?.data ?? data;
  },

  // Versions
  listVersions: async (productId?: string): Promise<ProductVersion[]> => {
    const params = productId ? { product: productId } : undefined;
    const { data } = await apiClient.get(ENDPOINTS.PRODUCTS.VERSIONS, { params });
    if (Array.isArray(data?.data)) return data.data;
    if (Array.isArray(data?.results)) return data.results;
    if (Array.isArray(data)) return data;
    return [];
  },
  createVersion: async (payload: { product: string; version: string; release_notes?: string }): Promise<ProductVersion> => {
    const { data } = await apiClient.post(ENDPOINTS.PRODUCTS.VERSIONS, payload);
    return data?.data ?? data;
  },
  publishVersion: async (id: string) =>
    apiClient.post(ENDPOINTS.PRODUCTS.VERSION_PUBLISH(id)),
  yankVersion: async (id: string, reason: string) =>
    apiClient.post(ENDPOINTS.PRODUCTS.VERSION_YANK(id), { reason }),
  deprecateVersion: async (id: string) =>
    apiClient.post(ENDPOINTS.PRODUCTS.VERSION_DEPRECATE(id)),
};
