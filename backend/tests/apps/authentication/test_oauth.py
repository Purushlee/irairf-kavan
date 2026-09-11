"""
Tests for the OAuth Login endpoint.

Phase 1 Status: OAuth login returns HTTP 501 (Not Implemented).
The old test was asserting HTTP 200 and checking for 'access_token' in the response,
which validated FAKE/STUB behaviour (a hardcoded mock_oauth_jwt was returned
for any caller — a security vulnerability allowing forged auth sessions).

Phase 2 will implement real OAuth providers:
  - Google (google-auth library + public cert verification)
  - Microsoft Entra ID
  - LDAP / Active Directory
  - SAML

At that point these tests should be updated to mock the provider's token
validation and assert that a real KAVAN JWT is returned for a valid provider token.
"""
import pytest
from django.urls import reverse
from rest_framework import status


@pytest.mark.django_db
class TestOAuthAPI:
    def setup_method(self):
        self.oauth_url = reverse('api_v1:auth:oauth-login')

    def test_oauth_login_returns_501_phase1(self, client):
        """
        Phase 1: OAuth login is safely disabled.
        The previous implementation returned a hardcoded mock JWT to ANY caller
        regardless of the token provided — this was a critical auth bypass.
        Correct Phase 1 behaviour is 501 until real OAuth is implemented.
        """
        data = {"provider": "google", "token": "any_token_value"}
        response = client.post(self.oauth_url, data, format='json')
        assert response.status_code == status.HTTP_501_NOT_IMPLEMENTED
        # Must NOT return an access token in Phase 1
        data_field = response.data.get("data") or {}
        assert "access_token" not in data_field

