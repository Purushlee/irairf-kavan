from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class IncidentIsolationTests(SecurityTestCaseMixin):
    def test_security_analyst_cannot_access_other_tenant_incidents(self):
        self.authenticate(self.sec_a)
        url = reverse('api_v1:incident-detail', args=[self.incident_b.id])
        
        self.assertIsolation('get', url)
        self.assertIsolation('patch', url, data={"status": "CLOSED"})
        self.assertIsolation('delete', url)
        
        # Verify db state
        self.incident_b.refresh_from_db()
        self.assertEqual(self.incident_b.status, "OPEN")
        
        resolve_url = reverse('api_v1:incident-resolve', args=[self.incident_b.id])
        self.assertIsolation('post', resolve_url)
