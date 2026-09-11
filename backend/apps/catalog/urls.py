from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.catalog.api.views import CatalogSearchAPIView, PlatformCatalogItemViewSet

router = DefaultRouter()
router.register(r'platform/catalog', PlatformCatalogItemViewSet, basename='platform-catalog')

urlpatterns = [
    path('catalog/search/', CatalogSearchAPIView.as_view(), name='catalog-search'),
    path('', include(router.urls)),
]
