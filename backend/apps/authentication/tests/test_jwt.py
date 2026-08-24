from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse
import time

class JWTAuthenticationTests(SecurityTestCaseMixin):
    def test_anonymous_access(self):
        url = reverse('api_v1:user-list') # Assuming this is the name
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)

    def test_invalid_jwt(self):
        url = reverse('api_v1:user-list')
        self.client.credentials(HTTP_AUTHORIZATION='Bearer garbage_token')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)
        
    def test_expired_jwt(self):
        import datetime
        from apps.authentication.services.token_service import TokenService
        
        now = datetime.datetime.now(datetime.timezone.utc)
        expired_payload = {
            'iss': TokenService.ISSUER,
            'sub': str(self.admin_a.id),
            'jti': 'test-expired-jti',
            'iat': int((now - datetime.timedelta(hours=2)).timestamp()),
            'exp': int((now - datetime.timedelta(hours=1)).timestamp()),
            'type': 'access',
            'role': self.admin_a.role,
        }
        import jwt
        expired_token = jwt.encode(expired_payload, TokenService.get_private_key(), algorithm=TokenService.ALGORITHM)
        
        url = reverse('api_v1:user-list')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired_token}')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, 401)

    def test_tenant_id_header_spoofing(self):
        # A user from Tenant A tries to inject X-Tenant-ID for Tenant B
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-list')
        response = self.client.get(url, HTTP_X_TENANT_ID=str(self.tenant_b.id), format='json')
        
        self.assertEqual(response.status_code, 200)
        
        # Verify the returned users only belong to Tenant A regardless of header
        for user_data in response.data.get('data', []):
            self.assertEqual(user_data['tenant_id'], str(self.tenant_a.id))
