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

    def _validate_role_assignment(self, requestor, target_role):
        ROLE_HIERARCHY = {
            'SUPER_ADMIN': 5,
            'TENANT_ADMIN': 4,
            'SECURITY_ANALYST': 3,
            'DEVELOPER': 2,
            'END_USER': 1,
        }
        requestor_role = getattr(requestor, 'role', 'END_USER')
        if requestor_role == 'SUPER_ADMIN':
            return True
        requestor_score = ROLE_HIERARCHY.get(requestor_role, 0)
        target_score = ROLE_HIERARCHY.get(target_role, 0)
        return target_score < requestor_score

    def _can_manage_user(self, requestor, target_user):
        ROLE_HIERARCHY = {
            'SUPER_ADMIN': 5,
            'TENANT_ADMIN': 4,
            'SECURITY_ANALYST': 3,
            'DEVELOPER': 2,
            'END_USER': 1,
        }
        requestor_role = getattr(requestor, 'role', 'END_USER')
        if requestor_role == 'SUPER_ADMIN':
            return True
        target_role = getattr(target_user, 'role', 'END_USER')
        requestor_score = ROLE_HIERARCHY.get(requestor_role, 0)
        target_score = ROLE_HIERARCHY.get(target_role, 0)
        return target_score < requestor_score

    def _is_last_active_super_admin(self, target_user):
        if target_user.role != 'SUPER_ADMIN' or target_user.status != 'ACTIVE':
            return False
        active_super_admins_count = User.objects.filter(role='SUPER_ADMIN', status='ACTIVE').count()
        return active_super_admins_count <= 1

    def get_object(self):
        obj = super().get_object()
        user = self.request.user
        if self.action in ('update', 'partial_update', 'destroy', 'disable', 'enable', 'reset_password', 'force_logout', 'assign_role'):
            if obj != user and not self._can_manage_user(user, obj):
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("You do not have permission to manage this user.")
        return obj

    def get_permissions(self):
        if self.action in ('retrieve', 'update', 'partial_update'):
            from rest_framework.permissions import IsAuthenticated, BasePermission
            class IsTenantAdminOrSelf(BasePermission):
                def has_object_permission(self, request, view, obj):
                    user = request.user
                    if getattr(user, 'role', None) in ('SUPER_ADMIN', 'TENANT_ADMIN'):
                        return True
                    return obj == user
            return [IsAuthenticated(), IsTenantAdminOrSelf()]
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

    def update(self, request, *args, **kwargs):
        # Prevent self-role or self-tenant tampering
        if str(request.user.id) == str(kwargs.get('pk')):
            if 'role' in request.data or 'tenant_id' in request.data:
                from rest_framework.exceptions import ValidationError
                raise ValidationError("You cannot modify your own role or tenant ID.")
        return super().update(request, *args, **kwargs)

    def perform_destroy(self, instance):
        if self._is_last_active_super_admin(instance):
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Cannot delete the last active Super Administrator.")
        instance.delete()

    def create(self, request, *args, **kwargs):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        
        # Role hierarchy validation
        if not self._validate_role_assignment(request.user, data['role']):
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'role': 'You are not authorized to assign this role.'})
            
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
        return Response(UserDetailSerializer(user).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        user = self.get_object()
        if self._is_last_active_super_admin(user):
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Cannot disable the last active Super Administrator.")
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
        from django.db import transaction
        from django.utils import timezone
        from apps.authentication.models import RefreshToken
        with transaction.atomic():
            user.set_password(new_password)
            user.save()
            UserSession.objects.filter(user=user, is_active=True).update(is_active=False)
            RefreshToken.objects.filter(user=user, is_revoked=False).update(is_revoked=True, revoked_at=timezone.now())
        return Response({'status': 'password_reset'})

    @action(detail=True, methods=['post'])
    def force_logout(self, request, pk=None):
        user = self.get_object()
        from django.db import transaction
        from django.utils import timezone
        from apps.authentication.models import RefreshToken
        with transaction.atomic():
            UserSession.objects.filter(user=user, is_active=True).update(is_active=False)
            RefreshToken.objects.filter(user=user, is_revoked=False).update(is_revoked=True, revoked_at=timezone.now())
        return Response({'status': 'all_sessions_revoked'})

    @action(detail=True, methods=['post'])
    def assign_role(self, request, pk=None):
        user = self.get_object()
        serializer = AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_role = serializer.validated_data['role']
        
        # Last active Super Admin check (if target is currently Super Admin and new role is different)
        if user.role == 'SUPER_ADMIN' and new_role != 'SUPER_ADMIN':
            if self._is_last_active_super_admin(user):
                from rest_framework.exceptions import ValidationError
                raise ValidationError("Cannot demote the last active Super Administrator.")
                
        # Role hierarchy validation for assignment
        if not self._validate_role_assignment(request.user, new_role):
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'role': 'You are not authorized to assign this role.'})
            
        user.role = new_role
        user.save(update_fields=['role'])
        return Response({'status': 'role_assigned', 'role': user.role})

    @action(detail=True, methods=['get'])
    def sessions(self, request, pk=None):
        user = self.get_object()
        sessions = UserSession.objects.filter(user=user).order_by('-last_active')
        return Response(UserSessionSerializer(sessions, many=True).data)
