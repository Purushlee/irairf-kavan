"""
KAVAN v6.0 — Enterprise IAM Platform API Router (v1)
============================================================
KAVAN Platform routes:
  IAM       | Multi-Tenant | Security Center | Audit | Dashboard
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

router = DefaultRouter()

app_name = "api_v1"
urlpatterns = [
    # ---- IAM Core ----
    path("auth/",    include("apps.authentication.urls", namespace="auth")),
    path("audit/",   include("apps.audit.api.urls",      namespace="audit")),

    # ---- KAVAN Platform ----
    path("", include("apps.tenants.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.devices.urls")),
    path("", include("apps.security_events.urls")),
    path("", include("apps.incidents.urls")),
    path("", include("apps.policies.urls")),
    path("", include("apps.dashboard.urls")),
    path("", include("apps.products.urls")),
    path("billing/", include("apps.billing.urls", namespace="billing")),
    path("orders/", include("apps.orders.urls", namespace="orders")),

    # ---- Deprecated — kept for migration safety ----
    # path("", include("apps.catalog.urls")),
] + router.urls
