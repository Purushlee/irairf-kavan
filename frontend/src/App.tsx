import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Provider } from 'react-redux';
import { Toaster } from 'sonner';

import { ProtectedRoute } from './components/ProtectedRoute';
import { store } from './store';

import { KavanLayout } from './layouts/KavanLayout';

// Authentication
import { LoginPage }    from './modules/authentication/LoginPage';
import { RegisterPage } from './modules/authentication/RegisterPage';

// KAVAN Platform Modules
import { DashboardPage }       from './modules/dashboard/DashboardPage';
import { TenantsPage }         from './modules/tenants/TenantsPage';
import { UsersPage }           from './modules/users/UsersPage';
import { RolesPermissionsPage } from './modules/roles/RolesPermissionsPage';
import { DevicesPage }         from './modules/devices/DevicesPage';
import { SecurityOverview }    from './modules/security/SecurityOverview';
import { IncidentsPage }       from './modules/security/IncidentsPage';
import { PoliciesPage }        from './modules/security/PoliciesPage';
import { AuditLogPage }        from './modules/audit/AuditLogPage';
import { SettingsPage }        from './modules/settings/SettingsPage';
import { ProductsPage }        from './modules/products/ProductsPage';
import { MarketplacePage }     from './modules/products/MarketplacePage';
import { SubscriptionListPage } from './modules/products/SubscriptionListPage';
import { LicensePage }         from './modules/products/LicensePage';

// Billing
import { BillingOverviewPage } from './modules/billing/BillingOverviewPage';
import { InvoicesPage } from './modules/billing/InvoicesPage';
import { PaymentsPage } from './modules/billing/PaymentsPage';

function App() {
  return (
    <Provider store={store}>
      <BrowserRouter>
        <Routes>
          {/* Public routes */}
          <Route path="/login"    element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* KAVAN Platform (authenticated) */}
          <Route
            element={
              <ProtectedRoute>
                <KavanLayout />
              </ProtectedRoute>
            }
          >
            {/* Dashboard */}
            <Route path="/dashboard" element={<DashboardPage />} />

            {/* Identity */}
            <Route path="/tenants" element={<TenantsPage />} />
            <Route path="/users"   element={<UsersPage />} />
            <Route path="/roles"   element={<RolesPermissionsPage />} />
            <Route path="/devices" element={<DevicesPage />} />

            {/* Security Center */}
            <Route path="/security"            element={<SecurityOverview />} />
            <Route path="/security/incidents"  element={<IncidentsPage />} />
            <Route path="/security/policies"   element={<PoliciesPage />} />

            {/* Platform & Marketplace */}
            <Route path="/products" element={<ProductsPage />} />
            <Route path="/marketplace" element={<MarketplacePage />} />
            <Route path="/subscriptions" element={<SubscriptionListPage />} />
            <Route path="/licenses" element={<LicensePage />} />

            {/* Billing */}
            <Route path="/billing" element={<BillingOverviewPage />} />
            <Route path="/billing/invoices" element={<InvoicesPage />} />
            <Route path="/billing/payments" element={<PaymentsPage />} />
            <Route
              path="/audit"
              element={
                <ProtectedRoute allowedRoles={['SUPER_ADMIN', 'TENANT_ADMIN', 'SECURITY_ANALYST']}>
                  <AuditLogPage />
                </ProtectedRoute>
              }
            />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>

          {/* Default redirect */}
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
        <Toaster position="top-right" richColors />
      </BrowserRouter>
    </Provider>
  );
}

export default App;
