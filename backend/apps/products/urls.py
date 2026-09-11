"""
KAVAN v6.0 — Product Registry URLs (Phase 7)
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.products.views import (
    ProductCategoryViewSet,
    ProductViewSet,
    MarketplaceViewSet,
    ProductVersionViewSet,
    ProductDependencyViewSet,
    ProductConfigurationViewSet,
    TenantProductAssignmentViewSet,
    ProductHealthViewSet,
    ProductPlanViewSet,
    SubscriptionViewSet,
    ProductLicenseViewSet,
)

router = DefaultRouter()
router.register(r'products/categories', ProductCategoryViewSet, basename='product-category')
router.register(r'products/marketplace', MarketplaceViewSet, basename='marketplace')
router.register(r'products/registry', ProductViewSet, basename='product')
router.register(r'products/versions', ProductVersionViewSet, basename='product-version')
router.register(r'products/dependencies', ProductDependencyViewSet, basename='product-dependency')
router.register(r'products/configurations', ProductConfigurationViewSet, basename='product-configuration')
router.register(r'products/assignments', TenantProductAssignmentViewSet, basename='product-assignment')
router.register(r'products/health', ProductHealthViewSet, basename='product-health')
router.register(r'products/plans', ProductPlanViewSet, basename='product-plan')
router.register(r'products/subscriptions', SubscriptionViewSet, basename='product-subscription')
router.register(r'products/licenses', ProductLicenseViewSet, basename='product-license')

urlpatterns = [
    path('', include(router.urls)),
]
