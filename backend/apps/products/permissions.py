"""
KAVAN v6.0 — Product Registry Permissions (Phase 7)
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS

SUPER_ADMIN = 'SUPER_ADMIN'
TENANT_ADMIN = 'TENANT_ADMIN'
SECURITY_ANALYST = 'SECURITY_ANALYST'


def _get_role(request) -> str | None:
    user = request.user
    if not user or not user.is_authenticated:
        return None
    return getattr(user, 'role', None) or getattr(user, 'system_role', None)


class IsSuperAdmin(BasePermission):
    """Only SUPER_ADMIN may access this view (read or write)."""
    message = 'Only Super Admins can access this resource.'

    def has_permission(self, request, view):
        return _get_role(request) == SUPER_ADMIN


class IsSuperAdminOrReadOnly(BasePermission):
    """
    SUPER_ADMIN: full CRUD.
    TENANT_ADMIN / SECURITY_ANALYST: safe methods (GET, HEAD, OPTIONS) only.
    """
    message = 'Write access requires Super Admin privileges.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        role = _get_role(request)
        if request.method in SAFE_METHODS:
            return role in (SUPER_ADMIN, TENANT_ADMIN, SECURITY_ANALYST)
        return role == SUPER_ADMIN


class IsSuperAdminForWrite(BasePermission):
    """Alias kept for explicit import clarity."""
    message = 'Write access requires Super Admin privileges.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        role = _get_role(request)
        if request.method in SAFE_METHODS:
            return role in (SUPER_ADMIN, TENANT_ADMIN, SECURITY_ANALYST)
        return role == SUPER_ADMIN
