from rest_framework.test import APITestCase
from .factories import (
    create_tenant, create_user, create_super_admin,
    create_device, create_security_event, create_incident, create_policy
)

class SecurityTestCaseMixin(APITestCase):
    def setUp(self):
        # 1. Tenants
        self.tenant_a = create_tenant("Dream CADD", "dreamcadd")
        self.tenant_b = create_tenant("GAMPS", "gamps")

        # 2. Users (Tenant A)
        self.admin_a = create_user(self.tenant_a, "admin_a@dreamcadd.com", "TENANT_ADMIN")
        self.sec_a = create_user(self.tenant_a, "sec_a@dreamcadd.com", "SECURITY_ANALYST")
        self.dev_a = create_user(self.tenant_a, "dev_a@dreamcadd.com", "DEVELOPER")
        self.user_a = create_user(self.tenant_a, "user_a@dreamcadd.com", "END_USER")

        # 3. Users (Tenant B)
        self.admin_b = create_user(self.tenant_b, "admin_b@gamps.com", "TENANT_ADMIN")
        self.sec_b = create_user(self.tenant_b, "sec_b@gamps.com", "SECURITY_ANALYST")

        # 4. Super Admin
        self.super_admin = create_super_admin("super@kavan.com")

        # 5. Resources (Tenant A)
        self.device_a = create_device(self.tenant_a, "DEV-A-01")
        self.event_a = create_security_event(self.tenant_a, "LOGIN_FAILED")
        self.incident_a = create_incident(self.tenant_a, "Suspicious Activity A")
        self.policy_a = create_policy(self.tenant_a, "Block Legacy A")

        # 6. Resources (Tenant B)
        self.device_b = create_device(self.tenant_b, "DEV-B-01")
        self.event_b = create_security_event(self.tenant_b, "MALWARE_DETECTED")
        self.incident_b = create_incident(self.tenant_b, "Malware B")
        self.policy_b = create_policy(self.tenant_b, "Block Legacy B")

    def authenticate(self, user):
        from apps.authentication.services.token_service import TokenService
        access_token, _, _ = TokenService.generate_tokens(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        self.current_user = user

    def assertIsolation(self, method, url, data=None):
        """
        Helper to assert cross-tenant accesses return 404 Not Found.
        """
        response = getattr(self.client, method)(url, data=data, format='json')
        self.assertEqual(
            response.status_code, 404,
            f"Expected 404 for cross-tenant {method.upper()} {url}, got {response.status_code}"
        )

    def assertPermissionDenied(self, method, url, data=None):
        """
        Helper to assert role-based accesses return 403 Forbidden.
        """
        response = getattr(self.client, method)(url, data=data, format='json')
        self.assertEqual(
            response.status_code, 403,
            f"Expected 403 for RBAC denial {method.upper()} {url}, got {response.status_code}"
        )
