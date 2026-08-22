"""
KAVAN — Catalog API Views
============================================================
Implements spec Q5's "Catalog Search" contract:

  GET /api/v1/catalog/search/?q=<term>&category=<slug>&min_price=10
    -> 200 OK, sanitized JSON array of items (schema-compliant)

All inputs arrive as DRF query params (never string-interpolated
into SQL); CatalogService -> CatalogItemRepository -> Django ORM
handles parameter binding end-to-end.
"""

from decimal import Decimal, InvalidOperation

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter

from apps.catalog.models import CatalogItem
from apps.catalog.api.serializers import CatalogItemSerializer
from apps.catalog.services.catalog_service import CatalogService
from apps.rbac.permissions.decorators import IsAdmin


def _parse_decimal(raw):
    if raw in (None, ''):
        return None
    try:
        return Decimal(raw)
    except (InvalidOperation, TypeError):
        return None


class CatalogSearchAPIView(APIView):
    """Public-facing, injection-safe catalog search (spec Q5)."""

    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = CatalogService()

    @extend_schema(
        summary="Search the product catalog",
        parameters=[
            OpenApiParameter("q", str, description="Free-text search term"),
            OpenApiParameter("category", str, description="Category slug"),
            OpenApiParameter("min_price", str, description="Minimum price"),
            OpenApiParameter("max_price", str, description="Maximum price"),
        ],
    )
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        category_slug = request.query_params.get('category', '').strip()
        min_price = _parse_decimal(request.query_params.get('min_price'))
        max_price = _parse_decimal(request.query_params.get('max_price'))

        items = self.service.search(
            query=query, category_slug=category_slug,
            min_price=min_price, max_price=max_price,
        )
        serializer = CatalogItemSerializer(items, many=True)
        return Response({'success': True, 'count': len(serializer.data), 'results': serializer.data})


class PlatformCatalogItemViewSet(viewsets.ModelViewSet):
    """Admin CRUD for catalog items (spec Q4: 'Full CRUD operations')."""

    queryset = CatalogItem.objects.all()
    serializer_class = CatalogItemSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(summary="Adjust stock for an item")
    @action(detail=True, methods=['post'])
    def adjust_stock(self, request, pk=None):
        item = self.get_object()
        try:
            delta = int(request.data.get('delta', 0))
        except (TypeError, ValueError):
            return Response({'success': False, 'error': 'delta must be an integer'},
                             status=status.HTTP_400_BAD_REQUEST)

        new_qty = item.stock_quantity + delta
        if new_qty < 0:
            return Response({'success': False, 'error': 'Insufficient stock for this adjustment'},
                             status=status.HTTP_400_BAD_REQUEST)

        item.stock_quantity = new_qty
        item.save(update_fields=['stock_quantity', 'updated_at'])
        return Response(CatalogItemSerializer(item).data)
