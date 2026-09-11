"""
Tests for the Real Token-Based Email Verification Endpoint (Phase 2).

Validates:
  - Registration issues a hashed verification token
  - Valid token verification marks user.email_verified = True and status = ACTIVE
  - Single-use token enforcement (re-using token returns HTTP 400)
  - Invalid / missing token validation
"""
import pytest
from django.urls import reverse
from rest_framework import status
from apps.authentication.models import User, UserStatus, EmailVerification
from apps.authentication.services.auth_service import AuthService


@pytest.mark.django_db
class TestEmailVerificationAPI:
    def setup_method(self):
        self.verify_url = reverse('api_v1:auth:verify-email')
        self.register_url = reverse('api_v1:auth:register')

    def test_registration_and_real_email_verification_success(self, client):
        """User registers, receives verification_token, and successfully verifies email."""
        register_data = {
            "email": "verifytest@example.com",
            "password": "SecurePassword123!",
            "confirm_password": "SecurePassword123!",
            "first_name": "Test",
            "last_name": "User"
        }
        reg_resp = client.post(self.register_url, register_data, format='json')
        assert reg_resp.status_code == status.HTTP_201_CREATED
        token = reg_resp.data["data"]["verification_token"]
        assert token is not None

        user = User.objects.get(email="verifytest@example.com")
        assert user.email_verified is False
        assert user.status == UserStatus.PENDING

        # Now verify with token
        verify_resp = client.post(self.verify_url, {"token": token}, format='json')
        assert verify_resp.status_code == status.HTTP_200_OK

        user.refresh_from_db()
        assert user.email_verified is True
        assert user.status == UserStatus.ACTIVE

    def test_verify_email_single_use_enforcement(self, client):
        """Consuming the token once makes subsequent attempts fail with HTTP 400."""
        user, token = AuthService.register(
            email="reuse@example.com",
            password="SecurePassword123!",
            first_name="Reuse",
            last_name="Test"
        )
        # First verification succeeds
        resp1 = client.post(self.verify_url, {"token": token}, format='json')
        assert resp1.status_code == status.HTTP_200_OK

        # Second verification fails
        resp2 = client.post(self.verify_url, {"token": token}, format='json')
        assert resp2.status_code == status.HTTP_400_BAD_REQUEST

    def test_verify_email_invalid_token_returns_400(self, client):
        """Invalid token string returns HTTP 400."""
        response = client.post(self.verify_url, {"token": "invalid_token_12345"}, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_verify_email_missing_token_returns_400(self, client):
        """Missing token field returns HTTP 400."""
        response = client.post(self.verify_url, {}, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
