from typing import Optional

from common.repositories.base_repository import BaseRepository
from apps.catalog.models import CatalogItem


class CatalogItemRepository(BaseRepository):
    """
    All access is via Django's ORM query builder, which binds parameters
    positionally at the database driver level -- no string concatenation
    or f-string interpolation of user input is permitted anywhere here.
    (Spec section 5.1: 'Zero dynamic string concatenation'.)
    """
    model = CatalogItem

    @classmethod
    def get_by_sku(cls, sku: str) -> Optional[CatalogItem]:
        return cls.get_queryset().filter(sku=sku, is_active=True).first()

    @classmethod
    def search(cls, query: str = '', category_slug: str = '', min_price=None, max_price=None):
        """
        Mirrors spec Q5's catalog-search contract:
          GET /catalog/search?q=<term>&category=<slug>&min_price=10
        Every filter below is a bound ORM parameter, never raw SQL text.
        """
        qs = cls.get_queryset().filter(is_active=True).select_related('category')

        if query:
            qs = qs.filter(name__icontains=query)
        if category_slug:
            qs = qs.filter(category__slug=category_slug)
        if min_price is not None:
            qs = qs.filter(price__gte=min_price)
        if max_price is not None:
            qs = qs.filter(price__lte=max_price)

        return qs.order_by('name')

    @classmethod
    def get_active(cls):
        return cls.get_queryset().filter(is_active=True)
