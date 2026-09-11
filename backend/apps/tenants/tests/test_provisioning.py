import urllib.parse
from django.urls import reverse
from django.conf import settings
from tests.mixins import SecurityTestCaseMixin
from apps.tenants.models import Tenant, TenantSettings, TenantSubscription, TenantMembership
from apps.authentication.models import User, PasswordReset
from apps.audit.models import AuditEvent, AuditEventType

class TenantProvisioningTests(SecurityTestCaseMixin):

    def test_super_admin_can_provision_tenant(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:tenant-list')
        payload = {
            "name": "Acme Global",
            "plan": "PRO",
            "max_users": 15,
            "admin_email": "admin@acmeglobal.com",
            "admin_first_name": "Acme",
            "admin_last_name": "Admin",
            "mfa_required": True
        }
        
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIn('invite_link', response.data)
        self.assertIn('admin', response.data)
        
        # Verify Tenant
        tenant = Tenant.objects.get(name="Acme Global")
        self.assertEqual(tenant.plan, "PRO")
        
        # Verify Settings & Subscription
        settings_record = TenantSettings.objects.get(tenant=tenant)
        self.assertTrue(settings_record.mfa_required)
        subscription_record = TenantSubscription.objects.get(tenant=tenant)
        self.assertEqual(subscription_record.plan, "PRO")
        
        # Verify User
        user = User.objects.get(email="admin@acmeglobal.com")
        self.assertEqual(user.role, "TENANT_ADMIN")
        self.assertEqual(user.tenant_id, tenant.id)
        self.assertEqual(user.status, "PENDING")
        self.assertFalse(user.has_usable_password())
        
        # Verify Membership
        membership = TenantMembership.objects.get(user=user, tenant=tenant)
        self.assertEqual(membership.role, "TENANT_ADMIN")
        
        # Verify Audit Log Event
        audit_event = AuditEvent.objects.filter(event_type=AuditEventType.TENANT_CREATED).first()
        self.assertIsNotNone(audit_event)
        self.assertEqual(audit_event.user, self.super_admin)
        self.assertEqual(audit_event.metadata['admin_email'], "admin@acmeglobal.com")

    def test_non_super_admins_cannot_provision_tenant(self):
        url = reverse('api_v1:tenant-list')
        payload = {
            "name": "Acme Global",
            "admin_email": "admin@acmeglobal.com"
        }
        
        # Test Tenant Admin, Security Analyst, Developer, End User
        test_users = [self.admin_a, self.sec_a, self.dev_a, self.user_a]
        for user in test_users:
            self.authenticate(user)
            response = self.client.post(url, data=payload, format='json')
            self.assertEqual(response.status_code, 403)

    def test_transactional_rollback_on_duplicate_admin_email(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:tenant-list')
        
        initial_tenant_count = Tenant.objects.count()
        initial_user_count = User.objects.count()
        
        # Use existing email from mixin (e.g. admin_a@dreamcadd.com)
        payload = {
            "name": "Acme Rollback",
            "admin_email": "admin_a@dreamcadd.com"
        }
        
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertTrue(any(e['field'] == 'admin_email' for e in response.data['errors']))
        
        # Verify total DB state did NOT change
        self.assertEqual(Tenant.objects.count(), initial_tenant_count)
        self.assertEqual(User.objects.count(), initial_user_count)

    def test_case_insensitive_admin_email_uniqueness(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:tenant-list')
        
        # Use mixed-case of existing email
        payload = {
            "name": "Acme Case",
            "admin_email": "ADMIN_A@DREAMCADD.COM"
        }
        
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 400)

    def test_invitation_link_activation_workflow(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:tenant-list')
        payload = {
            "name": "Invite Workflow",
            "admin_email": "admin@inviteworkflow.com"
        }
        
        response = self.client.post(url, data=payload, format='json')
        self.assertEqual(response.status_code, 201)
        invite_link = response.data['invite_link']
        
        # Extract token and email from invite link
        parsed_url = urllib.parse.urlparse(invite_link)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        token = query_params['token'][0]
        email = query_params['email'][0]
        
        self.assertEqual(email, "admin@inviteworkflow.com")
        
        # Call reset-password endpoint to set password and activate account
        url_reset = reverse('api_v1:authentication:reset-password')
        payload_reset = {
            "token": token,
            "password": "NewSecurePassword123!",
            "confirm_password": "NewSecurePassword123!"
        }
        
        # Perform password reset activation
        self.client.logout()
        res_reset = self.client.post(url_reset, data=payload_reset, format='json')
        self.assertEqual(res_reset.status_code, 200)
        
        # Verify account is now ACTIVE
        user = User.objects.get(email="admin@inviteworkflow.com")
        self.assertEqual(user.status, "ACTIVE")
        self.assertTrue(user.has_usable_password())
        
        # Re-using the same token must fail
        res_reset_again = self.client.post(url_reset, data=payload_reset, format='json')
        self.assertEqual(res_reset_again.status_code, 400)
