from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema
from common.responses.standard_response import StandardResponse
from apps.rbac.permissions.decorators import IsAdmin, IsAuditor
from apps.audit.repositories.audit_repository import AuditRepository
from apps.audit.api.serializers import AuditEventSerializer

class AuditViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.repo = AuditRepository()
        
    def get_permissions(self):
        if self.action == 'list':
            # Spec Q3: AUDITOR gets read-only security console access;
            # ADMIN can also review audit trails for their store.
            return [IsAuthenticated(), (IsAuditor | IsAdmin)()]
        return super().get_permissions()
        
    @extend_schema(summary="List Audit Events", responses={200: AuditEventSerializer(many=True)})
    def list(self, request):
        # Spec Q3: AUDITOR sees the full security console (all events);
        # everyone else only ever sees their own event history.
        if request.user.role in ('AUDITOR', 'ADMIN') or request.user.is_superuser:
            events = self.repo.get_queryset().order_by('-created_at')[:500]
        else:
            events = self.repo.get_events_for_user(request.user.id)
        serializer = AuditEventSerializer(events, many=True)
        return StandardResponse.success(data=serializer.data)
