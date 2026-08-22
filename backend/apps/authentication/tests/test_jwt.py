from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse
from rest_framework_simplejwt.tokens import RefreshToken
import time

class JWTAuthenticationTests(SecurityTestCaseMixin):
    def test_anonymous_access(self):
        url = reverse('users-list') # Assuming this is the name
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)

    def test_invalid_jwt(self):
        url = reverse('users-list')
        self.client.credentials(HTTP_AUTHORIZATION='Bearer garbage_token')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)
        
    def test_expired_jwt(self):
        refresh = RefreshToken.for_user(self.admin_a)
        access = refresh.access_token
        access.set_exp(lifetime=-1) # Force expire
        
        url = reverse('users-list')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)

    def test_tenant_id_header_spoofing(self):
        # A user from Tenant A tries to inject X-Tenant-ID for Tenant B
        self.authenticate(self.admin_a)
        url = reverse('users-list')
        response = self.client.get(url, HTTP_X_TENANT_ID=str(self.tenant_b.id), format='json')
        
        self.assertEqual(response.status_code, 200)
        
        # Verify the returned users only belong to Tenant A regardless of header
        for user_data in response.data:
            self.assertEqual(user_data['tenant_id'], str(self.tenant_a.id))
