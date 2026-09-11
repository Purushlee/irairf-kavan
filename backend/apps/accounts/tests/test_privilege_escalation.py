from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class PrivilegeEscalationTests(SecurityTestCaseMixin):
    def test_enduser_cannot_escalate_to_super_admin(self):
        self.authenticate(self.user_a)
        url = reverse('api_v1:user-detail', args=[self.user_a.id])
        # Even if they can PATCH their own profile, they shouldn't be able to change role
        response = self.client.patch(url, data={"role": "SUPER_ADMIN"}, format='json')
        
        # Depending on implementation, it might be 403 or it might 200 but ignore the field.
        # We will check if the user's role actually changed.
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.role, 'END_USER', "End user was able to escalate privileges!")

    def test_tenant_admin_cannot_escalate_to_super_admin(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-detail', args=[self.admin_a.id])
        
        # Try to change own role
        self.client.patch(url, data={"role": "SUPER_ADMIN"}, format='json')
        
        self.admin_a.refresh_from_db()
        self.assertEqual(self.admin_a.role, 'TENANT_ADMIN', "Tenant admin was able to escalate to Super Admin!")

    def test_tenant_admin_cannot_create_super_admin(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-list')
        
        # Try to create a SUPER_ADMIN
        response = self.client.post(url, data={
            "email": "fake_super@dreamcadd.com",
            "password": "Password123!",
            "role": "SUPER_ADMIN"
        }, format='json')
        
        # Should be blocked, e.g., 403 or validation error
        self.assertNotEqual(response.status_code, 201, "Tenant Admin created a Super Admin!")
        if response.status_code == 201:
            # Fallback assertion if somehow it bypassed validation
            pass
