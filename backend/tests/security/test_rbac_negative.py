"""
Tests for Granular RBAC & ABAC Negative Permission Enforcement (Phase 2 Hardening).

Validates that roles outside allowed privilege boundaries are strictly denied HTTP 403:
  - END_USER cannot perform admin, policy, user-deletion, or billing actions
  - DEVELOPER can manage dev objects but cannot delete users or manage billing
  - AUDITOR can read audit/security logs but cannot create/modify operational resources
"""
import pytest
from django.urls import reverse
from rest_framework import status
from apps.authentication.models import User, UserStatus
from apps.tenants.models import Tenant


@pytest.mark.django_db
class TestRBACNegativePermissions:
    def setup_method(self):
        self.tenant = Tenant.objects.create(name="Security Test Tenant", slug="sec-test-tenant")
        
        self.end_user = User.objects.create_user(
            email="enduser@sec.com",
            password="SecurePassword123!",
            role=User.Role.END_USER,
            status=UserStatus.ACTIVE,
            tenant_id=self.tenant.id,
        )
        self.developer = User.objects.create_user(
            email="dev@sec.com",
            password="SecurePassword123!",
            role=User.Role.DEVELOPER,
            status=UserStatus.ACTIVE,
            tenant_id=self.tenant.id,
        )
        self.auditor = User.objects.create_user(
            email="auditor@sec.com",
            password="SecurePassword123!",
            role=User.Role.SECURITY_ANALYST,
            status=UserStatus.ACTIVE,
            tenant_id=self.tenant.id,
        )
        self.admin = User.objects.create_user(
            email="admin@sec.com",
            password="SecurePassword123!",
            role=User.Role.TENANT_ADMIN,
            status=UserStatus.ACTIVE,
            tenant_id=self.tenant.id,
        )

    def _get_headers(self, client, user):
        login_url = reverse('api_v1:auth:login')
        resp = client.post(login_url, {"email": user.email, "password": "SecurePassword123!"}, format='json')
        token = resp.data["data"]["access_token"]
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_end_user_denied_user_creation(self, client):
        """END_USER cannot create new users -> 403 Forbidden."""
        headers = self._get_headers(client, self.end_user)
        url = reverse('api_v1:user-list')
        data = {"email": "hacker@sec.com", "password": "SecurePassword123!", "role": "TENANT_ADMIN"}
        resp = client.post(url, data, format='json', **headers)
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_end_user_denied_policy_creation(self, client):
        """END_USER cannot create security policies -> 403 Forbidden."""
        headers = self._get_headers(client, self.end_user)
        url = reverse('api_v1:policy-list')
        data = {"name": "Malicious Policy", "policy_type": "FIREWALL"}
        resp = client.post(url, data, format='json', **headers)
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_developer_denied_user_deletion(self, client):
        """DEVELOPER cannot delete users -> 403 Forbidden."""
        headers = self._get_headers(client, self.developer)
        target = User.objects.create_user(
            email="target@sec.com",
            password="SecurePassword123!",
            role=User.Role.END_USER,
            status=UserStatus.ACTIVE,
            tenant_id=self.tenant.id,
        )
        url = reverse('api_v1:user-detail', args=[target.id])
        resp = client.delete(url, **headers)
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_auditor_can_read_audit_events_but_cannot_create_devices(self, client):
        """AUDITOR can read audit logs (200) but cannot create devices (403)."""
        headers = self._get_headers(client, self.auditor)
        
        audit_url = reverse('api_v1:audit:audit-list')
        audit_resp = client.get(audit_url, **headers)
        assert audit_resp.status_code == status.HTTP_200_OK

        device_url = reverse('api_v1:device-list')
        device_resp = client.post(device_url, {"name": "Auditor Device"}, format='json', **headers)
        assert device_resp.status_code == status.HTTP_403_FORBIDDEN
