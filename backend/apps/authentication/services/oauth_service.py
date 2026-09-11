from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

from apps.authentication.models import User
from apps.authentication.services.auth_service import AuthenticationException

class BaseOAuthService(ABC):
    """
    Abstract base class for all Identity Providers (IdPs) in the OAuth Framework.
    """
    
    @abstractmethod
    def validate_token(self, provider_token: str) -> Dict[str, Any]:
        """
        Validates the provider-issued token and returns the normalized user profile.
        """
        pass
        
    @abstractmethod
    def authenticate(self, provider_token: str, request_meta: Optional[Dict[str, Any]] = None) -> User:
        """
        Validates the token, retrieves the profile, and returns the local KAVAN User record.
        Must handle creating or linking the user if they do not exist locally.
        """
        pass


class GoogleOAuthService(BaseOAuthService):
    """
    Google Workspace / Gmail OAuth integration.

    STATUS: NOT YET IMPLEMENTED — Phase 2 deliverable.

    The previous implementation returned a hardcoded user profile
    (user@google.com) which allowed unauthenticated callers to obtain
    real KAVAN user accounts. This has been replaced with a clear
    NotImplementedError until the real google-auth integration is built.

    Phase 2 will implement:
      - google-auth library token verification against Google's public certs
      - User create-or-link logic with proper email matching
      - Audit logging of OAuth login events
    """

    def validate_token(self, provider_token: str) -> Dict[str, Any]:
        raise NotImplementedError(
            "Google OAuth token validation is not yet implemented. "
            "This is a Phase 2 deliverable. "
            "Do not call this method until real google-auth integration is complete."
        )

    def authenticate(self, provider_token: str, request_meta: Optional[Dict[str, Any]] = None) -> "User":
        raise NotImplementedError(
            "Google OAuth authentication is not yet implemented. "
            "This is a Phase 2 deliverable."
        )


class MicrosoftIdentityService(BaseOAuthService):
    """
    Future stub for Microsoft Entra ID integration.
    """
    def validate_token(self, provider_token: str) -> Dict[str, Any]:
        raise NotImplementedError("Microsoft Identity not yet active.")
        
    def authenticate(self, provider_token: str, request_meta: Optional[Dict[str, Any]] = None) -> User:
        raise NotImplementedError()


class LDAPService:
    """
    Future stub for legacy on-premise LDAP / Active Directory.
    Does not strictly follow OAuth flow, but acts as a provider.
    """
    pass
