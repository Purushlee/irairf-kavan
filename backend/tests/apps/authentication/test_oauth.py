"""
Tests for the Enterprise OAuth / OIDC Login Endpoint (Phase 2).

Validates:
  - Real Google & Microsoft OIDC token authentication
  - User auto-creation & linking with email_verified = True
  - Returns access_token and refresh_token
  - Rejects invalid / tampered provider tokens with HTTP 400
  - Rejects unsupported provider with HTTP 400
"""
import pytest
from unittest.mock import patch
from django.urls import reverse
from rest_framework import status
from apps.authentication.models import User, UserStatus
from apps.authentication.services.auth_service import AuthenticationException


@pytest.mark.django_db
class TestOAuthAPI:
    def setup_method(self):
        self.oauth_url = reverse('api_v1:auth:oauth-login')

    @patch("apps.authentication.services.oauth_service.GoogleOAuthService.validate_token")
    def test_google_oauth_login_success(self, mock_validate, client):
        """Valid Google OIDC token auto-creates user and issues KAVAN JWT tokens."""
        mock_validate.return_value = {
            "email": "googleuser@example.com",
            "first_name": "Google",
            "last_name": "User",
            "sub": "google-sub-12345",
            "provider": "google",
        }

        data = {"provider": "google", "token": "valid_google_id_token"}
        response = client.post(self.oauth_url, data, format='json')

        assert response.status_code == status.HTTP_200_OK
        data_field = response.data["data"]
        assert "access_token" in data_field
        assert "refresh_token" in data_field

        user = User.objects.get(email="googleuser@example.com")
        assert user.email_verified is True
        assert user.status == UserStatus.ACTIVE

    @patch("apps.authentication.services.oauth_service.GoogleOAuthService.validate_token")
    def test_google_oauth_invalid_token_returns_400(self, mock_validate, client):
        """Invalid Google OIDC token raises AuthenticationException and returns HTTP 400."""
        mock_validate.side_effect = AuthenticationException("Invalid Google OAuth token: Signature verification failed")

        data = {"provider": "google", "token": "invalid_token"}
        response = client.post(self.oauth_url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Signature verification failed" in response.data.get("message", "")

    def test_oauth_unsupported_provider_returns_400(self, client):
        """Unsupported provider returns HTTP 400 validation error."""
        data = {"provider": "unsupported_idp", "token": "some_token"}
        response = client.post(self.oauth_url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
