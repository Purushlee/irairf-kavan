import { apiClient } from '@/api/apiClient';
import { ENDPOINTS } from '@/api/endpoints';

export interface AuditEvent {
  id: string;
  event_type: string;
  success: boolean;
  failure_reason: string;
  user_email: string;
  ip_address: string | null;
  user_agent: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export const auditService = {
  list: async (): Promise<AuditEvent[]> => {
    const { data } = await apiClient.get(ENDPOINTS.AUDIT.LIST);
    return data.data;
  },
};
