"""
KAVAN — Catalog Models
============================================================
Fulfils the "Product Catalog & Parameterized Search" module
from the Project Requirement & Architecture Specification (Q4/Q5).

Design notes:
  - Extends BaseModel: UUID PK, timestamps, soft delete (audit-friendly).
  - `stock_quantity` is decremented only inside an atomic transaction
    from apps.orders (never mutated directly by request handlers).
  - No field here is ever interpolated into raw SQL: all reads/writes
    go through CatalogItemRepository -> Django ORM (parameterized).
"""

from django.core.validators import MinValueValidator
from django.db import models

from common.models.base_model import BaseModel


class CatalogCategory(BaseModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = 'catalog_categories'
        verbose_name_plural = 'Catalog Categories'

    def __str__(self):
        return self.name


class CatalogItem(BaseModel):
    """A purchasable item in the catalog (spec: 'Product')."""

    sku = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    category = models.ForeignKey(
        CatalogCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='items',
    )
    description = models.TextField(blank=True)

    price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default='INR')

    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    image_url = models.URLField(blank=True, max_length=1024)

    class Meta:
        db_table = 'catalog_items'
        indexes = [
            models.Index(fields=['category', 'price']),
            models.Index(fields=['sku']),
        ]

    def __str__(self):
        return f'{self.name} ({self.sku})'

    @property
    def in_stock(self) -> bool:
        return self.stock_quantity > 0
