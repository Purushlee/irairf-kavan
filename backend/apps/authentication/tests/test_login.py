from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse

class AuthenticationLoginTests(SecurityTestCaseMixin):
    def test_valid_login(self):
        url = reverse('auth:login')
        data = {
            'email': 'admin_a@dreamcadd.com',
            'password': 'password123'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_invalid_password(self):
        url = reverse('auth:login')
        data = {
            'email': 'admin_a@dreamcadd.com',
            'password': 'wrongpassword'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 401)
        self.assertNotIn('access', response.data)

    def test_disabled_account_login(self):
        self.admin_a.status = 'SUSPENDED'
        self.admin_a.save()
        url = reverse('auth:login')
        data = {
            'email': 'admin_a@dreamcadd.com',
            'password': 'password123'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 401)
