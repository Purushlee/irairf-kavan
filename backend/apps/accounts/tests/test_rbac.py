from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class RBACTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_create_tenant(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:tenant-list')
        self.assertPermissionDenied('post', url, data={"name": "New Tenant", "slug": "newt"})

    def test_security_analyst_cannot_create_tenant(self):
        self.authenticate(self.sec_a)
        url = reverse('api_v1:tenant-list')
        self.assertPermissionDenied('post', url, data={"name": "New Tenant", "slug": "newt"})
        
    def test_developer_cannot_create_tenant(self):
        self.authenticate(self.dev_a)
        url = reverse('api_v1:tenant-list')
        self.assertPermissionDenied('post', url, data={"name": "New Tenant", "slug": "newt"})
        
    def test_enduser_cannot_create_tenant(self):
        self.authenticate(self.user_a)
        url = reverse('api_v1:tenant-list')
        self.assertPermissionDenied('post', url, data={"name": "New Tenant", "slug": "newt"})

    def test_tenant_admin_can_manage_own_users(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-list')
        response = self.client.post(url, data={
            "email": "new_user@dreamcadd.com",
            "password": "Password123!",
            "role": "DEVELOPER"
        }, format='json')
        self.assertEqual(response.status_code, 201)

    def test_security_analyst_cannot_manage_users(self):
        self.authenticate(self.sec_a)
        url = reverse('api_v1:user-list')
        self.assertPermissionDenied('post', url, data={
            "email": "new_user2@dreamcadd.com",
            "password": "Password123!",
            "role": "DEVELOPER"
        })

    def test_end_user_cannot_view_all_users(self):
        self.authenticate(self.user_a)
        url = reverse('api_v1:user-list')
        self.assertPermissionDenied('get', url)
        
    def test_end_user_can_view_own_profile(self):
        self.authenticate(self.user_a)
        url = reverse('api_v1:user-detail', args=[self.user_a.id])
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)

    def test_security_analyst_can_resolve_own_tenant_incident(self):
        self.authenticate(self.sec_a)
        url = reverse('api_v1:incident-resolve', args=[self.incident_a.id])
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 200)

    def test_security_analyst_cannot_resolve_other_tenant_incident(self):
        self.authenticate(self.sec_a)
        url = reverse('api_v1:incident-resolve', args=[self.incident_b.id])
        self.assertIsolation('post', url)
