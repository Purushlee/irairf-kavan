from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from common.tenant.permissions import IsSecurityAnalystOrAbove
from .models import Incident, IncidentNote
from .serializers import IncidentDetailSerializer, IncidentListSerializer, IncidentNoteSerializer


class IncidentViewSet(ModelViewSet):
    permission_classes = [IsSecurityAnalystOrAbove]

    def get_queryset(self):
        user = self.request.user
        qs = Incident.objects.all()
        if getattr(user, 'role', None) != 'SUPER_ADMIN':
            qs = qs.filter(tenant_id=user.tenant_id)
        sev = self.request.query_params.get('severity')
        if sev:
            qs = qs.filter(severity=sev)
        stat = self.request.query_params.get('status')
        if stat:
            qs = qs.filter(status=stat)
        return qs

    def get_serializer_class(self):
        if self.action in ('retrieve',):
            return IncidentDetailSerializer
        return IncidentListSerializer

    def perform_create(self, serializer):
        serializer.save(tenant_id=self.request.user.tenant_id)

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        incident = self.get_object()
        incident.status = 'RESOLVED'
        incident.resolved_at = timezone.now()
        incident.save(update_fields=['status', 'resolved_at'])
        return Response({'status': 'resolved'})

    @action(detail=True, methods=['post'])
    def add_note(self, request, pk=None):
        incident = self.get_object()
        note = IncidentNote.objects.create(
            incident=incident,
            author=request.user,
            content=request.data.get('content', ''),
        )
        return Response(IncidentNoteSerializer(note).data, status=status.HTTP_201_CREATED)
