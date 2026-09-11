from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse
from apps.audit.models import AuditEvent

class AuditIntegrityTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_access_other_tenant_audit_logs(self):
        # We need a log for Tenant B
        AuditEvent.objects.create(
            tenant_id=self.tenant_b.id,
            user=self.admin_b,
            event_type='TEST_EVENT',
            ip_address='127.0.0.1'
        )
        
        self.authenticate(self.admin_a)
        url = reverse('api_v1:audit:audit-list')
        response = self.client.get(url, format='json')
        
        self.assertEqual(response.status_code, 200)
        # Should not see any logs for Tenant B
        for log in response.data.get('data', []):
            self.assertEqual(log['tenant_id'], str(self.tenant_a.id))

    def test_audit_logs_are_immutable(self):
        log = AuditEvent.objects.create(
            tenant_id=self.tenant_a.id,
            user=self.admin_a,
            event_type='TEST_EVENT',
            ip_address='127.0.0.1'
        )
        
        self.authenticate(self.super_admin)
        url = reverse('api_v1:audit:audit-detail', args=[log.id])
        
        response = self.client.patch(url, data={"event_type": "TAMPERED"}, format='json')
        self.assertIn(response.status_code, [403, 405])
        
        response = self.client.delete(url, format='json')
        self.assertIn(response.status_code, [403, 405])
        
        log.refresh_from_db()
        self.assertEqual(log.event_type, 'TEST_EVENT')
