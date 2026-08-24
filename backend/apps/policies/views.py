from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from common.tenant.permissions import IsTenantAdmin, IsDeveloperOrAbove
from .models import Policy
from .serializers import PolicySerializer


class PolicyViewSet(ModelViewSet):
    serializer_class = PolicySerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsDeveloperOrAbove()]
        return [IsTenantAdmin()]

    def get_queryset(self):
        return Policy.objects.all()

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=True, methods=['post'])
    def toggle(self, request, pk=None):
        policy = self.get_object()
        policy.is_active = not policy.is_active
        policy.save(update_fields=['is_active'])
        return Response({'is_active': policy.is_active})
