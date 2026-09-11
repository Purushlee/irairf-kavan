from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse
from apps.devices.models import Device
from apps.security_events.models import SecurityEvent
from apps.incidents.models import Incident
from apps.policies.models import Policy
from common.tenant.context import clear_tenant_context


class TenantIsolationIntegrityTests(SecurityTestCaseMixin):
    def test_cross_tenant_read_blocks_and_hides(self):
        # Authenticate as Tenant A Admin
        self.authenticate(self.admin_a)

        # 1. Device scoping
        url = reverse('api_v1:device-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        device_ids = [d['id'] for d in response.data.get('data', [])]
        self.assertIn(str(self.device_a.id), device_ids)
        self.assertNotIn(str(self.device_b.id), device_ids)

        detail_url = reverse('api_v1:device-detail', args=[self.device_b.id])
        response = self.client.get(detail_url, format='json')
        self.assertEqual(response.status_code, 404)

        # 2. SecurityEvent scoping
        url = reverse('api_v1:security-event-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        event_ids = [e['id'] for e in response.data.get('data', [])]
        self.assertIn(str(self.event_a.id), event_ids)
        self.assertNotIn(str(self.event_b.id), event_ids)

        # 3. Incident scoping
        url = reverse('api_v1:incident-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        incident_ids = [i['id'] for i in response.data.get('data', [])]
        self.assertIn(str(self.incident_a.id), incident_ids)
        self.assertNotIn(str(self.incident_b.id), incident_ids)

        detail_url = reverse('api_v1:incident-detail', args=[self.incident_b.id])
        response = self.client.get(detail_url, format='json')
        self.assertEqual(response.status_code, 404)

        # 4. Policy scoping
        url = reverse('api_v1:policy-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        policy_ids = [p['id'] for p in response.data.get('data', [])]
        self.assertIn(str(self.policy_a.id), policy_ids)
        self.assertNotIn(str(self.policy_b.id), policy_ids)

        detail_url = reverse('api_v1:policy-detail', args=[self.policy_b.id])
        response = self.client.get(detail_url, format='json')
        self.assertEqual(response.status_code, 404)

    def test_cross_tenant_write_blocks_and_preserves(self):
        self.authenticate(self.admin_a)

        # Device check
        detail_url = reverse('api_v1:device-detail', args=[self.device_b.id])
        response = self.client.patch(detail_url, {'hostname': 'hacked-device'}, format='json')
        self.assertEqual(response.status_code, 404)
        self.device_b.refresh_from_db()
        self.assertEqual(self.device_b.hostname, 'DEV-B-01')

        response = self.client.delete(detail_url, format='json')
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Device.objects.unscoped().filter(id=self.device_b.id).exists())

        # Incident check
        detail_url = reverse('api_v1:incident-detail', args=[self.incident_b.id])
        response = self.client.patch(detail_url, {'title': 'hacked-title'}, format='json')
        self.assertEqual(response.status_code, 404)
        self.incident_b.refresh_from_db()

        response = self.client.delete(detail_url, format='json')
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Incident.objects.unscoped().filter(id=self.incident_b.id).exists())

        # Policy check
        detail_url = reverse('api_v1:policy-detail', args=[self.policy_b.id])
        response = self.client.patch(detail_url, {'name': 'hacked-name'}, format='json')
        self.assertEqual(response.status_code, 404)
        self.policy_b.refresh_from_db()
        self.assertEqual(self.policy_b.name, 'Block Legacy B')

        response = self.client.delete(detail_url, format='json')
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Policy.objects.unscoped().filter(id=self.policy_b.id).exists())

    def test_mass_assignment_tenant_spoofing_blocks(self):
        self.authenticate(self.admin_a)

        # 1. Post creation spoofing check
        url = reverse('api_v1:policy-list')
        data = {
            'name': 'Spoofed Policy',
            'policy_type': 'ACCESS',
            'tenant_id': str(self.tenant_b.id)
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 201)
        policy_id = response.data.get('id')
        policy = Policy.objects.unscoped().get(id=policy_id)
        self.assertEqual(policy.tenant_id, self.tenant_a.id)

        # 2. Patch update spoofing check (tenant immutability)
        detail_url = reverse('api_v1:policy-detail', args=[self.policy_a.id])
        response = self.client.patch(detail_url, {'tenant': str(self.tenant_b.id)}, format='json')
        self.assertIn(response.status_code, [400, 500])
        self.policy_a = Policy.objects.unscoped().get(id=self.policy_a.id)
        self.assertEqual(self.policy_a.tenant_id, self.tenant_a.id)

    def test_no_tenant_context_fails_closed(self):
        clear_tenant_context()

        # Scoped manager must return empty list (fail closed)
        self.assertEqual(Device.objects.all().count(), 0)
        self.assertEqual(SecurityEvent.objects.all().count(), 0)
        self.assertEqual(Incident.objects.all().count(), 0)
        self.assertEqual(Policy.objects.all().count(), 0)

    def test_super_admin_bypasses_and_accesses_globally(self):
        self.authenticate(self.super_admin)

        # Device scope
        url = reverse('api_v1:device-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        device_ids = [d['id'] for d in response.data.get('data', [])]
        self.assertIn(str(self.device_a.id), device_ids)
        self.assertIn(str(self.device_b.id), device_ids)

        detail_url = reverse('api_v1:device-detail', args=[self.device_b.id])
        response = self.client.get(detail_url, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.get('hostname'), 'DEV-B-01')
