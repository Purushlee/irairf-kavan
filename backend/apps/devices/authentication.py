import hashlib
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission
from django.utils import timezone
from .models import AgentIdentity, EnrollmentStatus, OperationalStatus

class AgentPrincipal:
    """
    Separate principal representing an authenticated KAVAN Edge Agent session.
    Kept separate from normal IAM User models to prevent accidental RBAC escalation.
    """
    def __init__(self, device, agent_identity):
        self.device = device
        self.agent_identity = agent_identity

    @property
    def is_authenticated(self):
        return True

    @property
    def tenant_id(self):
        return self.device.tenant_id

    def __str__(self):
        return f"AgentPrincipal({self.device.hostname})"


class AgentAuthentication(BaseAuthentication):
    """
    DRF authentication class that validates Agent credential tokens.
    Header format: Authorization: Agent <raw_token>
    """
    def authenticate_header(self, request):
        return 'Agent realm="api"'

    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'agent':
            return None

        raw_token = parts[1]
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        try:
            agent_identity = AgentIdentity.objects.select_related('device').get(
                credential_hash=token_hash
            )
        except AgentIdentity.DoesNotExist:
            raise AuthenticationFailed("Invalid agent credential.")

        # Validate Identity Status & Expiration
        if agent_identity.status != 'ACTIVE':
            raise AuthenticationFailed("Agent credential is no longer active.")
        if agent_identity.expires_at and timezone.now() > agent_identity.expires_at:
            agent_identity.status = 'EXPIRED'
            agent_identity.save(update_fields=['status'])
            raise AuthenticationFailed("Agent credential has expired.")

        device = agent_identity.device

        # Validate Device Enrollment & Block States
        if device.enrollment_status != EnrollmentStatus.ENROLLED:
            raise AuthenticationFailed("Device is not enrolled.")
        if device.operational_status == OperationalStatus.BLOCKED:
            raise AuthenticationFailed("Device is blocked.")

        return (AgentPrincipal(device, agent_identity), agent_identity)


class IsAgentAuthenticated(BasePermission):
    """
    Permission class requiring requests to be authenticated specifically as an Agent.
    """
    def has_permission(self, request, view):
        return (
            request.user is not None and
            getattr(request.user, 'is_authenticated', False) and
            isinstance(request.user, AgentPrincipal)
        )
