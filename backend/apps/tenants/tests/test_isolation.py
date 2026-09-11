from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class TenantIsolationTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_see_other_tenants(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:tenant-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        
        # Should only see their own tenant
        tenants = response.data.get('data', [])
        self.assertEqual(len(tenants), 1)
        self.assertEqual(tenants[0]['id'], str(self.tenant_a.id))

    def test_tenant_admin_cannot_access_other_tenant_details(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:tenant-detail', args=[self.tenant_b.id])
        
        # Either 404 because of queryset scoping or 403 because of permissions
        # Our revised rule: resource isolation should return 404 to hide existence
        self.assertIsolation('get', url)
        self.assertIsolation('patch', url, data={"name": "Hacked Name"})
        self.assertIsolation('delete', url)

    def test_security_analyst_cannot_access_other_tenant_details(self):
        self.authenticate(self.sec_a)
        url = reverse('api_v1:tenant-detail', args=[self.tenant_b.id])
        self.assertIsolation('get', url)

    def test_super_admin_can_access_all_tenants(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:tenant-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        
        # Should see both tenants
        tenant_ids = [t['id'] for t in response.data.get('data', [])]
        self.assertIn(str(self.tenant_a.id), tenant_ids)
        self.assertIn(str(self.tenant_b.id), tenant_ids)
