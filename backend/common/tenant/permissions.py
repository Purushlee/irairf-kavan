"""
KAVAN v6.0 — Tenant-Level DRF Permissions
============================================================
"""

from rest_framework.permissions import BasePermission
from apps.authentication.permissions import IsMFAAuthenticated
from .context import get_current_tenant


class IsSuperAdmin(BasePermission):
    """Allows access only to SUPER_ADMIN role (any tenant)."""
    def has_permission(self, request, view):
        if not IsMFAAuthenticated().has_permission(request, view):
            return False
        return (
            request.user and
            request.user.is_authenticated and
            getattr(request.user, 'role', None) == 'SUPER_ADMIN'
        )


class IsTenantAdmin(BasePermission):
    """Allows access to TENANT_ADMIN or SUPER_ADMIN of the same tenant."""
    def has_permission(self, request, view):
        if not IsMFAAuthenticated().has_permission(request, view):
            return False
        return (
            request.user and
            request.user.is_authenticated and
            getattr(request.user, 'role', None) in ('SUPER_ADMIN', 'TENANT_ADMIN')
        )


class IsSameTenant(BasePermission):
    """Object-level: denies access if object.tenant != request user's tenant."""
    def has_object_permission(self, request, view, obj):
        tenant = get_current_tenant()
        if tenant is None:
            # SUPER_ADMIN has no tenant context — allow all
            return getattr(request.user, 'role', None) == 'SUPER_ADMIN'
        obj_tenant = getattr(obj, 'tenant', None) or getattr(obj, 'tenant_id', None)
        return str(obj_tenant) == str(tenant.id) if obj_tenant else False


class IsSecurityAnalystOrAbove(BasePermission):
    """Allows SUPER_ADMIN, TENANT_ADMIN, SECURITY_ANALYST."""
    ALLOWED_ROLES = ('SUPER_ADMIN', 'TENANT_ADMIN', 'SECURITY_ANALYST')

    def has_permission(self, request, view):
        if not IsMFAAuthenticated().has_permission(request, view):
            return False
        return (
            request.user and
            request.user.is_authenticated and
            getattr(request.user, 'role', None) in self.ALLOWED_ROLES
        )


class IsDeveloperOrAbove(BasePermission):
    """Allows SUPER_ADMIN, TENANT_ADMIN, SECURITY_ANALYST, DEVELOPER."""
    ALLOWED_ROLES = ('SUPER_ADMIN', 'TENANT_ADMIN', 'SECURITY_ANALYST', 'DEVELOPER')

    def has_permission(self, request, view):
        if not IsMFAAuthenticated().has_permission(request, view):
            return False
        return (
            request.user and
            request.user.is_authenticated and
            getattr(request.user, 'role', None) in self.ALLOWED_ROLES
        )
