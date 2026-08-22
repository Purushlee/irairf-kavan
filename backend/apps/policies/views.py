from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from common.tenant.permissions import IsTenantAdmin
from .models import Policy
from .serializers import PolicySerializer


class PolicyViewSet(ModelViewSet):
    serializer_class = PolicySerializer
    permission_classes = [IsTenantAdmin]

    def get_queryset(self):
        user = self.request.user
        qs = Policy.objects.all()
        if getattr(user, 'role', None) != 'SUPER_ADMIN':
            qs = qs.filter(tenant_id=user.tenant_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(tenant_id=self.request.user.tenant_id)

    @action(detail=True, methods=['post'])
    def toggle(self, request, pk=None):
        policy = self.get_object()
        policy.is_active = not policy.is_active
        policy.save(update_fields=['is_active'])
        return Response({'is_active': policy.is_active})
