// KAVAN v6.0 — Enterprise Platform API Endpoints

export const ENDPOINTS = {
  AUTH: {
    LOGIN:           '/auth/login/',
    REGISTER:        '/auth/register/',
    LOGOUT:          '/auth/logout/',
    REFRESH:         '/auth/refresh/',
    FORGOT_PASSWORD: '/auth/forgot-password/',
    RESET_PASSWORD:  '/auth/reset-password/',
  },
  DASHBOARD: {
    STATS:    '/dashboard/stats/',
    ACTIVITY: '/dashboard/activity/',
  },
  TENANTS: {
    LIST:     '/tenants/',
    DETAIL:   (id: string) => `/tenants/${id}/`,
    SUSPEND:  (id: string) => `/tenants/${id}/suspend/`,
    ACTIVATE: (id: string) => `/tenants/${id}/activate/`,
  },
  USERS: {
    LIST:         '/users/',
    DETAIL:       (id: string) => `/users/${id}/`,
    DISABLE:      (id: string) => `/users/${id}/disable/`,
    ENABLE:       (id: string) => `/users/${id}/enable/`,
    RESET_PWD:    (id: string) => `/users/${id}/reset_password/`,
    FORCE_LOGOUT: (id: string) => `/users/${id}/force_logout/`,
    ASSIGN_ROLE:  (id: string) => `/users/${id}/assign_role/`,
    SESSIONS:     (id: string) => `/users/${id}/sessions/`,
  },
  DEVICES: {
    LIST:   '/devices/',
    DETAIL: (id: string) => `/devices/${id}/`,
    BLOCK:  (id: string) => `/devices/${id}/block/`,
    UNBLOCK:(id: string) => `/devices/${id}/unblock/`,
  },
  SECURITY: {
    EVENTS:    '/security/events/',
    INCIDENTS: '/security/incidents/',
    POLICIES:  '/security/policies/',
    INCIDENT_RESOLVE: (id: string) => `/security/incidents/${id}/resolve/`,
    INCIDENT_NOTE:    (id: string) => `/security/incidents/${id}/add_note/`,
    POLICY_TOGGLE:    (id: string) => `/security/policies/${id}/toggle/`,
  },
  AUDIT: {
    LIST: '/audit/',
  },
  PRODUCTS: {
    CATEGORIES:      '/products/categories/',
    CATEGORY_DETAIL: (slug: string) => `/products/categories/${slug}/`,
    LIST:            '/products/products/',
    DETAIL:          (slug: string) => `/products/products/${slug}/`,
    DEPENDENCIES:    (slug: string) => `/products/products/${slug}/dependencies/`,
    VERSIONS:        '/products/versions/',
    VERSION_DETAIL:  (id: string) => `/products/versions/${id}/`,
    VERSION_PUBLISH: (id: string) => `/products/versions/${id}/publish/`,
    VERSION_YANK:    (id: string) => `/products/versions/${id}/yank/`,
    VERSION_DEPRECATE: (id: string) => `/products/versions/${id}/deprecate/`,
    ASSIGNMENTS:     '/products/assignments/',
  },
} as const;
