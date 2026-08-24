"""KAVAN v6.0 — Tenant API Views"""

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from common.tenant.permissions import IsSuperAdmin, IsTenantAdmin, IsSecurityAnalystOrAbove
from .models import Tenant, TenantLifecycleEvent
from .serializers import (
    TenantCreateSerializer, TenantDetailSerializer, TenantListSerializer,
)


class TenantViewSet(ModelViewSet):
    """
    CRUD for Tenants.
    SUPER_ADMIN: all tenants.
    TENANT_ADMIN: own tenant only (read + settings).
    """
    queryset = Tenant.objects.all()

    def get_permissions(self):
        if self.action == 'create':
            return [IsSuperAdmin()]
        return [IsSecurityAnalystOrAbove()]

    def get_serializer_class(self):
        if self.action == 'create':
            return TenantCreateSerializer
        if self.action in ('retrieve', 'update', 'partial_update'):
            return TenantDetailSerializer
        return TenantListSerializer

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'role', None) == 'SUPER_ADMIN':
            return Tenant.objects.all()
        return Tenant.objects.filter(id=user.tenant_id)

    def check_object_permissions(self, request, obj):
        super().check_object_permissions(request, obj)
        if self.action in ('update', 'partial_update'):
            if getattr(request.user, 'role', None) not in ('SUPER_ADMIN', 'TENANT_ADMIN'):
                self.permission_denied(request, message="Permission denied.")
        if self.action == 'destroy':
            if getattr(request.user, 'role', None) != 'SUPER_ADMIN':
                self.permission_denied(request, message="Permission denied.")

    def perform_create(self, serializer):
        tenant = serializer.save()
        TenantLifecycleEvent.objects.create(
            tenant=tenant,
            event_type='CREATED',
            actor=self.request.user,
        )

    @action(detail=True, methods=['post'], permission_classes=[IsSuperAdmin])
    def suspend(self, request, pk=None):
        tenant = self.get_object()
        tenant.status = 'SUSPENDED'
        tenant.save(update_fields=['status'])
        TenantLifecycleEvent.objects.create(
            tenant=tenant, event_type='SUSPENDED',
            actor=request.user, reason=request.data.get('reason', ''),
        )
        return Response({'status': 'suspended'})

    @action(detail=True, methods=['post'], permission_classes=[IsSuperAdmin])
    def activate(self, request, pk=None):
        tenant = self.get_object()
        tenant.status = 'ACTIVE'
        tenant.save(update_fields=['status'])
        TenantLifecycleEvent.objects.create(
            tenant=tenant, event_type='ACTIVATED', actor=request.user,
        )
        return Response({'status': 'activated'})
