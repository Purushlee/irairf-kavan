from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse
from apps.accounts.models import UserSession

class SessionSecurityTests(SecurityTestCaseMixin):
    def test_revoked_session_blocks_access(self):
        # Authenticate first
        self.authenticate(self.admin_a)
        
        url = reverse('api_v1:user-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)
        
        # Retrieve the session generated during authentication
        session = UserSession.objects.filter(user=self.admin_a, is_active=True).first()
        self.assertIsNotNone(session)
        
        # Revoke session
        session.is_active = False
        session.save()
        
        # Subsequent requests with same token must be blocked (401)
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)

    def test_disabled_account_blocks_existing_token(self):
        self.authenticate(self.admin_a)
        
        url = reverse('api_v1:user-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 200)

        # Disable the account
        self.admin_a.status = 'SUSPENDED'
        self.admin_a.save()

        # The token should now be rejected if we check account status per request
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)

    def test_force_logout_revokes_all_sessions(self):
        self.authenticate(self.admin_a)
        session = UserSession.objects.filter(user=self.admin_a, is_active=True).first()
        self.assertIsNotNone(session)
        
        # Call force logout
        url = reverse('api_v1:user-force-logout', args=[self.admin_a.id])
        self.authenticate(self.super_admin)
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 200)
        
        # Verify session is inactive
        session.refresh_from_db()
        self.assertFalse(session.is_active)

    def test_password_reset_revokes_all_sessions(self):
        self.authenticate(self.admin_a)
        session = UserSession.objects.filter(user=self.admin_a, is_active=True).first()
        self.assertIsNotNone(session)
        
        # Call password reset
        url = reverse('api_v1:user-reset-password', args=[self.admin_a.id])
        self.authenticate(self.super_admin)
        response = self.client.post(url, {'password': 'newpassword123'}, format='json')
        self.assertEqual(response.status_code, 200)
        
        # Verify session is inactive
        session.refresh_from_db()
        self.assertFalse(session.is_active)
