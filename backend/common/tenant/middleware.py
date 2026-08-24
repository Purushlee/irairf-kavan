"""
KAVAN v6.0 — Tenant Context Middleware
============================================================
Resolves the current tenant from JWT and stores it in
thread-local context so all DB queries are auto-scoped.
"""

from .context import clear_tenant_context, set_current_tenant


class TenantContextMiddleware:
    """
    Django middleware that binds the current tenant to thread-local storage.

    Flow:
        Request → Decode JWT → identify user → resolve tenant → set context
        Response → clear context

    Must be placed AFTER authentication middleware in MIDDLEWARE list.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            self._resolve_tenant(request)
            response = self.get_response(request)
        finally:
            clear_tenant_context()
        return response

    def _resolve_tenant(self, request) -> None:
        user = getattr(request, 'user', None)
        if user is None or not user.is_authenticated:
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            if auth_header.startswith('Bearer '):
                try:
                    from apps.authentication.authentication import JWTAuthentication
                    authenticator = JWTAuthentication()
                    auth_result = authenticator.authenticate(request)
                    if auth_result:
                        user, _ = auth_result
                        request.user = user
                except Exception:
                    pass

        if user is None or not user.is_authenticated:
            return

        if getattr(user, 'role', None) == 'SUPER_ADMIN':
            from .context import set_global_context
            set_global_context(True)
            return

        tenant_id = getattr(user, 'tenant_id', None)
        if not tenant_id:
            return

        try:
            from apps.tenants.models import Tenant
            tenant = Tenant.objects.get(id=tenant_id, status='ACTIVE')
            set_current_tenant(tenant)
        except Exception:
            pass  # No tenant context — unresolved
