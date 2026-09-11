import { apiClient } from '@/api/apiClient';
import { ENDPOINTS } from '@/api/endpoints';
import type { ProductPlan, Subscription, ProductLicense } from '@/types/platform';

export const marketplaceService = {
  // Plans
  listPlans: async (): Promise<ProductPlan[]> => {
    const { data } = await apiClient.get(ENDPOINTS.PRODUCTS.PLANS);
    if (Array.isArray(data?.data)) return data.data;
    if (Array.isArray(data?.results)) return data.results;
    if (Array.isArray(data)) return data;
    return [];
  },

  // Subscriptions
  listSubscriptions: async (): Promise<Subscription[]> => {
    const { data } = await apiClient.get(ENDPOINTS.PRODUCTS.SUBSCRIPTIONS);
    if (Array.isArray(data?.data)) return data.data;
    if (Array.isArray(data?.results)) return data.results;
    if (Array.isArray(data)) return data;
    return [];
  },
  subscribe: async (planId: string): Promise<Subscription> => {
    const { data } = await apiClient.post(ENDPOINTS.PRODUCTS.SUBSCRIPTIONS, { plan: planId });
    return data?.data ?? data;
  },
  cancelSubscription: async (id: string): Promise<void> => {
    await apiClient.post(ENDPOINTS.PRODUCTS.SUBSCRIPTION_CANCEL(id));
  },

  // Licenses
  listLicenses: async (): Promise<ProductLicense[]> => {
    const { data } = await apiClient.get(ENDPOINTS.PRODUCTS.LICENSES);
    if (Array.isArray(data?.data)) return data.data;
    if (Array.isArray(data?.results)) return data.results;
    if (Array.isArray(data)) return data;
    return [];
  },
};
