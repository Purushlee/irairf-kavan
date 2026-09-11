import hashlib
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Tuple, Optional

import jwt
from django.conf import settings
from django.core.cache import cache
from config.auth_config import AuthConfig
import os

from apps.authentication.models import User, RefreshToken


class TokenException(Exception):
    pass


class TokenService:
    """
    Enterprise token management service handling JWT generation, validation, 
    and Redis-based blacklisting for strict access control.
    """
    
    ACCESS_TOKEN_TTL = AuthConfig.JWT_ACCESS_TOKEN_TTL
    REFRESH_TOKEN_TTL = AuthConfig.JWT_REFRESH_TOKEN_TTL
    ISSUER = AuthConfig.JWT_ISSUER
    ALGORITHM = AuthConfig.JWT_ALGORITHM
    
    @classmethod
    def get_private_key(cls) -> str:
        """
        Returns the RSA private key.

        Loading order:
          1. settings.JWT_PRIVATE_KEY (env-var, used in production/Docker)
          2. File path from AuthConfig.JWT_PRIVATE_KEY_PATH (used in local dev)
        """
        key_from_env = getattr(settings, 'JWT_PRIVATE_KEY', '')
        if key_from_env:
            return key_from_env
        path = os.path.join(settings.BASE_DIR, AuthConfig.JWT_PRIVATE_KEY_PATH)
        try:
            with open(path, 'r') as f:
                return f.read()
        except FileNotFoundError:
            raise RuntimeError(
                f"RSA private key not found at '{path}'. "
                "Either generate keys via 'python gen_keys.py' (local dev) "
                "or set the JWT_PRIVATE_KEY environment variable (Docker/production)."
            )

    @classmethod
    def get_public_key(cls) -> str:
        """
        Returns the RSA public key.

        Loading order:
          1. settings.JWT_PUBLIC_KEY (env-var, used in production/Docker)
          2. File path from AuthConfig.JWT_PUBLIC_KEY_PATH (used in local dev)
        """
        key_from_env = getattr(settings, 'JWT_PUBLIC_KEY', '')
        if key_from_env:
            return key_from_env
        path = os.path.join(settings.BASE_DIR, AuthConfig.JWT_PUBLIC_KEY_PATH)
        try:
            with open(path, 'r') as f:
                return f.read()
        except FileNotFoundError:
            raise RuntimeError(
                f"RSA public key not found at '{path}'. "
                "Either generate keys via 'python gen_keys.py' (local dev) "
                "or set the JWT_PUBLIC_KEY environment variable (Docker/production)."
            )
    
    @classmethod
    def generate_tokens(cls, user: User, device_id: Optional[str] = None, ip_address: Optional[str] = None, user_agent: Optional[str] = None, mfa_verified: bool = True, purpose: Optional[str] = None) -> Tuple[str, Optional[str], datetime]:
        """
        Generates a new access token and optional refresh token pair for a user.
        Atomically records the user session in the database and links the JWT sid claim if not a challenge/setup token.
        """
        from config.auth_config import AuthConfig
        jti = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        
        is_challenge = purpose in ('mfa_challenge', 'mfa_setup_required')
        if is_challenge:
            expires_at = now + timedelta(seconds=AuthConfig.MFA_CHALLENGE_TTL)
        else:
            expires_at = now + timedelta(seconds=cls.ACCESS_TOKEN_TTL)
        
        from django.db import transaction
        from apps.accounts.models import UserSession
        
        if is_challenge:
            # Challenge tokens do not create a database UserSession or RefreshToken
            access_payload = {
                'iss': cls.ISSUER,
                'sub': str(user.id),
                'jti': jti,
                'iat': int(now.timestamp()),
                'exp': int(expires_at.timestamp()),
                'type': 'access',
                'role': getattr(user, 'role', 'CUSTOMER'),
                'mfa_verified': False,
                'purpose': purpose,
            }
            access_token = jwt.encode(access_payload, cls.get_private_key(), algorithm=cls.ALGORITHM)
            return access_token, None, expires_at
            
        with transaction.atomic():
            # 1. Create UserSession
            session_key = uuid.uuid4().hex
            user_session = UserSession.objects.create(
                user=user,
                session_key=session_key,
                ip_address=ip_address,
                user_agent=user_agent or "",
                is_active=True,
                tenant_id=user.tenant_id,
            )
            
            # 2. Generate Access Token (JWT) with sid claim mapping to user_session.id
            access_payload = {
                'iss': cls.ISSUER,
                'sub': str(user.id),
                'sid': str(user_session.id),
                'jti': jti,
                'iat': int(now.timestamp()),
                'exp': int(expires_at.timestamp()),
                'type': 'access',
                'role': getattr(user, 'role', 'CUSTOMER'),
                'mfa_verified': mfa_verified,
            }
            if purpose:
                access_payload['purpose'] = purpose
                
            access_token = jwt.encode(access_payload, cls.get_private_key(), algorithm=cls.ALGORITHM)
            
            # 3. Generate Refresh Token
            raw_refresh_token = f"{uuid.uuid4().hex}{uuid.uuid4().hex}"
            refresh_token_hash = cls._hash_token(raw_refresh_token)
            
            rt_expires_at = now + timedelta(seconds=cls.REFRESH_TOKEN_TTL)
            
            # Store refresh token linked to user_session
            RefreshToken.objects.create(
                user=user,
                session=user_session,
                token_hash=refresh_token_hash,
                device_id=device_id,
                ip_address=ip_address,
                expires_at=rt_expires_at
            )
            
        return access_token, raw_refresh_token, expires_at
        
    @classmethod
    def validate_access_token(cls, token: str) -> Dict[str, Any]:
        """
        Validates an access token signature, expiration, and checks the blacklist and user session.
        Returns the decoded payload if valid.
        """
        try:
            payload = jwt.decode(token, cls.get_public_key(), algorithms=[cls.ALGORITHM], issuer=cls.ISSUER)
            
            # Check blacklist
            jti = payload.get('jti')
            if jti and cache.get(f"blacklist_{jti}"):
                raise TokenException("Token has been blacklisted")
                
            # Check session active status
            sid = payload.get('sid')
            if sid:
                from apps.accounts.models import UserSession
                session = UserSession.objects.filter(id=sid).first()
                if not session or not session.is_active:
                    raise TokenException("Session has been revoked")
                
            return payload
            
        except jwt.ExpiredSignatureError:
            raise TokenException("Token has expired")
        except jwt.InvalidTokenError as e:
            raise TokenException(f"Invalid token: {str(e)}")

    @classmethod
    def rotate_refresh_token(cls, raw_refresh_token: str, ip_address: Optional[str] = None) -> Tuple[str, str, datetime, User]:
        """
        Validates the given refresh token and issues a new token pair (rotation).
        If the token was already revoked, this indicates a potential replay attack
        and we will revoke ALL tokens for this user.
        """
        token_hash = cls._hash_token(raw_refresh_token)
        
        try:
            rt_record = RefreshToken.objects.get(token_hash=token_hash)
        except RefreshToken.DoesNotExist:
            raise TokenException("Invalid refresh token")
            
        # Check if already revoked
        if rt_record.is_revoked:
            # Token reuse detected! Revoke all tokens for this user for safety
            RefreshToken.objects.filter(user=rt_record.user, is_revoked=False).update(
                is_revoked=True,
                revoked_at=datetime.now(timezone.utc)
            )
            raise TokenException("Token reuse detected. All sessions revoked for security.")
            
        # Check expiration
        if rt_record.expires_at < datetime.now(timezone.utc):
            raise TokenException("Refresh token expired")
            
        # Revoke the current token
        rt_record.is_revoked = True
        rt_record.revoked_at = datetime.now(timezone.utc)
        rt_record.save(update_fields=['is_revoked', 'revoked_at'])
        
        # Issue new tokens
        access, refresh, exp = cls.generate_tokens(
            user=rt_record.user, 
            device_id=rt_record.device_id,
            ip_address=ip_address
        )
        
        return access, refresh, exp, rt_record.user

    @classmethod
    def blacklist_access_token(cls, token: str) -> None:
        """
        Adds an access token to the Redis blacklist until its natural expiration.
        """
        try:
            # Decode without signature verification to extract JTI and EXP.
            # algorithms must be specified for PyJWT >= 2.x.
            payload = jwt.decode(
                token,
                options={"verify_signature": False},
                algorithms=[cls.ALGORITHM],
            )
            jti = payload.get('jti')
            exp = payload.get('exp')

            if not jti or not exp:
                return

            now = int(time.time())
            ttl = exp - now

            if ttl > 0:
                cache.set(f"blacklist_{jti}", "1", timeout=ttl)

        except jwt.InvalidTokenError:
            pass

    @classmethod
    def _hash_token(cls, token: str) -> str:
        """Returns SHA-256 hash of a string token."""
        return hashlib.sha256(token.encode('utf-8')).hexdigest()
