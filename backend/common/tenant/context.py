"""
KAVAN v6.0 — Multi-Tenant Thread-Local Context
============================================================
Stores the current tenant in thread-local storage.
Set by TenantContextMiddleware on every authenticated request.
"""

import threading

_tenant_context = threading.local()


def get_current_tenant():
    """Return the Tenant bound to the current request thread (or None)."""
    return getattr(_tenant_context, 'tenant', None)


def set_current_tenant(tenant) -> None:
    """Bind a Tenant to the current request thread."""
    _tenant_context.tenant = tenant


def clear_tenant_context() -> None:
    """Called at end of request to release the tenant binding."""
    if hasattr(_tenant_context, 'tenant'):
        del _tenant_context.tenant
