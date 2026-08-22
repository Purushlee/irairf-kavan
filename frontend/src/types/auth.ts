// KAVAN v6.0 — Enterprise role taxonomy
// Must match apps.authentication.models.User.Role on backend exactly.

export type KavanRole =
  | 'SUPER_ADMIN'
  | 'TENANT_ADMIN'
  | 'SECURITY_ANALYST'
  | 'DEVELOPER'
  | 'END_USER';

export type Role = KavanRole;

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: KavanRole;
  tenant_id?: string | null;
  status?: string;
}

export interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}
