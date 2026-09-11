import pyotp
from django.urls import reverse
from django.core.cache import cache
from django.contrib.auth.hashers import make_password, check_password
from tests.mixins import SecurityTestCaseMixin
from apps.authentication.models import User
from apps.accounts.models import UserSession, UserProfile
from common.utils.crypto import encrypt_mfa_secret, decrypt_mfa_secret
from config.auth_config import AuthConfig

class MFASecurityTests(SecurityTestCaseMixin):
    def setUp(self):
        super().setUp()
        # Reset caching between tests
        cache.clear()

    def test_mfa_setup_generates_encrypted_secret_and_qr_code(self):
        self.authenticate(self.user_a)
        url = reverse('api_v1:authentication:mfa-setup')
        response = self.client.post(url, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('secret', response.data['data'])
        self.assertIn('qr_code', response.data['data'])
        self.assertIn('otpauth_url', response.data['data'])

        # Verify secret is stored encrypted in the database
        self.user_a.profile.refresh_from_db()
        encrypted_secret = self.user_a.profile.totp_secret
        self.assertNotEqual(encrypted_secret, response.data['data']['secret'])
        
        # Verify it can be decrypted to match the returned secret
        decrypted = decrypt_mfa_secret(encrypted_secret)
        self.assertEqual(decrypted, response.data['data']['secret'])

        # Verify mfa_enabled is still False
        self.assertFalse(self.user_a.profile.mfa_enabled)

    def test_mfa_setup_restart_invalidates_old_secret(self):
        self.authenticate(self.user_a)
        url = reverse('api_v1:authentication:mfa-setup')
        
        # First setup
        res1 = self.client.post(url, format='json')
        secret1 = res1.data['data']['secret']

        # Second setup
        res2 = self.client.post(url, format='json')
        secret2 = res2.data['data']['secret']

        self.assertNotEqual(secret1, secret2)

        # Verify only the second one is decodable and matches database
        self.user_a.profile.refresh_from_db()
        current_decrypted = decrypt_mfa_secret(self.user_a.profile.totp_secret)
        self.assertEqual(current_decrypted, secret2)

    def test_mfa_setup_unverified_does_not_enable_mfa(self):
        self.authenticate(self.user_a)
        url_setup = reverse('api_v1:authentication:mfa-setup')
        self.client.post(url_setup, format='json')

        # Try logging in without verifying MFA
        # First logout
        self.client.logout()
        
        # Then login
        url_login = reverse('api_v1:authentication:login')
        response = self.client.post(url_login, data={
            "email": self.user_a.email,
            "password": "password123"
        }, format='json')
        
        # Should not require MFA since setup was never verified
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('mfa_required', response.data['data'])

    def test_mfa_verify_setup_with_invalid_otp_fails(self):
        self.authenticate(self.user_a)
        url_setup = reverse('api_v1:authentication:mfa-setup')
        self.client.post(url_setup, format='json')

        url_verify = reverse('api_v1:authentication:mfa-verify')
        response = self.client.post(url_verify, data={"code": "000000"}, format='json')
        self.assertEqual(response.status_code, 400)
        
        self.user_a.profile.refresh_from_db()
        self.assertFalse(self.user_a.profile.mfa_enabled)

    def test_mfa_verify_setup_with_valid_otp_activates_mfa_and_returns_backup_codes(self):
        self.authenticate(self.user_a)
        url_setup = reverse('api_v1:authentication:mfa-setup')
        res_setup = self.client.post(url_setup, format='json')
        secret = res_setup.data['data']['secret']

        # Generate valid code
        totp = pyotp.TOTP(secret)
        valid_code = totp.now()

        url_verify = reverse('api_v1:authentication:mfa-verify')
        response = self.client.post(url_verify, data={"code": valid_code}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('backup_codes', response.data['data'])
        self.assertEqual(len(response.data['data']['backup_codes']), 10)

        self.user_a.profile.refresh_from_db()
        self.assertTrue(self.user_a.profile.mfa_enabled)
        self.assertEqual(len(self.user_a.profile.mfa_backup_codes), 10)

    def test_mfa_challenge_flow_on_login(self):
        # Configure user_a with active MFA
        secret = pyotp.random_base32()
        self.user_a.profile.totp_secret = decrypt_mfa_secret(encrypt_mfa_secret(secret))
        self.user_a.profile.mfa_enabled = True
        self.user_a.profile.totp_secret = encrypt_mfa_secret(secret)
        self.user_a.profile.save()

        # Call Login
        url_login = reverse('api_v1:authentication:login')
        response = self.client.post(url_login, data={
            "email": self.user_a.email,
            "password": "password123"
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['data']['mfa_required'])
        self.assertIn('mfa_challenge_token', response.data['data'])

        challenge_token = response.data['data']['mfa_challenge_token']

        # Verify challenge token cannot access protected APIs (Dashboard, Users, Policies, Devices)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {challenge_token}')

        # 1. Dashboard
        url_dash = reverse('api_v1:dashboard-stats')
        res_dash = self.client.get(url_dash, format='json')
        self.assertEqual(res_dash.status_code, 403)  # blocked

        # 2. Users
        url_users = reverse('api_v1:user-list')
        res_users = self.client.get(url_users, format='json')
        self.assertEqual(res_users.status_code, 403)  # blocked

        # 3. Policies
        url_pol = reverse('api_v1:policy-list')
        res_pol = self.client.get(url_pol, format='json')
        self.assertEqual(res_pol.status_code, 403)  # blocked

        # 4. Setup (MFA Setup should also be blocked for challenge tokens)
        url_setup = reverse('api_v1:authentication:mfa-setup')
        res_setup = self.client.post(url_setup, format='json')
        self.assertEqual(res_setup.status_code, 403)

        # But MFA verification IS allowed
        totp = pyotp.TOTP(secret)
        url_verify = reverse('api_v1:authentication:mfa-verify')
        res_verify = self.client.post(url_verify, data={"code": totp.now()}, format='json')
        self.assertEqual(res_verify.status_code, 200)
        self.assertIn('access_token', res_verify.data['data'])

    def test_mfa_replay_attack_prevention(self):
        # Setup active MFA
        secret = pyotp.random_base32()
        self.user_a.profile.totp_secret = encrypt_mfa_secret(secret)
        self.user_a.profile.mfa_enabled = True
        self.user_a.profile.save()

        # Login to get challenge token
        url_login = reverse('api_v1:authentication:login')
        res_login = self.client.post(url_login, data={
            "email": self.user_a.email,
            "password": "password123"
        }, format='json')
        challenge_token = res_login.data['data']['mfa_challenge_token']

        # Verify once
        totp = pyotp.TOTP(secret)
        code = totp.now()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {challenge_token}')
        url_verify = reverse('api_v1:authentication:mfa-verify')
        response1 = self.client.post(url_verify, data={"code": code}, format='json')
        self.assertEqual(response1.status_code, 200)

        # Verify second time with SAME challenge token and SAME code (replay check)
        response2 = self.client.post(url_verify, data={"code": code}, format='json')
        self.assertEqual(response2.status_code, 400)  # should fail due to replay prevention

    def test_mfa_backup_code_consumption_single_use(self):
        # Setup active MFA
        secret = pyotp.random_base32()
        self.user_a.profile.totp_secret = encrypt_mfa_secret(secret)
        self.user_a.profile.mfa_enabled = True
        # Create a mock backup code
        raw_backup_code = "ABCD-1234"
        self.user_a.profile.mfa_backup_codes = [make_password(raw_backup_code)]
        self.user_a.profile.save()

        # Login to get challenge token
        url_login = reverse('api_v1:authentication:login')
        res_login = self.client.post(url_login, data={
            "email": self.user_a.email,
            "password": "password123"
        }, format='json')
        challenge_token = res_login.data['data']['mfa_challenge_token']

        # Verify with backup code
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {challenge_token}')
        url_verify = reverse('api_v1:authentication:mfa-verify')
        response1 = self.client.post(url_verify, data={"code": raw_backup_code}, format='json')
        self.assertEqual(response1.status_code, 200)

        # Refresh profile and verify backup code was removed
        self.user_a.profile.refresh_from_db()
        self.assertEqual(len(self.user_a.profile.mfa_backup_codes), 0)

        # Login again to get new challenge token
        res_login2 = self.client.post(url_login, data={
            "email": self.user_a.email,
            "password": "password123"
        }, format='json')
        challenge_token2 = res_login2.data['data']['mfa_challenge_token']

        # Verify using same backup code again (should fail)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {challenge_token2}')
        response2 = self.client.post(url_verify, data={"code": raw_backup_code}, format='json')
        self.assertEqual(response2.status_code, 400)

    def test_mfa_backup_codes_regeneration_invalidates_old_ones(self):
        # Setup active MFA
        secret = pyotp.random_base32()
        self.user_a.profile.totp_secret = encrypt_mfa_secret(secret)
        self.user_a.profile.mfa_enabled = True
        raw_backup_code = "ABCD-1234"
        self.user_a.profile.mfa_backup_codes = [make_password(raw_backup_code)]
        self.user_a.profile.save()

        # Authenticate fully (since regenerating backup codes requires IsMFAAuthenticated)
        # Login to get verified token
        self.client.logout()
        self.authenticate(self.user_a) # mixin bypasses MFA or provides full authenticated session

        # Regenerate backup codes
        url_regen = reverse('api_v1:authentication:mfa-backup-codes')
        response = self.client.post(url_regen, data={"password": "password123"}, format='json')
        self.assertEqual(response.status_code, 200)
        new_codes = response.data['data']['backup_codes']
        self.assertEqual(len(new_codes), 10)

        # Verify old backup code is invalid
        self.user_a.profile.refresh_from_db()
        for hashed in self.user_a.profile.mfa_backup_codes:
            self.assertFalse(check_password(raw_backup_code, hashed))

        # Verify new backup codes are in database
        self.assertTrue(check_password(new_codes[0], self.user_a.profile.mfa_backup_codes[0]))

    def test_mfa_disable_requires_password_reauth_and_clears_secrets(self):
        # Setup active MFA
        secret = pyotp.random_base32()
        self.user_a.profile.totp_secret = encrypt_mfa_secret(secret)
        self.user_a.profile.mfa_enabled = True
        self.user_a.profile.mfa_backup_codes = [make_password("ABCD-1234")]
        self.user_a.profile.save()

        # Login fully (IsMFAAuthenticated)
        self.authenticate(self.user_a)

        url_disable = reverse('api_v1:authentication:mfa-disable')
        
        # Try with invalid password
        res_fail = self.client.post(url_disable, data={"password": "wrongpassword"}, format='json')
        self.assertEqual(res_fail.status_code, 400)

        # Try with correct password
        res_success = self.client.post(url_disable, data={"password": "password123"}, format='json')
        self.assertEqual(res_success.status_code, 200)

        # Verify secrets are cleared
        self.user_a.profile.refresh_from_db()
        self.assertFalse(self.user_a.profile.mfa_enabled)
        self.assertIsNone(self.user_a.profile.totp_secret)
        self.assertEqual(len(self.user_a.profile.mfa_backup_codes), 0)

    def test_brute_force_lockout_blocks_verification(self):
        self.authenticate(self.user_a)
        url_setup = reverse('api_v1:authentication:mfa-setup')
        self.client.post(url_setup, format='json')

        url_verify = reverse('api_v1:authentication:mfa-verify')

        # Fail verification 5 times
        for _ in range(5):
            res = self.client.post(url_verify, data={"code": "000000"}, format='json')
            self.assertEqual(res.status_code, 400)

        # The 6th attempt should trigger 429 lockout
        res_lock = self.client.post(url_verify, data={"code": "000000"}, format='json')
        self.assertEqual(res_lock.status_code, 429)

    def test_tenant_settings_mfa_enforcement_policy(self):
        # Enable MFA required on tenant settings
        from apps.tenants.models import TenantSettings
        tenant_settings = TenantSettings.objects.get(tenant=self.tenant_a)
        tenant_settings.mfa_required = True
        tenant_settings.save()

        # user_a has MFA disabled. Logging in should trigger setup required
        url_login = reverse('api_v1:authentication:login')
        response = self.client.post(url_login, data={
            "email": self.user_a.email,
            "password": "password123"
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['data']['mfa_setup_required'])
        self.assertIn('mfa_setup_token', response.data['data'])

        setup_token = response.data['data']['mfa_setup_token']

        # Verify setup token cannot access general APIs
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {setup_token}')
        url_dash = reverse('api_v1:dashboard-stats')
        res_dash = self.client.get(url_dash, format='json')
        self.assertEqual(res_dash.status_code, 403)

        # Setup token CAN access setup
        url_setup = reverse('api_v1:authentication:mfa-setup')
        res_setup = self.client.post(url_setup, format='json')
        self.assertEqual(res_setup.status_code, 200)

    def test_super_admin_exempt_from_tenant_mfa_enforcement(self):
        # Enable MFA required on tenant settings
        from apps.tenants.models import TenantSettings
        tenant_settings = TenantSettings.objects.get(tenant=self.tenant_a)
        tenant_settings.mfa_required = True
        tenant_settings.save()

        # Assign tenant A to super admin
        self.super_admin.tenant_id = self.tenant_a.id
        self.super_admin.save()

        # Super Admin login should NOT trigger setup required (exempt)
        url_login = reverse('api_v1:authentication:login')
        response = self.client.post(url_login, data={
            "email": self.super_admin.email,
            "password": "password123"
        }, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('mfa_setup_required', response.data['data'])
        self.assertIn('access_token', response.data['data'])
