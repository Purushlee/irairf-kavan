from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class AuthenticationLoginTests(SecurityTestCaseMixin):
    def test_valid_login(self):
        url = reverse('api_v1:auth:login')
        data = {
            'email': 'admin_a@dreamcadd.com',
            'password': 'password123'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access_token', response.data['data'])
        self.assertIn('refresh_token', response.data['data'])

    def test_invalid_password(self):
        url = reverse('api_v1:auth:login')
        data = {
            'email': 'admin_a@dreamcadd.com',
            'password': 'wrongpassword'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 401)
        self.assertIsNone(response.data.get('data'))

    def test_disabled_account_login(self):
        self.admin_a.status = 'SUSPENDED'
        self.admin_a.save()
        url = reverse('api_v1:auth:login')
        data = {
            'email': 'admin_a@dreamcadd.com',
            'password': 'password123'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 401)

    def test_brute_force_lockout_and_expiration(self):
        url = reverse('api_v1:auth:login')
        
        # 1. 4 failed attempts - user remains active
        for _ in range(4):
            response = self.client.post(url, {
                'email': 'admin_a@dreamcadd.com',
                'password': 'wrongpassword'
            }, format='json')
            self.assertEqual(response.status_code, 401)
            
        self.admin_a.refresh_from_db()
        self.assertEqual(self.admin_a.failed_login_count, 4)
        self.assertEqual(self.admin_a.status, 'ACTIVE')
        
        # 2. 5th failed attempt locks the user
        response = self.client.post(url, {
            'email': 'admin_a@dreamcadd.com',
            'password': 'wrongpassword'
        }, format='json')
        self.assertEqual(response.status_code, 401)
        
        self.admin_a.refresh_from_db()
        self.assertEqual(self.admin_a.failed_login_count, 5)
        self.assertEqual(self.admin_a.status, 'LOCKED')
        self.assertIsNotNone(self.admin_a.locked_until)
        
        # 3. Correct password during lock is blocked
        response = self.client.post(url, {
            'email': 'admin_a@dreamcadd.com',
            'password': 'password123'
        }, format='json')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data.get('message'), "Invalid email or password.")
        
        # 4. Inactive/locked JWT is blocked per request
        from apps.authentication.services.token_service import TokenService
        access_token, _, _ = TokenService.generate_tokens(self.admin_a)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        response = self.client.get(reverse('api_v1:user-list'), format='json')
        self.assertEqual(response.status_code, 401)
        self.client.credentials() # Clear credentials
        
        # 5. Lock expires - login is allowed and resets counter
        from django.utils import timezone
        self.admin_a.locked_until = timezone.now() - timezone.timedelta(seconds=1)
        self.admin_a.save()
        
        response = self.client.post(url, {
            'email': 'admin_a@dreamcadd.com',
            'password': 'password123'
        }, format='json')
        self.assertEqual(response.status_code, 200)
        
        self.admin_a.refresh_from_db()
        self.assertEqual(self.admin_a.failed_login_count, 0)
        self.assertEqual(self.admin_a.status, 'ACTIVE')
        self.assertIsNone(self.admin_a.locked_until)

    def test_brute_force_preserves_suspended_state(self):
        url = reverse('api_v1:auth:login')
        from django.utils import timezone
        
        # Suspend user and set expired locked_until (from a past lock before suspension)
        self.admin_a.status = 'SUSPENDED'
        self.admin_a.locked_until = timezone.now() - timezone.timedelta(seconds=1)
        self.admin_a.save()
        
        # Try to login - should still be rejected since they are suspended!
        response = self.client.post(url, {
            'email': 'admin_a@dreamcadd.com',
            'password': 'password123'
        }, format='json')
        self.assertEqual(response.status_code, 401)
        
        # Verify status is still SUSPENDED (not reset to ACTIVE)
        self.admin_a.refresh_from_db()
        self.assertEqual(self.admin_a.status, 'SUSPENDED')
