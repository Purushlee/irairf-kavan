from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from apps.authentication.serializers.auth import (
    LoginSerializer, RegisterSerializer, RefreshTokenSerializer,
    ForgotPasswordSerializer, ResetPasswordSerializer, VerifyEmailSerializer,
    OAuthLoginSerializer,
)
from apps.authentication.services.auth_service import AuthService, AuthenticationException
from config.exceptions.auth import InvalidCredentialsException
from apps.authentication.services.token_service import TokenService, TokenException
from common.responses.standard_response import StandardResponse
from rest_framework import serializers

class EmptySerializer(serializers.Serializer):
    pass

class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="User Login",
        description="Authenticates a user and returns JWT access and refresh tokens.",
        request=LoginSerializer,
        responses={
            200: OpenApiResponse(description="Successful login"),
            400: OpenApiResponse(description="Validation error"),
            401: OpenApiResponse(description="Invalid credentials")
        }
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            data = AuthService.login(
                email=serializer.validated_data['email'],
                password=serializer.validated_data['password'],
                request_meta=request.META
            )
            return StandardResponse.success(data=data, message="Login successful")
        except AuthenticationException as e:
            return StandardResponse.error(str(e), status=status.HTTP_401_UNAUTHORIZED)


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="User Registration",
        description="Registers a new user and sends an email verification link.",
        request=RegisterSerializer,
        responses={
            201: OpenApiResponse(description="Registration successful"),
            400: OpenApiResponse(description="Validation error or user exists")
        }
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user, token = AuthService.register(
                email=serializer.validated_data['email'],
                password=serializer.validated_data['password'],
                first_name=serializer.validated_data.get('first_name', ''),
                last_name=serializer.validated_data.get('last_name', ''),
                request_meta=request.META
            )
            return StandardResponse.success(
                message="Registration successful. Please verify your email.",
                data={"verification_token": token},
                status=status.HTTP_201_CREATED
            )
        except AuthenticationException as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RefreshTokenSerializer

    @extend_schema(
        summary="User Logout",
        description="Logs out a user and blacklists their current refresh token.",
        responses={
            200: OpenApiResponse(description="Logout successful"),
            401: OpenApiResponse(description="Authentication credentials were not provided or are invalid")
        }
    )
    def post(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        access_token = auth_header.split(' ')[1] if ' ' in auth_header else ''
        refresh_token = request.data.get('refresh_token', '')

        AuthService.logout(
            user=request.user,
            access_token=access_token,
            refresh_token_raw=refresh_token,
            request_meta=request.META
        )
        return StandardResponse.success(message="Logout successful")


class RefreshAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Refresh JWT Token",
        description="Provides a new access token and refresh token based on a valid refresh token.",
        request=RefreshTokenSerializer,
        responses={
            200: OpenApiResponse(description="Tokens refreshed"),
            400: OpenApiResponse(description="Validation error"),
            401: OpenApiResponse(description="Invalid or expired refresh token")
        }
    )
    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            access, refresh, expires_at, user = TokenService.rotate_refresh_token(
                raw_refresh_token=serializer.validated_data['refresh_token'],
                ip_address=request.META.get("REMOTE_ADDR")
            )
            return StandardResponse.success(message="Token refreshed successfully", data={
                "access_token": access,
                "refresh_token": refresh,
                "expires_at": expires_at.isoformat()
            })
        except TokenException as e:
            return StandardResponse.error(str(e), status=status.HTTP_401_UNAUTHORIZED)


class ForgotPasswordAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Forgot Password",
        description="Sends a password reset link to the user's email if it exists.",
        request=ForgotPasswordSerializer,
        responses={
            200: OpenApiResponse(description="Reset link sent successfully (or silently ignored if not found)"),
            400: OpenApiResponse(description="Validation error")
        }
    )
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        AuthService.forgot_password(
            email=serializer.validated_data['email'],
            request_meta=request.META
        )
        return StandardResponse.success(message="If the email exists, a reset link has been sent.")


class ResetPasswordAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Reset Password",
        description="Resets the password using the token sent to the user's email.",
        request=ResetPasswordSerializer,
        responses={
            200: OpenApiResponse(description="Password reset successfully"),
            400: OpenApiResponse(description="Validation error or invalid/expired token")
        }
    )
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            AuthService.reset_password(
                token=serializer.validated_data['token'],
                new_password=serializer.validated_data['password'],
                request_meta=request.META
            )
            return StandardResponse.success(message="Password reset successfully.")
        except AuthenticationException as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)


class VerifyEmailAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Verify Email",
        description="Verifies the user's email using a single-use token.",
        request=VerifyEmailSerializer,
        responses={
            200: OpenApiResponse(description="Email verified successfully"),
            400: OpenApiResponse(description="Validation error or invalid token"),
        }
    )
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = AuthService.verify_email(
                token=serializer.validated_data['token'],
                request_meta=request.META
            )
            return StandardResponse.success(message="Email verified successfully. You may now log in.")
        except AuthenticationException as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)

class OAuthLoginAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="OAuth OIDC Login",
        description="Authenticates a user via OpenID Connect provider (Google, Microsoft Entra ID) using their ID token.",
        request=OAuthLoginSerializer,
        responses={
            200: OpenApiResponse(description="OAuth login successful, returns access & refresh tokens"),
            400: OpenApiResponse(description="Validation failure or invalid OAuth token"),
        }
    )
    def post(self, request):
        serializer = OAuthLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        provider = serializer.validated_data["provider"]
        provider_token = serializer.validated_data["token"]

        try:
            if provider == "google":
                from apps.authentication.services.oauth_service import GoogleOAuthService
                service = GoogleOAuthService()
            elif provider == "microsoft":
                from apps.authentication.services.oauth_service import MicrosoftIdentityService
                service = MicrosoftIdentityService()
            else:
                return StandardResponse.error(f"Unsupported provider: {provider}", status=status.HTTP_400_BAD_REQUEST)

            token_data = service.authenticate(provider_token, request_meta=request.META)
            return StandardResponse.success(message="OAuth login successful", data=token_data)
        except AuthenticationException as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)


import base64
import pyotp
import qrcode
import secrets
from io import BytesIO
from django.core.cache import cache
from django.contrib.auth.hashers import make_password, check_password
from config.auth_config import AuthConfig
from common.utils.crypto import encrypt_mfa_secret, decrypt_mfa_secret
from apps.authentication.permissions import IsMFAAuthenticated, IsMFAChallenge, IsMFASetupRequired
from apps.authentication.serializers.auth import (
    MFAVerifySerializer, MFADisableSerializer, MFABackupCodesSerializer
)

class MFASetupAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="MFA Setup",
        description="Initiates MFA setup by generating a secret and returning a QR code URI.",
        request=EmptySerializer,
        responses={200: OpenApiResponse(description="Returns OTP URI and base64 QR code")}
    )
    def post(self, request):
        if request.auth and isinstance(request.auth, dict) and request.auth.get('purpose') == 'mfa_challenge':
            return StandardResponse.error("MFA challenge token cannot setup MFA.", status=status.HTTP_403_FORBIDDEN)
            
        profile = getattr(request.user, 'profile', None)
        if not profile:
            return StandardResponse.error("User profile not found.", status=status.HTTP_404_NOT_FOUND)
            
        # Generate base32 secret
        secret = pyotp.random_base32()
        
        # Save encrypted secret and reset mfa_enabled to False
        profile.totp_secret = encrypt_mfa_secret(secret)
        profile.mfa_enabled = False
        profile.save(update_fields=['totp_secret', 'mfa_enabled'])
        
        # Generate URI
        otpauth_url = pyotp.totp.TOTP(secret).provisioning_uri(
            name=request.user.email,
            issuer_name="KAVAN"
        )
        
        # Generate QR code base64
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(otpauth_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        qr_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        qr_image_data = f"data:image/png;base64,{qr_base64}"
        
        return StandardResponse.success(
            data={
                "secret": secret,
                "qr_code": qr_image_data,
                "otpauth_url": otpauth_url
            },
            message="MFA setup generated successfully."
        )


class MFAVerifyAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="MFA Verify Setup / Login",
        description="Verifies the OTP during MFA setup or login and activates MFA or issues full tokens.",
        request=MFAVerifySerializer,
        responses={
            200: OpenApiResponse(description="MFA verified successfully"),
            400: OpenApiResponse(description="Invalid OTP"),
            429: OpenApiResponse(description="Locked out due to rate limit")
        }
    )
    def post(self, request):
        serializer = MFAVerifySerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        code = serializer.validated_data['code']
        user = request.user
        profile = getattr(user, 'profile', None)
        if not profile or not profile.totp_secret:
            return StandardResponse.error("MFA has not been initiated for this user.", status=status.HTTP_400_BAD_REQUEST)
            
        user_id = str(user.id)
        
        # 1. Brute-Force Rate Limiting Lockout Check
        lockout_key = f"kavan:auth:mfa_lockout:{user_id}"
        if cache.get(lockout_key):
            return StandardResponse.error(
                "MFA verification locked due to too many failed attempts. Try again in 15 minutes.",
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
            
        # 2. Decrypt Secret
        try:
            totp_secret = decrypt_mfa_secret(profile.totp_secret)
        except Exception:
            return StandardResponse.error("Failed to retrieve authentication secret.", status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
        totp = pyotp.TOTP(totp_secret)
        
        # 3. Handle Setup Verification (mfa_enabled = False)
        if not profile.mfa_enabled:
            is_valid = totp.verify(code, valid_window=AuthConfig.MFA_TOTP_VALID_WINDOW)
            if not is_valid:
                # Track failed attempt
                attempt_key = f"kavan:auth:mfa_attempts:{user_id}"
                attempts = cache.get(attempt_key, 0) + 1
                cache.set(attempt_key, attempts, timeout=60 * 15)
                if attempts >= 5:
                    cache.set(lockout_key, True, timeout=60 * 15)
                    cache.delete(attempt_key)
                return StandardResponse.error("Invalid verification code.", status=status.HTTP_400_BAD_REQUEST)
                
            # Verification success: activate MFA, clear rate limits
            cache.delete(f"kavan:auth:mfa_attempts:{user_id}")
            profile.mfa_enabled = True
            
            # Generate backup codes
            raw_codes = []
            hashed_codes = []
            for _ in range(AuthConfig.MFA_BACKUP_CODES_COUNT):
                c1 = ''.join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))
                c2 = ''.join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))
                raw = f"{c1}-{c2}"
                raw_codes.append(raw)
                hashed_codes.append(make_password(raw))
                
            profile.mfa_backup_codes = hashed_codes
            profile.save(update_fields=['mfa_enabled', 'mfa_backup_codes'])
            
            AuthService._log_audit(user, "MFA_ENABLED", request.META)
            return StandardResponse.success(
                data={"backup_codes": raw_codes},
                message="MFA successfully activated."
            )
            
        # 4. Handle Login Verification / Challenge (mfa_enabled = True)
        else:
            # Prevent replay attack in the same TOTP window
            import time
            current_time_step = int(time.time() / totp.interval)
            replay_key = f"kavan:auth:mfa_verified_step:{user_id}:{current_time_step}"
            if cache.get(replay_key):
                return StandardResponse.error("This code has already been verified.", status=status.HTTP_400_BAD_REQUEST)
                
            # Verify OTP code or backup code
            is_valid_otp = totp.verify(code, valid_window=AuthConfig.MFA_TOTP_VALID_WINDOW)
            is_valid_backup = False
            matched_backup_idx = -1
            
            if not is_valid_otp:
                # Check backup codes
                for idx, hashed in enumerate(profile.mfa_backup_codes):
                    if check_password(code, hashed):
                        is_valid_backup = True
                        matched_backup_idx = idx
                        break
                        
            if not (is_valid_otp or is_valid_backup):
                # Track failed attempt
                attempt_key = f"kavan:auth:mfa_attempts:{user_id}"
                attempts = cache.get(attempt_key, 0) + 1
                cache.set(attempt_key, attempts, timeout=60 * 15)
                if attempts >= 5:
                    cache.set(lockout_key, True, timeout=60 * 15)
                    cache.delete(attempt_key)
                return StandardResponse.error("Invalid verification code.", status=status.HTTP_400_BAD_REQUEST)
                
            # Success!
            cache.delete(f"kavan:auth:mfa_attempts:{user_id}")
            if is_valid_otp:
                cache.set(replay_key, True, timeout=60)
            elif is_valid_backup:
                profile.mfa_backup_codes.pop(matched_backup_idx)
                profile.save(update_fields=['mfa_backup_codes'])
                AuthService._log_audit(user, "BACKUP_CODE_USED", request.META)
                
            # Generate official session & full access/refresh tokens
            ip_address = request.META.get("REMOTE_ADDR")
            user_agent = request.META.get("HTTP_USER_AGENT", "")
            access_token, refresh_token, expires_at = TokenService.generate_tokens(
                user=user,
                ip_address=ip_address,
                user_agent=user_agent,
                mfa_verified=True
            )
            
            AuthService._log_audit(user, "MFA_VERIFIED", request.META)
            return StandardResponse.success(
                data={
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "expires_at": expires_at.isoformat()
                },
                message="MFA verification successful."
            )


class MFADisableAPIView(APIView):
    permission_classes = [IsMFAAuthenticated]

    @extend_schema(
        summary="Disable MFA",
        description="Disables MFA for the current user. Requires password re-authentication.",
        request=MFADisableSerializer,
        responses={
            200: OpenApiResponse(description="MFA disabled successfully"),
            400: OpenApiResponse(description="Invalid password")
        }
    )
    def post(self, request):
        serializer = MFADisableSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        password = serializer.validated_data['password']
        if not request.user.check_password(password):
            return StandardResponse.error("Invalid password.", status=status.HTTP_400_BAD_REQUEST)
            
        profile = getattr(request.user, 'profile', None)
        if profile:
            profile.mfa_enabled = False
            profile.totp_secret = None
            profile.mfa_backup_codes = []
            profile.save(update_fields=['mfa_enabled', 'totp_secret', 'mfa_backup_codes'])
            
        AuthService._log_audit(request.user, "MFA_DISABLED", request.META)
        return StandardResponse.success(message="MFA has been disabled successfully.")


class MFABackupCodesAPIView(APIView):
    permission_classes = [IsMFAAuthenticated]

    @extend_schema(
        summary="Regenerate Backup Codes",
        description="Invalidates old backup codes and generates new ones. Requires password re-authentication.",
        request=MFABackupCodesSerializer,
        responses={
            200: OpenApiResponse(description="Backup codes regenerated"),
            400: OpenApiResponse(description="Invalid password")
        }
    )
    def post(self, request):
        serializer = MFABackupCodesSerializer(data=request.data)
        if not serializer.is_valid():
            return StandardResponse.error("Validation Failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        password = serializer.validated_data['password']
        if not request.user.check_password(password):
            return StandardResponse.error("Invalid password.", status=status.HTTP_400_BAD_REQUEST)
            
        profile = getattr(request.user, 'profile', None)
        if not profile or not profile.mfa_enabled:
            return StandardResponse.error("MFA is not active.", status=status.HTTP_400_BAD_REQUEST)
            
        # Generate backup codes
        raw_codes = []
        hashed_codes = []
        for _ in range(AuthConfig.MFA_BACKUP_CODES_COUNT):
            c1 = ''.join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))
            c2 = ''.join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))
            raw = f"{c1}-{c2}"
            raw_codes.append(raw)
            hashed_codes.append(make_password(raw))
            
        profile.mfa_backup_codes = hashed_codes
        profile.save(update_fields=['mfa_backup_codes'])
        
        AuthService._log_audit(request.user, "BACKUP_CODES_REGENERATED", request.META)
        return StandardResponse.success(
            data={"backup_codes": raw_codes},
            message="Backup codes successfully regenerated."
        )


class SelfSessionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="List Active User Sessions",
        description="Lists all active devices and sessions belonging to the current user.",
        responses={200: OpenApiResponse(description="Active session list")}
    )
    def get(self, request):
        from apps.accounts.models import UserSession
        from apps.accounts.serializers import UserSessionSerializer
        sessions = UserSession.objects.filter(user=request.user, is_active=True).order_by('-last_active')
        return StandardResponse.success(data=UserSessionSerializer(sessions, many=True).data)


class RevokeOtherSessionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Revoke All Other Sessions",
        description="Revokes all active sessions for the current user except the current active session.",
        responses={200: OpenApiResponse(description="All other sessions revoked successfully")}
    )
    def post(self, request):
        from apps.accounts.models import UserSession
        from apps.authentication.models import RefreshToken
        from django.utils import timezone

        current_token = request.META.get('HTTP_AUTHORIZATION', '').replace('Bearer ', '')
        current_sid = None
        if current_token:
            try:
                import jwt
                payload = jwt.decode(current_token, options={"verify_signature": False})
                current_sid = payload.get("sid")
            except Exception:
                pass

        qs_sessions = UserSession.objects.filter(user=request.user, is_active=True)
        qs_refresh = RefreshToken.objects.filter(user=request.user, is_revoked=False)

        if current_sid:
            qs_sessions = qs_sessions.exclude(id=current_sid)
            qs_refresh = qs_refresh.exclude(session_id=current_sid)

        revoked_count = qs_sessions.update(is_active=False)
        qs_refresh.update(is_revoked=True, revoked_at=timezone.now())

        AuthService._log_audit(request.user, "LOGOUT_ALL", request.META)
        return StandardResponse.success(message=f"Successfully revoked {revoked_count} other active session(s).")
