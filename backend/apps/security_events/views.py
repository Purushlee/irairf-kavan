from rest_framework.viewsets import ReadOnlyModelViewSet
from common.tenant.permissions import IsSecurityAnalystOrAbove
from .models import SecurityEvent
from .serializers import SecurityEventSerializer


class SecurityEventViewSet(ReadOnlyModelViewSet):
    serializer_class = SecurityEventSerializer
    permission_classes = [IsSecurityAnalystOrAbove]

    def get_queryset(self):
        qs = SecurityEvent.objects.all()
        severity = self.request.query_params.get('severity')
        if severity:
            qs = qs.filter(severity=severity)
        resolved = self.request.query_params.get('resolved')
        if resolved is not None:
            qs = qs.filter(is_resolved=resolved.lower() == 'true')
        return qs
