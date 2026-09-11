from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse
from apps.authentication.models import User

class RBACHardeningTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_assign_super_admin(self):
        self.authenticate(self.admin_a)
        # Try to promote user_a to SUPER_ADMIN
        url = reverse('api_v1:user-assign-role', args=[self.user_a.id])
        response = self.client.post(url, data={"role": "SUPER_ADMIN"}, format='json')
        self.assertEqual(response.status_code, 400)
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.role, 'END_USER')

    def test_tenant_admin_cannot_assign_tenant_admin(self):
        self.authenticate(self.admin_a)
        # Try to promote user_a to TENANT_ADMIN (should fail because TENANT_ADMIN is not strictly below TENANT_ADMIN)
        url = reverse('api_v1:user-assign-role', args=[self.user_a.id])
        response = self.client.post(url, data={"role": "TENANT_ADMIN"}, format='json')
        self.assertEqual(response.status_code, 400)
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.role, 'END_USER')

    def test_tenant_admin_can_assign_strictly_lower_roles(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-assign-role', args=[self.user_a.id])
        # Try to promote user_a to SECURITY_ANALYST (should succeed)
        response = self.client.post(url, data={"role": "SECURITY_ANALYST"}, format='json')
        self.assertEqual(response.status_code, 200)
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.role, 'SECURITY_ANALYST')

    def test_super_admin_can_assign_any_role(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:user-assign-role', args=[self.user_a.id])
        response = self.client.post(url, data={"role": "SUPER_ADMIN"}, format='json')
        self.assertEqual(response.status_code, 200)
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.role, 'SUPER_ADMIN')

    def test_assign_invalid_role_fails(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-assign-role', args=[self.user_a.id])
        response = self.client.post(url, data={"role": "INVALID_ROLE"}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_tenant_admin_cannot_modify_super_admin(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-disable', args=[self.super_admin.id])
        
        # Cross-tenant Super Admin should return 404
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 404)
        
        # Same-tenant Super Admin should return 403
        self.super_admin.tenant_id = self.tenant_a.id
        self.super_admin.save()
        
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 403)
        self.super_admin.refresh_from_db()
        self.assertEqual(self.super_admin.status, 'ACTIVE')

    def test_tenant_admin_cannot_modify_other_tenant_user(self):
        self.authenticate(self.admin_a)
        # admin_b is in tenant_b. Should get 404 (isolation)
        url = reverse('api_v1:user-disable', args=[self.admin_b.id])
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 404)

    def test_self_role_or_tenant_tampering_blocked(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-detail', args=[self.admin_a.id])
        response = self.client.patch(url, data={"role": "SUPER_ADMIN"}, format='json')
        self.assertEqual(response.status_code, 400)
        self.admin_a.refresh_from_db()
        self.assertEqual(self.admin_a.role, 'TENANT_ADMIN')

        response = self.client.patch(url, data={"tenant_id": str(self.tenant_b.id)}, format='json')
        self.assertEqual(response.status_code, 400)
        self.admin_a.refresh_from_db()
        self.assertEqual(self.admin_a.tenant_id, self.tenant_a.id)

    def test_last_active_super_admin_protection(self):
        # Only one active Super Admin exists in SecurityTestCaseMixin (self.super_admin)
        self.authenticate(self.super_admin)
        url = reverse('api_v1:user-disable', args=[self.super_admin.id])
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 400)
        self.super_admin.refresh_from_db()
        self.assertEqual(self.super_admin.status, 'ACTIVE')

        # Demoting last super admin must fail
        url_role = reverse('api_v1:user-assign-role', args=[self.super_admin.id])
        response = self.client.post(url_role, data={"role": "TENANT_ADMIN"}, format='json')
        self.assertEqual(response.status_code, 400)

        # Deleting last super admin must fail
        url_del = reverse('api_v1:user-detail', args=[self.super_admin.id])
        response = self.client.delete(url_del, format='json')
        self.assertEqual(response.status_code, 400)

    def test_multiple_super_admins_can_disable_one(self):
        # Create a second active super admin
        second_super = User.objects.create_user(
            email="super2@kavan.com",
            password="Password123!",
            role="SUPER_ADMIN"
        )
        second_super.status = 'ACTIVE'
        second_super.save()

        self.authenticate(self.super_admin)
        url = reverse('api_v1:user-disable', args=[second_super.id])
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 200)
        second_super.refresh_from_db()
        self.assertEqual(second_super.status, 'DISABLED')

    def test_developer_and_analyst_policies_read(self):
        self.authenticate(self.dev_a)
        url_list = reverse('api_v1:policy-list')
        response = self.client.get(url_list, format='json')
        self.assertEqual(response.status_code, 200)

        url_detail = reverse('api_v1:policy-detail', args=[self.policy_a.id])
        response = self.client.get(url_detail, format='json')
        self.assertEqual(response.status_code, 200)

    def test_developer_and_analyst_policies_write_blocked(self):
        self.authenticate(self.dev_a)
        url_list = reverse('api_v1:policy-list')
        response = self.client.post(url_list, data={"name": "New Policy", "policy_type": "ACCESS"}, format='json')
        self.assertEqual(response.status_code, 403)

        url_detail = reverse('api_v1:policy-detail', args=[self.policy_a.id])
        response = self.client.patch(url_detail, data={"is_active": False}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_developer_and_analyst_devices_read(self):
        self.authenticate(self.dev_a)
        url_list = reverse('api_v1:device-list')
        response = self.client.get(url_list, format='json')
        self.assertEqual(response.status_code, 200)

    def test_developer_and_analyst_devices_write_blocked(self):
        self.authenticate(self.dev_a)
        url_list = reverse('api_v1:device-list')
        response = self.client.post(url_list, data={"hostname": "NEW-DEV"}, format='json')
        self.assertEqual(response.status_code, 403)

        url_block = reverse('api_v1:device-block', args=[self.device_a.id])
        response = self.client.post(url_block, format='json')
        self.assertEqual(response.status_code, 403)

    def test_developer_and_enduser_incidents_blocked(self):
        self.authenticate(self.dev_a)
        url_list = reverse('api_v1:incident-list')
        response = self.client.get(url_list, format='json')
        self.assertEqual(response.status_code, 403)

        self.authenticate(self.user_a)
        response = self.client.get(url_list, format='json')
        self.assertEqual(response.status_code, 403)

    def test_developer_and_enduser_dashboard_blocked(self):
        self.authenticate(self.dev_a)
        url_stats = reverse('api_v1:dashboard-stats')
        response = self.client.get(url_stats, format='json')
        self.assertEqual(response.status_code, 403)

        url_act = reverse('api_v1:dashboard-activity')
        response = self.client.get(url_act, format='json')
        self.assertEqual(response.status_code, 403)

    def test_bypass_attempts_fail(self):
        self.authenticate(self.user_a)
        url = reverse('api_v1:user-detail', args=[self.user_a.id])
        response = self.client.patch(url, data={
            "role": "SUPER_ADMIN",
            "tenant_id": str(self.tenant_b.id),
            "is_superuser": True,
            "is_staff": True
        }, format='json')
        # Should throw ValidationError (400) or ignore/block.
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.role, 'END_USER')
        self.assertEqual(self.user_a.tenant_id, self.tenant_a.id)
        self.assertFalse(self.user_a.is_superuser)
        self.assertFalse(self.user_a.is_staff)
