"""
KAVAN — Cart & Order Models
============================================================
Fulfils the "Cart & Order Processing" module from the spec (Q4/Q5):
  "State preservation, transactional order generation, and stock
   management using ACID database transactions."

Money is stored as DecimalField (never float) to avoid rounding
drift. Stock decrements happen exclusively inside
OrderService.checkout(), wrapped in transaction.atomic() with
select_for_update() row locks -- see apps/orders/services/order_service.py.
"""

import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from common.models.base_model import BaseModel
from apps.catalog.models import CatalogItem


class Cart(BaseModel):
    """One active cart per user. Emptied (not deleted) on checkout."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart',
    )

    class Meta:
        db_table = 'orders_carts'

    def __str__(self):
        return f'Cart({self.user_id})'

    @property
    def subtotal(self):
        return sum((line.line_total for line in self.items.all()), start=0)


class CartItem(BaseModel):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    catalog_item = models.ForeignKey(CatalogItem, on_delete=models.PROTECT, related_name='cart_items')
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    class Meta:
        db_table = 'orders_cart_items'
        unique_together = ('cart', 'catalog_item')

    @property
    def line_total(self):
        return self.catalog_item.price * self.quantity


class OrderStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    CONFIRMED = 'CONFIRMED', 'Confirmed'
    FAILED = 'FAILED', 'Failed'
    CANCELLED = 'CANCELLED', 'Cancelled'
    SHIPPED = 'SHIPPED', 'Shipped'
    DELIVERED = 'DELIVERED', 'Delivered'


class Order(BaseModel):
    """
    A confirmed, immutable-once-created purchase record.
    order_number is a public-safe identifier (never expose the UUID PK
    directly in URLs sent to third parties such as payment providers).
    """

    order_number = models.CharField(max_length=32, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders',
    )

    status = models.CharField(max_length=16, choices=OrderStatus.choices, default=OrderStatus.PENDING)

    shipping_address = models.JSONField(default=dict)
    payment_method = models.CharField(max_length=64, blank=True)

    subtotal = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    tax_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default='INR')

    failure_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'orders_orders'
        indexes = [models.Index(fields=['user', 'status'])]

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f'ORD-{uuid.uuid4().hex[:12].upper()}'
        super().save(*args, **kwargs)


class OrderItem(BaseModel):
    """
    Snapshot of price/name at purchase time -- deliberately NOT a live
    FK-derived value, so historical orders stay accurate even if the
    catalog item's price changes later.
    """

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    catalog_item = models.ForeignKey(CatalogItem, on_delete=models.PROTECT, related_name='order_items')

    item_name = models.CharField(max_length=255)
    item_sku = models.CharField(max_length=64)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        db_table = 'orders_order_items'

    @property
    def line_total(self):
        return self.unit_price * self.quantity
