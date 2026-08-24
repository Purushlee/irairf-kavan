from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema
from common.responses.standard_response import StandardResponse
from apps.audit.repositories.audit_repository import AuditRepository
from apps.audit.api.serializers import AuditEventSerializer

class AuditViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.repo = AuditRepository()
        
    @extend_schema(summary="List Audit Events", responses={200: AuditEventSerializer(many=True)})
    def list(self, request):
        user = request.user
        role = getattr(user, 'role', 'END_USER')
        
        if role == 'SUPER_ADMIN' or user.is_superuser:
            events = self.repo.get_queryset()
        elif role in ('TENANT_ADMIN', 'SECURITY_ANALYST'):
            events = self.repo.get_queryset().filter(tenant_id=user.tenant_id)
        else:
            events = self.repo.get_events_for_user(user.id)
            
        events = events.order_by('-created_at')[:500]
        serializer = AuditEventSerializer(events, many=True)
        return StandardResponse.success(data=serializer.data)

    @extend_schema(summary="Retrieve Audit Event", responses={200: AuditEventSerializer})
    def retrieve(self, request, pk=None):
        user = request.user
        role = getattr(user, 'role', 'END_USER')
        
        event = self.repo.get_by_id(pk)
        if not event:
            return Response({"detail": "Not found."}, status=404)
            
        if role == 'SUPER_ADMIN' or user.is_superuser:
            pass
        elif role in ('TENANT_ADMIN', 'SECURITY_ANALYST'):
            if str(event.tenant_id) != str(user.tenant_id):
                return Response({"detail": "Not found."}, status=404)
        else:
            if event.user_id != user.id:
                return Response({"detail": "Not found."}, status=404)
                
        serializer = AuditEventSerializer(event)
        return Response(serializer.data)
