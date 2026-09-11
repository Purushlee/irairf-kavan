"""
KAVAN v6.0 — Enterprise API Key Service
============================================================
Handles programmatic API key issuance, secure SHA-256 hashing, scope validation,
IP restriction enforcement, and key lifecycle management.
"""

import secrets
import hashlib
from datetime import timedelta
from typing import List, Optional, Tuple
from django.utils import timezone

from apps.authentication.models import APIKey, User
from apps.authentication.services.auth_service import AuthenticationException


class APIKeyService:
    """
    Service for issuing, validating, and revoking enterprise API keys.
    """

    KEY_PREFIX = "kavan_live_"

    @classmethod
    def create_api_key(
        cls,
        user: User,
        name: str,
        scopes: Optional[List[str]] = None,
        expires_in_days: Optional[int] = None,
        allowed_ips: Optional[List[str]] = None,
    ) -> Tuple[APIKey, str]:
        """
        Generates a new API key (`kavan_live_...`). Stores only the SHA-256 hash.
        Returns tuple of (APIKey instance, raw_key_string).
        """
        if not name:
            raise AuthenticationException("API Key name is required.")

        raw_secret = secrets.token_urlsafe(32)
        raw_key = f"{cls.KEY_PREFIX}{raw_secret}"

        key_prefix = raw_key[:12]
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()

        expires_at = None
        if expires_in_days and expires_in_days > 0:
            expires_at = timezone.now() + timedelta(days=expires_in_days)

        api_key = APIKey.objects.create(
            user=user,
            name=name,
            key_prefix=key_prefix,
            key_hash=key_hash,
            tenant_id=user.tenant_id,
            scopes=scopes or ["*"],
            allowed_ips=allowed_ips or [],
            is_active=True,
            expires_at=expires_at,
        )

        return api_key, raw_key

    @classmethod
    def authenticate_api_key(
        cls,
        raw_key: str,
        required_scope: Optional[str] = None,
        client_ip: Optional[str] = None,
    ) -> APIKey:
        """
        Authenticates a raw API key string against stored SHA-256 hashes.
        Enforces active status, expiration, scope permissions, and IP whitelists.
        """
        if not raw_key or not raw_key.startswith(cls.KEY_PREFIX):
            raise AuthenticationException("Invalid API key format.")

        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        api_key = APIKey.objects.filter(key_hash=key_hash, is_active=True).select_related("user").first()

        if not api_key:
            raise AuthenticationException("Invalid or revoked API key.")

        # Expiration Check
        if api_key.expires_at and timezone.now() > api_key.expires_at:
            raise AuthenticationException("API key has expired.")

        # User Status Check
        if not api_key.user.is_active or api_key.user.status != "ACTIVE":
            raise AuthenticationException("API key owner user account is inactive or locked.")

        # Scope Check
        if required_scope:
            if "*" not in api_key.scopes and required_scope not in api_key.scopes:
                raise AuthenticationException(f"API key lacks required scope: {required_scope}")

        # IP Whitelist Check
        if api_key.allowed_ips and client_ip:
            if client_ip not in api_key.allowed_ips:
                raise AuthenticationException(f"API key request from unauthorized IP address: {client_ip}")

        # Update Last Used tracking
        api_key.last_used_at = timezone.now()
        if client_ip:
            api_key.last_used_ip = client_ip
        api_key.save(update_fields=["last_used_at", "last_used_ip"])

        return api_key

    @classmethod
    def revoke_api_key(cls, key_id: str, user: User) -> None:
        """Revokes an active API key."""
        qs = APIKey.objects.filter(id=key_id)
        if user.role != "SUPER_ADMIN":
            qs = qs.filter(user=user)
        key = qs.first()
        if not key:
            raise AuthenticationException("API Key not found or access denied.")

        key.is_active = False
        key.save(update_fields=["is_active"])
