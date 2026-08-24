from rest_framework.permissions import BasePermission

class IsAuthenticatedUser(BasePermission):
    """
    Allows access only to authenticated users (bypasses Django's default session check in favor of our JWT middleware).
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

class IsVerifiedUser(BasePermission):
    """
    Allows access only if the user's email has been verified.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and getattr(request.user, 'is_verified', False))

class IsMFAAuthenticated(BasePermission):
    """
    Allows access only if the user has completed MFA (mfa_verified is True),
    or if the user does not have MFA enabled at all.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        
        # Challenge tokens and Setup-Required tokens are strictly forbidden
        if request.auth and isinstance(request.auth, dict):
            purpose = request.auth.get('purpose')
            if purpose in ('mfa_challenge', 'mfa_setup_required'):
                return False
            if request.auth.get('mfa_verified', False):
                return True
        
        # If user does not have MFA active, allow access
        profile = getattr(request.user, 'profile', None)
        if profile and not profile.mfa_enabled:
            return True
            
        return False

class IsMFAChallenge(BasePermission):
    """
    Allows access only to requests presenting an MFA challenge token.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.auth and
            isinstance(request.auth, dict) and
            request.auth.get('purpose') == 'mfa_challenge'
        )

class IsMFASetupRequired(BasePermission):
    """
    Allows access only to requests presenting an MFA setup-required token.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.auth and
            isinstance(request.auth, dict) and
            request.auth.get('purpose') == 'mfa_setup_required'
        )
