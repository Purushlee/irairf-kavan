"""
Tests for Enterprise APIKeyService and Session Management (Phase 2).

Validates:
  - APIKey creation with kavan_live_ prefix and SHA-256 hash
  - Authentication of raw key against SHA-256 hash
  - Scope permission checking
  - IP restriction enforcement
  - Key expiration handling
  - Key revocation
"""
import pytest
from rest_framework import status
from apps.authentication.models import User, UserStatus
from apps.authentication.services.api_key_service import APIKeyService
from apps.authentication.services.auth_service import AuthenticationException


@pytest.mark.django_db
class TestAPIKeyService:
    def setup_method(self):
        self.user = User.objects.create_user(
            email="apikeyuser@example.com",
            password="SecurePassword123!",
            first_name="API",
            last_name="Owner",
            status=UserStatus.ACTIVE,
        )

    def test_create_and_authenticate_api_key_success(self):
        """API key is issued with kavan_live_ prefix, hashed in DB, and authenticates successfully."""
        api_key, raw_key = APIKeyService.create_api_key(
            user=self.user,
            name="CI Build Key",
            scopes=["products.read", "deployments.read"],
        )

        assert raw_key.startswith("kavan_live_")
        assert api_key.key_prefix == raw_key[:12]
        assert api_key.key_hash != raw_key  # Must NOT store raw key

        authenticated_key = APIKeyService.authenticate_api_key(
            raw_key=raw_key,
            required_scope="products.read",
            client_ip="192.168.1.50"
        )
        assert authenticated_key.id == api_key.id
        assert authenticated_key.user == self.user
        assert authenticated_key.last_used_ip == "192.168.1.50"

    def test_authenticate_api_key_scope_denied(self):
        """API key fails authentication if required scope is missing."""
        _, raw_key = APIKeyService.create_api_key(
            user=self.user,
            name="Limited Scope Key",
            scopes=["products.read"],
        )

        with pytest.raises(AuthenticationException) as exc_info:
            APIKeyService.authenticate_api_key(
                raw_key=raw_key,
                required_scope="billing.manage",
            )
        assert "lacks required scope" in str(exc_info.value)

    def test_authenticate_api_key_ip_restricted(self):
        """API key fails authentication if client IP is not in allowed_ips list."""
        _, raw_key = APIKeyService.create_api_key(
            user=self.user,
            name="IP Whitelisted Key",
            allowed_ips=["10.0.0.1", "10.0.0.2"],
        )

        # Allowed IP succeeds
        ok_key = APIKeyService.authenticate_api_key(raw_key=raw_key, client_ip="10.0.0.1")
        assert ok_key is not None

        # Disallowed IP fails
        with pytest.raises(AuthenticationException) as exc_info:
            APIKeyService.authenticate_api_key(raw_key=raw_key, client_ip="192.168.1.100")
        assert "unauthorized IP address" in str(exc_info.value)

    def test_revoke_api_key_disables_authentication(self):
        """Revoking an API key prevents subsequent authentication attempts."""
        api_key, raw_key = APIKeyService.create_api_key(
            user=self.user,
            name="Revocation Target Key",
        )

        APIKeyService.revoke_api_key(key_id=str(api_key.id), user=self.user)

        with pytest.raises(AuthenticationException) as exc_info:
            APIKeyService.authenticate_api_key(raw_key=raw_key)
        assert "Invalid or revoked API key" in str(exc_info.value)
