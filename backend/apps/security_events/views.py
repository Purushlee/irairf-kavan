from rest_framework.viewsets import ReadOnlyModelViewSet
from common.tenant.permissions import IsSecurityAnalystOrAbove
from .models import SecurityEvent
from .serializers import SecurityEventSerializer


class SecurityEventViewSet(ReadOnlyModelViewSet):
    serializer_class = SecurityEventSerializer
    permission_classes = [IsSecurityAnalystOrAbove]

    def get_queryset(self):
        user = self.request.user
        qs = SecurityEvent.objects.all()
        if getattr(user, 'role', None) != 'SUPER_ADMIN':
            qs = qs.filter(tenant_id=user.tenant_id)
        severity = self.request.query_params.get('severity')
        if severity:
            qs = qs.filter(severity=severity)
        resolved = self.request.query_params.get('resolved')
        if resolved is not None:
            qs = qs.filter(is_resolved=resolved.lower() == 'true')
        return qs
