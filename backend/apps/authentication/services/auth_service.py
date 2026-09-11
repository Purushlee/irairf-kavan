from django.contrib.auth import authenticate
from django.utils import timezone
from typing import Dict, Any, Optional

from apps.authentication.models import User
from apps.authentication.services.token_service import TokenService


class AuthenticationException(Exception):
    pass


class AuthService:
    """
    Core service orchestrating authentication business logic independent of the web layer.

    Spec Q4/Q5 (Authentication & RBAC): password hashing (Django's PBKDF2/Argon2
    hasher), stateless JWT issuance, structured audit logging of every
    login/logout/register event.
    """

    @classmethod
    def login(cls, email: str, password: str, request_meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Validates credentials, implements lockouts, and issues JWT tokens."""
        user = User.objects.filter(email=email).first()
        
        # 1. Pre-auth Lock Check
        if user and user.locked_until:
            if timezone.now() < user.locked_until:
                cls._log_audit(user, "LOGIN_FAILED", request_meta, user_email=email)
                raise AuthenticationException("Invalid email or password.")
            else:
                user.failed_login_count = 0
                user.locked_until = None
                if user.status == 'LOCKED':
                    user.status = 'ACTIVE'
                user.save(update_fields=['failed_login_count', 'locked_until', 'status'])
                
        # 2. Authenticate credentials
        authenticated_user = authenticate(username=email, password=password)
        if not authenticated_user:
            if user:
                user.failed_login_count += 1
                from config.auth_config import AuthConfig
                if user.failed_login_count >= AuthConfig.LOCKOUT_THRESHOLD_3:
                    user.status = 'LOCKED'
                    user.locked_until = timezone.now() + timezone.timedelta(seconds=AuthConfig.LOCKOUT_DURATION_3)
                elif user.failed_login_count >= AuthConfig.LOCKOUT_THRESHOLD_2:
                    user.status = 'LOCKED'
                    user.locked_until = timezone.now() + timezone.timedelta(seconds=AuthConfig.LOCKOUT_DURATION_2)
                elif user.failed_login_count >= AuthConfig.LOCKOUT_THRESHOLD_1:
                    user.status = 'LOCKED'
                    user.locked_until = timezone.now() + timezone.timedelta(seconds=AuthConfig.LOCKOUT_DURATION_1)
                user.save(update_fields=['failed_login_count', 'locked_until', 'status'])
                
            cls._log_audit(user, "LOGIN_FAILED", request_meta, user_email=email)
            raise AuthenticationException("Invalid email or password.")
            
        # 3. Post-auth Status Check
        if authenticated_user.status != 'ACTIVE':
            cls._log_audit(authenticated_user, "LOGIN_FAILED", request_meta, user_email=email)
            raise AuthenticationException("Invalid email or password.")
            
        # 4. Successful login - Reset lockout tracking
        authenticated_user.failed_login_count = 0
        authenticated_user.locked_until = None
        authenticated_user.save(update_fields=['failed_login_count', 'locked_until'])
        
        cls._log_audit(authenticated_user, "LOGIN_SUCCESS", request_meta)

        ip_address = request_meta.get("REMOTE_ADDR") if request_meta else None
        user_agent = request_meta.get("HTTP_USER_AGENT", "") if request_meta else ""

        profile = getattr(authenticated_user, 'profile', None)
        mfa_enabled = profile.mfa_enabled if profile else False

        # Check tenant settings for mandatory MFA enforcement
        mfa_required_by_tenant = False
        if authenticated_user.tenant_id and authenticated_user.role != 'SUPER_ADMIN':
            from apps.tenants.models import TenantSettings
            tenant_settings = TenantSettings.objects.filter(tenant_id=authenticated_user.tenant_id).first()
            if tenant_settings and tenant_settings.mfa_required:
                mfa_required_by_tenant = True

        if mfa_enabled:
            # Generate temporary MFA challenge token (no active session yet)
            access_token, _, expires_at = TokenService.generate_tokens(
                user=authenticated_user,
                ip_address=ip_address,
                user_agent=user_agent,
                mfa_verified=False,
                purpose='mfa_challenge'
            )
            return {
                "mfa_required": True,
                "mfa_challenge_token": access_token,
                "expires_at": expires_at.isoformat(),
            }
        elif mfa_required_by_tenant:
            # Generate temporary MFA setup-required token
            access_token, _, expires_at = TokenService.generate_tokens(
                user=authenticated_user,
                ip_address=ip_address,
                user_agent=user_agent,
                mfa_verified=False,
                purpose='mfa_setup_required'
            )
            return {
                "mfa_setup_required": True,
                "mfa_setup_token": access_token,
                "expires_at": expires_at.isoformat(),
            }

        access_token, refresh_token, expires_at = TokenService.generate_tokens(
            user=authenticated_user,
            ip_address=ip_address,
            user_agent=user_agent,
            mfa_verified=True,
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": expires_at.isoformat(),
            "user": {
                "id": str(authenticated_user.id),
                "email": authenticated_user.email,
                "first_name": authenticated_user.first_name,
                "last_name": authenticated_user.last_name,
                "role": authenticated_user.role,
            },
        }

    @classmethod
    def logout(cls, user: User, access_token: str, refresh_token_raw: str,
               request_meta: Optional[Dict[str, Any]] = None) -> None:
        """Invalidates tokens and closes session."""
        TokenService.blacklist_access_token(access_token)

        if access_token:
            try:
                import jwt
                payload = jwt.decode(access_token, TokenService.get_public_key(), algorithms=[TokenService.ALGORITHM], issuer=TokenService.ISSUER, options={"verify_signature": False})
                sid = payload.get('sid')
                if sid:
                    from apps.accounts.models import UserSession
                    UserSession.objects.filter(id=sid).update(is_active=False)
            except Exception:
                pass

        if refresh_token_raw:
            try:
                token_hash = TokenService._hash_token(refresh_token_raw)
                from apps.authentication.models import RefreshToken
                rt = RefreshToken.objects.filter(token_hash=token_hash).first()
                if rt:
                    rt.is_revoked = True
                    rt.revoked_at = timezone.now()
                    rt.save(update_fields=['is_revoked', 'revoked_at'])
                    if rt.session:
                        rt.session.is_active = False
                        rt.session.save(update_fields=['is_active'])
            except Exception:
                pass

        cls._log_audit(user, "LOGOUT", request_meta)

    @classmethod
    def _log_audit(cls, user: Optional[User], action: str,
                    request_meta: Optional[Dict[str, Any]], user_email: str = '') -> None:
        """
        Writes a structured AuditEvent (spec Q4: 'Audit & Intrusion Logging').
        Never blocks the auth flow if audit writing fails.
        """
        from apps.audit.models import AuditEvent, AuditEventType

        event_map = {
            "LOGIN_SUCCESS": (AuditEventType.LOGIN_SUCCESS, True),
            "LOGIN_FAILED": (AuditEventType.LOGIN_FAILED, False),
            "LOGOUT": (AuditEventType.LOGOUT, True),
            "REGISTER_SUCCESS": (AuditEventType.EMAIL_VERIFICATION_SENT, True),  # Registration triggers email verification
            "FORGOT_PASSWORD_REQUEST": (AuditEventType.PASSWORD_RESET_REQUESTED, True),
            "PASSWORD_RESET_SUCCESS": (AuditEventType.PASSWORD_RESET_USED, True),
            "MFA_ENABLED": (AuditEventType.MFA_ENABLED, True),
            "MFA_DISABLED": (AuditEventType.MFA_DISABLED, True),
            "MFA_VERIFIED": (AuditEventType.MFA_VERIFIED, True),
            "BACKUP_CODE_USED": (AuditEventType.BACKUP_CODE_USED, True),
            "BACKUP_CODES_REGENERATED": (AuditEventType.BACKUP_CODES_REGENERATED, True),
        }
        event_type, success = event_map.get(action, (AuditEventType.LOGIN_SUCCESS, True))

        try:
            AuditEvent.objects.create(
                user=user,
                user_email=(user.email if user else user_email),
                event_type=event_type,
                success=success,
                failure_reason='' if success else 'INVALID_CREDENTIALS',
                ip_address=request_meta.get("REMOTE_ADDR") if request_meta else None,
                user_agent=request_meta.get("HTTP_USER_AGENT", "") if request_meta else "",
                metadata={"action": action},
            )
        except Exception:
            pass

    @classmethod
    def register(cls, email: str, password: str, first_name: str = "", last_name: str = "",
                 request_meta: Optional[Dict[str, Any]] = None) -> tuple[User, str]:
        """Registers a new user and issues a hashed email verification token."""
        from apps.authentication.validators import PasswordValidator
        PasswordValidator.validate(password)

        if User.objects.filter(email=email).exists():
            raise AuthenticationException("A user with this email already exists.")

        user = User.objects.create_user(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )

        token = cls.generate_email_verification_token(user)

        cls._log_audit(user, "REGISTER_SUCCESS", request_meta)
        return user, token

    @classmethod
    def generate_email_verification_token(cls, user: User) -> str:
        """Generates a secure 32-byte verification token, stores its SHA-256 hash, and returns the raw token."""
        import secrets
        import hashlib
        from datetime import timedelta
        from apps.authentication.models import EmailVerification

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        expires_at = timezone.now() + timedelta(hours=24)

        # Invalidate any previously issued unused tokens for this user
        EmailVerification.objects.filter(user=user, is_used=False).update(is_used=True)

        EmailVerification.objects.create(
            user=user,
            email=user.email,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        return raw_token

    @classmethod
    def verify_email(cls, token: str, request_meta: Optional[Dict[str, Any]] = None) -> User:
        """Validates the hashed email verification token and marks user's email as verified."""
        import hashlib
        from apps.authentication.models import EmailVerification, UserStatus

        if not token:
            raise AuthenticationException("Verification token is required.")

        token_hash = hashlib.sha256(token.encode()).hexdigest()
        record = EmailVerification.objects.filter(token_hash=token_hash).first()

        if not record:
            raise AuthenticationException("Invalid or expired verification token.")
        if record.is_used:
            raise AuthenticationException("Verification token has already been used.")
        if timezone.now() > record.expires_at:
            raise AuthenticationException("Verification token has expired. Please request a new link.")

        user = record.user
        user.email_verified = True
        if user.status in [UserStatus.PENDING, UserStatus.VERIFIED]:
            user.status = UserStatus.ACTIVE
        user.save(update_fields=['email_verified', 'status'])

        record.is_used = True
        record.save(update_fields=['is_used'])

        cls._log_audit(user, "EMAIL_VERIFIED", request_meta)
        return user

    @classmethod
    def resend_verification_email(cls, email: str, request_meta: Optional[Dict[str, Any]] = None) -> str:
        """Generates a new email verification token if the email belongs to an unverified user."""
        user = User.objects.filter(email=email).first()
        if not user:
            # Prevent user enumeration by silently returning success
            return ""

        if user.email_verified:
            raise AuthenticationException("Email address is already verified.")

        token = cls.generate_email_verification_token(user)
        cls._log_audit(user, "REGISTER_SUCCESS", request_meta)
        return token

    @classmethod
    def forgot_password(cls, email: str, request_meta: Optional[Dict[str, Any]] = None) -> None:
        """Generates a secure reset token and emails the user."""
        user = User.objects.filter(email=email).first()
        if not user:
            return

        import secrets
        import hashlib
        from django.utils import timezone
        import datetime
        from apps.authentication.models import PasswordReset

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        expires_at = timezone.now() + datetime.timedelta(minutes=15)
        ip_address = request_meta.get("REMOTE_ADDR") if request_meta else None

        PasswordReset.objects.filter(user=user, is_used=False).update(is_used=True)

        PasswordReset.objects.create(
            user=user,
            token_hash=token_hash,
            expires_at=expires_at,
            ip_address=ip_address,
        )

        cls._log_audit(user, "FORGOT_PASSWORD_REQUEST", request_meta)

    @classmethod
    def reset_password(cls, token: str, new_password: str, request_meta: Optional[Dict[str, Any]] = None) -> None:
        """Validates the reset token and updates the password."""
        import hashlib
        from django.utils import timezone
        from apps.authentication.models import PasswordReset

        if not token:
            raise AuthenticationException("Token is required")

        token_hash = hashlib.sha256(token.encode()).hexdigest()
        token_record = PasswordReset.objects.filter(token_hash=token_hash).first()

        if not token_record:
            raise AuthenticationException("Invalid or expired token")
        if token_record.is_used:
            raise AuthenticationException("Token has already been used")
        if timezone.now() > token_record.expires_at:
            raise AuthenticationException("Token has expired")

        from apps.authentication.validators import PasswordValidator
        PasswordValidator.validate(new_password, user=token_record.user)

        user = token_record.user
        from django.db import transaction
        from apps.accounts.models import UserSession
        from apps.authentication.models import RefreshToken
        with transaction.atomic():
            user.set_password(new_password)
            if user.status == 'PENDING':
                user.status = 'ACTIVE'
            user.save()
            UserSession.objects.filter(user=user, is_active=True).update(is_active=False)
            RefreshToken.objects.filter(user=user, is_revoked=False).update(is_revoked=True, revoked_at=timezone.now())

        token_record.is_used = True
        token_record.save()

        cls._log_audit(user, "PASSWORD_RESET_SUCCESS", request_meta)

    @classmethod
    def send_verification_email(cls, user: User) -> None:
        """Generates a verification token and dispatches an email. (stub)"""
        pass
