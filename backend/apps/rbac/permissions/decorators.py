"""
KAVAN — RBAC Permissions
============================================================
Fulfils spec Q3/Q4: exactly 3 personas, each with a distinct
access level, enforced per-route via DRF permission classes.

  ROLE: CUSTOMER  -> browse catalog, manage cart, checkout
  ROLE: ADMIN     -> manage inventory, view orders, update catalog
  ROLE: AUDITOR   -> read-only access to audit/security logs

Usage:
    permission_classes = [IsAuthenticated, IsAdmin]
    permission_classes = [IsAuthenticated, IsAdmin | IsAuditor]
"""

from rest_framework.permissions import BasePermission

from apps.authentication.models import User


class IsCustomer(BasePermission):
    message = "This action requires the CUSTOMER role."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == User.Role.CUSTOMER)


class IsAdmin(BasePermission):
    message = "This action requires the ADMIN (Store Administrator) role."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and (request.user.role == User.Role.ADMIN or request.user.is_superuser))


class IsAuditor(BasePermission):
    message = "This action requires the AUDITOR role."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == User.Role.AUDITOR)


def role_required(*roles):
    """
    Factory for a DRF permission class allowing any of the given roles.
    Example: permission_classes = [IsAuthenticated, role_required('ADMIN', 'AUDITOR')]
    """
    class _RoleRequired(BasePermission):
        message = f"This action requires one of these roles: {', '.join(roles)}."

        def has_permission(self, request, view):
            return bool(
                request.user and request.user.is_authenticated
                and (request.user.role in roles or request.user.is_superuser)
            )

    return _RoleRequired
