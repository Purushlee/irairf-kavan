from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class SecurityEventImmutabilityTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_update_or_delete_security_events(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:security-event-detail', args=[self.event_a.id])
        
        # Method Not Allowed (405) or Forbidden (403) depending on DRF setup
        response = self.client.patch(url, data={"severity": "LOW"}, format='json')
        self.assertIn(response.status_code, [403, 405])
        
        response = self.client.delete(url, format='json')
        self.assertIn(response.status_code, [403, 405])

    def test_super_admin_cannot_update_or_delete_security_events(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:security-event-detail', args=[self.event_a.id])
        
        response = self.client.patch(url, data={"severity": "LOW"}, format='json')
        self.assertIn(response.status_code, [403, 405])
        
        response = self.client.delete(url, format='json')
        self.assertIn(response.status_code, [403, 405])
