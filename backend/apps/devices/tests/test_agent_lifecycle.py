import hashlib
import secrets
import time
from unittest import mock
from django.urls import reverse
from django.utils import timezone
from django.core.cache import cache
from tests.mixins import SecurityTestCaseMixin
from apps.devices.models import Device, DeviceEnrollmentToken, AgentIdentity, EnrollmentStatus, OperationalStatus, AgentHeartbeat, DeviceTelemetry
from apps.audit.models import AuditEvent, AuditEventType
from apps.security_events.models import SecurityEvent

class AgentLifecycleTests(SecurityTestCaseMixin):

    def setUp(self):
        super().setUp()
        cache.clear()
        
        # Register a pending device for Tenant A
        self.device_pending = Device.objects.create(
            device_id="device-pending-uuid",
            hostname="PC-PENDING-01",
            os="Windows 11",
            status='PENDING',
            enrollment_status=EnrollmentStatus.PENDING,
            operational_status=OperationalStatus.OFFLINE,
            tenant_id=self.tenant_a.id
        )
        self.raw_enroll_token = "KAVAN-securetoken123"
        self.token_hash = hashlib.sha256(self.raw_enroll_token.encode()).hexdigest()
        self.enrollment_token = DeviceEnrollmentToken.objects.create(
            device=self.device_pending,
            token_hash=self.token_hash,
            expires_at=timezone.now() + timezone.timedelta(minutes=10),
            is_used=False
        )

        # Register an already enrolled device for Tenant A
        self.device_enrolled = Device.objects.create(
            device_id="device-enrolled-uuid",
            hostname="PC-ENROLLED-02",
            os="Ubuntu 22.04",
            status='OFFLINE',
            enrollment_status=EnrollmentStatus.ENROLLED,
            operational_status=OperationalStatus.OFFLINE,
            tenant_id=self.tenant_a.id
        )
        self.raw_agent_cred = "AGENT-secretcred456"
        self.cred_hash = hashlib.sha256(self.raw_agent_cred.encode()).hexdigest()
        self.agent_identity = AgentIdentity.objects.create(
            device=self.device_enrolled,
            credential_hash=self.cred_hash,
            status='ACTIVE'
        )

    def test_tenant_admin_can_register_device_and_get_token(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:device-list')
        payload = {
            "hostname": "PC-NEW-03",
            "os": "macOS Sonoma",
            "ip_address": "192.168.1.15",
            "device_type": "LAPTOP",
            "environment": "STAGING",
            "description": "Developer Macbook"
        }
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIn('enrollment_token', response.data)
        self.assertTrue(response.data['enrollment_token'].startswith('KAVAN-'))
        
        # Verify enrollment token is created in DB
        device = Device.objects.unscoped().get(hostname="PC-NEW-03")
        self.assertIsNotNone(device.enrollment_token)
        self.assertEqual(device.enrollment_status, EnrollmentStatus.PENDING)
        self.assertEqual(device.operational_status, OperationalStatus.OFFLINE)
        
        # Case-insensitive hostname uniqueness test
        payload_dup = {
            "hostname": "pc-new-03",
            "os": "macOS"
        }
        response_dup = self.client.post(url, data=payload_dup, format='json')
        self.assertEqual(response_dup.status_code, 400)

    def test_agent_enrollment_success_and_replay_protection(self):
        url = reverse('api_v1:device-enroll')
        payload = {
            "enrollment_token": self.raw_enroll_token,
            "device_fingerprint": "client-hw-fingerprint-001"
        }
        
        # Successful enrollment
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIn('agent_credential', response.data)
        self.assertEqual(response.data['device_id'], self.device_pending.device_id)
        
        # Verify device state changed
        self.device_pending.refresh_from_db()
        self.assertEqual(self.device_pending.enrollment_status, EnrollmentStatus.ENROLLED)
        self.assertIsNotNone(self.device_pending.fingerprint_hash)
        self.assertEqual(self.device_pending.fingerprint_hash, hashlib.sha256("client-hw-fingerprint-001".encode()).hexdigest())
        
        # Token cannot be re-used (replay protection)
        response_replay = self.client.post(url, data=payload, format='json')
        self.assertEqual(response_replay.status_code, 400)

    def test_agent_enrollment_expired_token(self):
        self.enrollment_token.expires_at = timezone.now() - timezone.timedelta(minutes=1)
        self.enrollment_token.save()
        
        url = reverse('api_v1:device-enroll')
        payload = {
            "enrollment_token": self.raw_enroll_token,
            "device_fingerprint": "client-hw-fingerprint-001"
        }
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 400)

    def test_agent_enrollment_payload_size_limit(self):
        url = reverse('api_v1:device-enroll')
        payload = {
            "enrollment_token": self.raw_enroll_token,
            "device_fingerprint": "x" * 15000  # exceeds 10KB size limit
        }
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 413)

    def test_agent_authentication_success_and_failure(self):
        url = reverse('api_v1:device-heartbeat')
        
        # 1. Valid Agent Credential
        payload = {
            "timestamp": int(time.time()),
            "nonce": "random_nonce_1",
            "cpu_usage": 15.5,
            "memory_usage": 45.0,
            "disk_usage": 20.0,
            "agent_version": "1.0.0"
        }
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {self.raw_agent_cred}")
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 200)
        
        # Verify Device operational status and health metrics
        self.device_enrolled.refresh_from_db()
        self.assertEqual(self.device_enrolled.operational_status, OperationalStatus.ONLINE)
        
        # 2. Invalid Agent Credential
        self.client.credentials(HTTP_AUTHORIZATION="Agent AGENT-invalidcred")
        response_invalid = self.client.post(url, data=payload, format='json')
        self.assertEqual(response_invalid.status_code, 401)
        
        # 3. Blocked Device rejection
        self.device_enrolled.operational_status = OperationalStatus.BLOCKED
        self.device_enrolled.status = 'BLOCKED'
        self.device_enrolled.save()
        
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {self.raw_agent_cred}")
        response_blocked = self.client.post(url, data=payload, format='json')
        self.assertEqual(response_blocked.status_code, 401)

    def test_heartbeat_replay_attacks_and_drift_window(self):
        url = reverse('api_v1:device-heartbeat')
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {self.raw_agent_cred}")
        
        # 1. Valid Request
        payload = {
            "timestamp": int(time.time()),
            "nonce": "nonce_replay_test",
            "cpu_usage": 12.0,
            "memory_usage": 30.0,
            "disk_usage": 40.0,
            "agent_version": "1.0.0"
        }
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 200)
        
        # 2. Replay Request (same nonce) fails
        response_replay = self.client.post(url, data=payload, format='json')
        self.assertEqual(response_replay.status_code, 400)
        self.assertIn("Replay attack detected", response_replay.data['error'])
        
        # 3. Drifted Request (outside 5 minutes window) fails
        payload_drifted = {
            "timestamp": int(time.time()) - 350,  # 350 seconds ago (drift > 300s)
            "nonce": "nonce_drift_test",
            "cpu_usage": 10.0,
            "memory_usage": 10.0
        }
        response_drift = self.client.post(url, data=payload_drifted, format='json')
        self.assertEqual(response_drift.status_code, 400)

    def test_heartbeat_utilization_degraded_status(self):
        url = reverse('api_v1:device-heartbeat')
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {self.raw_agent_cred}")
        
        # High CPU usage (>90%) trigger degraded status
        payload = {
            "timestamp": int(time.time()),
            "nonce": "nonce_degraded_test",
            "cpu_usage": 95.0,
            "memory_usage": 40.0,
            "disk_usage": 30.0,
            "agent_version": "1.0.0"
        }
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 200)
        
        self.device_enrolled.refresh_from_db()
        self.assertEqual(self.device_enrolled.operational_status, OperationalStatus.DEGRADED)

    def test_telemetry_payload_size_and_depth_limits(self):
        url = reverse('api_v1:device-telemetry')
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {self.raw_agent_cred}")
        
        # 1. Depth > 3 is rejected
        payload_deep = {
            "level1": {
                "level2": {
                    "level3": {
                        "level4": "too_deep"
                    }
                }
            }
        }
        response_deep = self.client.post(url, data=payload_deep, format='json')
        self.assertEqual(response_deep.status_code, 400)
        
        # 2. Size > 50KB is rejected
        payload_large = {
            "data": "x" * 55000
        }
        response_large = self.client.post(url, data=payload_large, format='json')
        self.assertEqual(response_large.status_code, 413)
        
        # 3. Valid telemetry with Suspicious process logs triggers SecurityEvent
        payload_sec = {
            "processes": ["explorer.exe", "chrome.exe", "mimikatz.exe"]
        }
        response_sec = self.client.post(url, data=payload_sec, format='json')
        self.assertEqual(response_sec.status_code, 200)
        
        # Verify SecurityEvent was generated
        sec_event = SecurityEvent.objects.unscoped().filter(device=self.device_enrolled).first()
        self.assertIsNotNone(sec_event)
        self.assertEqual(sec_event.event_type, "SUSPICIOUS_PROCESS_DETECTED")
        self.assertEqual(sec_event.severity, "HIGH")

    def test_credential_rotation_and_revocation(self):
        self.authenticate(self.admin_a)
        
        # 1. Rotate credentials
        url_rotate = reverse('api_v1:device-rotate-credential', args=[self.device_enrolled.id])
        response_rotate = self.client.post(url_rotate, format='json')
        self.assertEqual(response_rotate.status_code, 200)
        self.assertIn('agent_credential', response_rotate.data)
        
        new_raw_cred = response_rotate.data['agent_credential']
        
        # Old credential should now be invalid
        url_heartbeat = reverse('api_v1:device-heartbeat')
        payload = {
            "timestamp": int(time.time()),
            "nonce": "nonce_rotate_test_1",
            "cpu_usage": 10.0,
            "memory_usage": 10.0
        }
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {self.raw_agent_cred}")
        res_old = self.client.post(url_heartbeat, data=payload, format='json')
        self.assertEqual(res_old.status_code, 401)
        
        # New credential should work
        payload["nonce"] = "nonce_rotate_test_2"
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {new_raw_cred}")
        res_new = self.client.post(url_heartbeat, data=payload, format='json')
        self.assertEqual(res_new.status_code, 200)
        
        # 2. Revoke device
        self.client.credentials()
        self.authenticate(self.admin_a)
        url_revoke = reverse('api_v1:device-revoke', args=[self.device_enrolled.id])
        res_revoke = self.client.post(url_revoke, format='json')
        self.assertEqual(res_revoke.status_code, 200)
        
        # New rotated credential should now fail
        payload["nonce"] = "nonce_rotate_test_3"
        res_revoked_fail = self.client.post(url_heartbeat, data=payload, format='json')
        self.assertEqual(res_revoked_fail.status_code, 401)

    def test_tenant_isolation_boundary_enforcement(self):
        # Authenticate Agent A from Tenant A
        self.client.credentials(HTTP_AUTHORIZATION=f"Agent {self.raw_agent_cred}")
        
        # Try to execute a list request (restricted to Developers/Admins, should fail)
        url_list = reverse('api_v1:device-list')
        res_list = self.client.get(url_list)
        self.assertEqual(res_list.status_code, 401)  # fails due to AgentPrincipal not being a normal User/RBAC principal
