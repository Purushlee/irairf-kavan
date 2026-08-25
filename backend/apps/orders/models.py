import uuid
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from common.models.base_model import BaseModel
from common.models.mixins import TenantIsolationMixin
from apps.catalog.models import CatalogItem
from apps.billing.models import Payment


class Cart(TenantIsolationMixin, BaseModel):
    """One active cart per tenant/user."""

    tenant_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='carts',
    )

    class Meta:
        db_table = 'orders_carts'

    def __str__(self):
        return f'Cart({self.tenant_admin_id})'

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


class Order(TenantIsolationMixin, BaseModel):
    """
    A confirmed, immutable-once-created purchase record.
    order_number is a public-safe identifier.
    """

    order_number = models.CharField(max_length=32, unique=True, editable=False)
    tenant_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders',
    )

    status = models.CharField(max_length=16, choices=OrderStatus.choices, default=OrderStatus.PENDING)
    
    # Tie the order to our unified billing payment model
    payment = models.ForeignKey(Payment, null=True, blank=True, on_delete=models.SET_NULL, related_name='orders')

    shipping_address = models.JSONField(default=dict)
    payment_method = models.CharField(max_length=64, blank=True)

    subtotal = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    tax_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default='INR')

    failure_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'orders_orders'
        indexes = [models.Index(fields=['tenant', 'status'])]

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f'ORD-{uuid.uuid4().hex[:12].upper()}'
        super().save(*args, **kwargs)


class OrderItem(BaseModel):
    """
    Snapshot of price/name at purchase time.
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
