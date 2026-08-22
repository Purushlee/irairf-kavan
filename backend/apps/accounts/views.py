"""KAVAN v6.0 — User Management Views"""

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from common.tenant.permissions import IsTenantAdmin, IsSuperAdmin
from apps.authentication.models import User
from .models import UserProfile, UserSession
from .serializers import (
    AssignRoleSerializer, UserCreateSerializer,
    UserDetailSerializer, UserListSerializer, UserSessionSerializer,
)


class UserViewSet(ModelViewSet):
    """
    User management — tenant-scoped for TENANT_ADMIN.
    SUPER_ADMIN can see all users.
    """

    def get_permissions(self):
        return [IsTenantAdmin()]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'role', None) == 'SUPER_ADMIN':
            return User.objects.all().select_related('profile')
        return User.objects.filter(tenant_id=user.tenant_id).select_related('profile')

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        if self.action in ('retrieve', 'update', 'partial_update'):
            return UserDetailSerializer
        return UserListSerializer

    def create(self, request, *args, **kwargs):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = User.objects.create_user(
            email=data['email'],
            password=data['password'],
            first_name=data['first_name'],
            last_name=data.get('last_name', ''),
            role=data['role'],
        )
        if getattr(request.user, 'role', None) == 'SUPER_ADMIN' and 'tenant_id' in data:
            user.tenant_id = data['tenant_id']
        else:
            user.tenant_id = request.user.tenant_id
        user.status = 'ACTIVE'
        user.save(update_fields=['tenant_id', 'status'])
        UserProfile.objects.create(user=user)
        return Response(UserDetailSerializer(user).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        user = self.get_object()
        user.status = 'DISABLED'
        user.save(update_fields=['status'])
        return Response({'status': 'disabled'})

    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        user = self.get_object()
        user.status = 'ACTIVE'
        user.save(update_fields=['status'])
        return Response({'status': 'enabled'})

    @action(detail=True, methods=['post'])
    def reset_password(self, request, pk=None):
        user = self.get_object()
        new_password = request.data.get('password')
        if not new_password:
            return Response({'error': 'password required'}, status=400)
        user.set_password(new_password)
        user.save()
        return Response({'status': 'password_reset'})

    @action(detail=True, methods=['post'])
    def force_logout(self, request, pk=None):
        user = self.get_object()
        UserSession.objects.filter(user=user, is_active=True).update(is_active=False)
        return Response({'status': 'all_sessions_revoked'})

    @action(detail=True, methods=['post'])
    def assign_role(self, request, pk=None):
        user = self.get_object()
        serializer = AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.role = serializer.validated_data['role']
        user.save(update_fields=['role'])
        return Response({'status': 'role_assigned', 'role': user.role})

    @action(detail=True, methods=['get'])
    def sessions(self, request, pk=None):
        user = self.get_object()
        sessions = UserSession.objects.filter(user=user).order_by('-last_active')
        return Response(UserSessionSerializer(sessions, many=True).data)
