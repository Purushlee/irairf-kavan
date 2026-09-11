from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class PolicyIsolationTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_access_other_tenant_policies(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:policy-detail', args=[self.policy_b.id])
        
        self.assertIsolation('get', url)
        self.assertIsolation('patch', url, data={"is_active": False})
        self.assertIsolation('delete', url)
        
        self.policy_b.refresh_from_db()
        self.assertTrue(self.policy_b.is_active)
