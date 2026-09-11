"""
Tests for the Email Verification endpoint.

Phase 1 Status: Email verification returns HTTP 501 (Not Implemented).
The old test was asserting HTTP 200 which validated FAKE/STUB behaviour
that bypassed token checking entirely.

Phase 2 will implement real token-based verification. At that point:
  - This test should be updated to assert HTTP 200 for a valid token
  - A new test should assert HTTP 400 for an expired/invalid token
  - A new test should assert HTTP 200 actually sets user.is_email_verified = True
"""
import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestEmailVerificationAPI:
    def setup_method(self):
        self.verify_url = reverse('api_v1:auth:verify-email')

    def test_verify_email_returns_501_phase1(self, client):
        """
        Phase 1: Email verification endpoint is safely disabled.
        The previous implementation returned 200 for ANY token (bypassing verification).
        The correct Phase 1 behaviour is 501 until real token lookup is implemented.
        """
        data = {"token": "any_token_value"}
        response = client.post(self.verify_url, data, format='json')
        assert response.status_code == status.HTTP_501_NOT_IMPLEMENTED
        assert "Phase 2" in response.data.get("message", "") or "not yet" in response.data.get("message", "").lower()

    def test_verify_email_missing_token_returns_400(self, client):
        """Validation still fires before the 501 check — missing token is 400."""
        data = {}
        response = client.post(self.verify_url, data, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
