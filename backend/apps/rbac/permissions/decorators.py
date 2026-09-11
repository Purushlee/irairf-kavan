"""
KAVAN v6.0 — Enterprise Granular RBAC & ABAC Security Permissions
===================================================================
Provides role-based access control (RBAC) and attribute-based/object-level (ABAC)
access guards to prevent IDOR and cross-tenant data leakage.

Role Permissions Mapping:
  SUPER_ADMIN      → wildcard ["*"]
  TENANT_ADMIN     → full tenant scope (users, products, deployments, billing, security, audit)
  SECURITY_ANALYST → security.read, security.manage, audit.read, users.read
  DEVELOPER        → products.*, deployments.*, audit.read
  END_USER         → products.read, users.read_self
"""

from rest_framework.permissions import BasePermission
from apps.authentication.models import User

# Granular Permission Taxonomy
ROLE_PERMISSIONS_MAP = {
    "SUPER_ADMIN": ["*"],
    "TENANT_ADMIN": [
        "users.read", "users.create", "users.update", "users.delete",
        "tenants.read", "tenants.update",
        "products.read", "products.create", "products.publish", "products.delete",
        "deployments.read", "deployments.create", "deployments.rollback",
        "billing.read", "billing.manage",
        "audit.read", "security.read", "security.manage",
    ],
    "SECURITY_ANALYST": [
        "audit.read", "security.read", "security.manage", "users.read",
    ],
    "DEVELOPER": [
        "products.read", "products.create", "deployments.read", "deployments.create", "deployments.rollback", "audit.read",
    ],
    "END_USER": [
        "products.read", "users.read_self",
    ],
}


class IsCustomer(BasePermission):
    message = "This action requires the CUSTOMER role."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.END_USER)


class IsAdmin(BasePermission):
    message = "This action requires the ADMIN role."

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            (request.user.role in [User.Role.SUPER_ADMIN, User.Role.TENANT_ADMIN] or request.user.is_superuser)
        )


class IsAuditor(BasePermission):
    message = "This action requires the AUDITOR or SECURITY_ANALYST role."

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and
            request.user.role in [User.Role.SECURITY_ANALYST, User.Role.SUPER_ADMIN]
        )


def HasPermission(permission_string: str):
    """
    Factory creating a DRF permission class that checks for a specific granular permission string.
    Example: permission_classes = [IsAuthenticated, HasPermission('deployments.rollback')]
    """
    class _PermissionCheck(BasePermission):
        message = f"Permission denied. Required scope: {permission_string}"

        def has_permission(self, request, view):
            if not (request.user and request.user.is_authenticated):
                return False
            if request.user.is_superuser or request.user.role == "SUPER_ADMIN":
                return True

            user_permissions = ROLE_PERMISSIONS_MAP.get(request.user.role, [])
            return "*" in user_permissions or permission_string in user_permissions

    return _PermissionCheck


class IsTenantObjectOwner(BasePermission):
    """
    ABAC / Object-Level Access Guard:
    Prevents IDOR and Horizontal Privilege Escalation by verifying that
    the target resource's `tenant_id` matches `request.user.tenant_id`.
    """
    message = "Forbidden. Access to resources outside your organization tenant is strictly denied."

    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False

        # Super Admin override
        if request.user.is_superuser or request.user.role == "SUPER_ADMIN":
            return True

        # Tenant boundary check
        obj_tenant_id = getattr(obj, "tenant_id", None)
        if obj_tenant_id is not None:
            if str(obj_tenant_id) != str(request.user.tenant_id):
                return False

        # User ownership check if non-admin user
        if request.user.role == "END_USER":
            obj_user_id = getattr(obj, "user_id", None) or getattr(getattr(obj, "user", None), "id", None)
            if obj_user_id and str(obj_user_id) != str(request.user.id):
                return False

        return True
