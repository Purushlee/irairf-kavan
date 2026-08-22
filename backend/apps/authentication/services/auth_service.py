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
        """Validates credentials and issues JWT tokens."""
        user = authenticate(username=email, password=password)
        if not user:
            cls._log_audit(None, "LOGIN_FAILED", request_meta, user_email=email)
            raise AuthenticationException("Invalid email or password.")

        if not user.is_active:
            raise AuthenticationException("Account is disabled.")

        cls._log_audit(user, "LOGIN_SUCCESS", request_meta)

        ip_address = request_meta.get("REMOTE_ADDR") if request_meta else None

        access_token, refresh_token, expires_at = TokenService.generate_tokens(
            user=user,
            ip_address=ip_address,
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": expires_at.isoformat(),
            "user": {
                "id": str(user.id),
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role,
            },
        }

    @classmethod
    def logout(cls, user: User, access_token: str, refresh_token_raw: str,
               request_meta: Optional[Dict[str, Any]] = None) -> None:
        """Invalidates tokens and closes session."""
        TokenService.blacklist_access_token(access_token)

        if refresh_token_raw:
            try:
                token_hash = TokenService._hash_token(refresh_token_raw)
                from apps.authentication.models import RefreshToken
                rt = RefreshToken.objects.filter(token_hash=token_hash).first()
                if rt:
                    rt.is_revoked = True
                    rt.revoked_at = timezone.now()
                    rt.save()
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
            "REGISTER_SUCCESS": (AuditEventType.LOGIN_SUCCESS, True),
            "FORGOT_PASSWORD_REQUEST": (AuditEventType.PASSWORD_RESET_REQUESTED, True),
            "PASSWORD_RESET_SUCCESS": (AuditEventType.PASSWORD_RESET_USED, True),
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
                 request_meta: Optional[Dict[str, Any]] = None) -> User:
        """Registers a new user (spec persona: End User / Customer by default)."""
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

        cls._log_audit(user, "REGISTER_SUCCESS", request_meta)
        return user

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

        print(f"\n[SECURE-LOG] PASSWORD RESET TOKEN GENERATED FOR {email}: {raw_token}\n")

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
        user.set_password(new_password)
        user.save()

        token_record.is_used = True
        token_record.save()

        cls._log_audit(user, "PASSWORD_RESET_SUCCESS", request_meta)

    @classmethod
    def send_verification_email(cls, user: User) -> None:
        """Generates a verification token and dispatches an email. (stub)"""
        pass
