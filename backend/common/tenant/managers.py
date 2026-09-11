"""
KAVAN v6.0 — Tenant-Scoped ORM Managers
============================================================
TenantScopedManager automatically filters all queries to
the current tenant stored in thread-local context.

Usage:
    class MyModel(TenantIsolationMixin, UUIDMixin, TimestampMixin):
        ...  # objects = TenantScopedManager() inherited
"""

from django.db import models
from .context import get_current_tenant


class TenantScopedQuerySet(models.QuerySet):
    """QuerySet that filters by current tenant from thread-local context."""

    def for_current_tenant(self):
        tenant = get_current_tenant()
        if tenant is None:
            return self.none()
        return self.filter(tenant=tenant)


class TenantScopedManager(models.Manager):
    """Default manager for all tenant-scoped models.
    
    Automatically applies tenant filter so queries never
    accidentally leak cross-tenant data.
    """

    def get_queryset(self):
        from .context import is_global_context
        qs = TenantScopedQuerySet(self.model, using=self._db)
        
        if is_global_context():
            return qs
            
        tenant = get_current_tenant()
        if tenant is not None:
            return qs.filter(tenant=tenant)
            
        return qs.none() # Fail closed by default when no context is set!

    def unscoped(self):
        """Bypass tenant filter — use ONLY for SUPER_ADMIN operations."""
        return TenantScopedQuerySet(self.model, using=self._db)
