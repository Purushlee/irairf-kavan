from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from common.tenant.permissions import IsTenantAdmin, IsSecurityAnalystOrAbove
from .models import Device
from .serializers import DeviceDetailSerializer, DeviceListSerializer, HeartbeatSerializer


class DeviceViewSet(ModelViewSet):
    def get_permissions(self):
        if self.action in ('block', 'unblock', 'destroy'):
            return [IsTenantAdmin()]
        return [IsSecurityAnalystOrAbove()]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'role', None) == 'SUPER_ADMIN':
            return Device.objects.all()
        return Device.objects.filter(tenant__memberships__user=user, tenant__memberships__is_active=True)

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return DeviceDetailSerializer
        return DeviceListSerializer

    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):
        device = self.get_object()
        device.status = 'BLOCKED'
        device.save(update_fields=['status'])
        return Response({'status': 'blocked'})

    @action(detail=True, methods=['post'])
    def unblock(self, request, pk=None):
        device = self.get_object()
        device.status = 'OFFLINE'
        device.save(update_fields=['status'])
        return Response({'status': 'unblocked'})

    @action(detail=True, methods=['post'])
    def heartbeat(self, request, pk=None):
        device = self.get_object()
        serializer = HeartbeatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(device=device)
        import django.utils.timezone as tz
        device.last_seen = tz.now()
        device.status = 'ONLINE'
        device.save(update_fields=['last_seen', 'status'])
        return Response({'status': 'ok'})
