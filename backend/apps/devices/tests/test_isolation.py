from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class DeviceIsolationTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_access_other_tenant_devices(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:device-detail', args=[self.device_b.id])
        
        # We expect 404 for IDOR protection
        self.assertIsolation('get', url)
        self.assertIsolation('patch', url, data={"status": "OFFLINE"})
        self.assertIsolation('delete', url)
        
        # Verify Database state did not change
        self.device_b.refresh_from_db()
        self.assertEqual(self.device_b.status, "ONLINE")

    def test_tenant_admin_can_access_own_devices(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:device-detail', args=[self.device_a.id])
        
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)

        response = self.client.patch(url, data={"status": "OFFLINE"}, format='json')
        self.assertEqual(response.status_code, 200)
        self.device_a.refresh_from_db()
        self.assertEqual(self.device_a.status, "OFFLINE")
