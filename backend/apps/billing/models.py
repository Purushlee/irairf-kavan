import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _

from common.models.mixins import UUIDMixin, TimestampMixin, TenantIsolationMixin

class BaseModel(UUIDMixin, TimestampMixin):
    class Meta:
        abstract = True

class TenantScopedModel(TenantIsolationMixin, BaseModel):
    class Meta:
        abstract = True


class BillingCustomer(TenantScopedModel):
    """
    Tenant's payment-provider customer identity.
    """
    provider = models.CharField(max_length=50, default="razorpay")
    provider_customer_id = models.CharField(max_length=255, unique=True)
    email = models.EmailField(blank=True)
    currency = models.CharField(max_length=3, default='INR')
    status = models.CharField(max_length=50, default='ACTIVE')

    class Meta:
        db_table = 'billing_customers'

    def __str__(self):
        return f"{self.tenant.name} - {self.provider_customer_id}"


class PaymentMethodReference(TenantScopedModel):
    """
    Reference to a secure payment method stored at the gateway.
    Never stores raw card numbers.
    """
    billing_customer = models.ForeignKey(BillingCustomer, on_delete=models.CASCADE, related_name='payment_methods')
    provider_payment_method_id = models.CharField(max_length=255)
    type = models.CharField(max_length=50, default='card')
    last4 = models.CharField(max_length=4, blank=True)
    exp_month = models.IntegerField(null=True, blank=True)
    exp_year = models.IntegerField(null=True, blank=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = 'billing_payment_methods'

    def __str__(self):
        return f"{self.type} ending in {self.last4}"


class Payment(TenantScopedModel):
    """
    Record of a payment attempt and its outcome.
    """
    class Status(models.TextChoices):
        SUCCESS = 'SUCCESS', _('Success')
        FAILED = 'FAILED', _('Failed')
        PENDING = 'PENDING', _('Pending')
        REFUNDED = 'REFUNDED', _('Refunded')

    subscription = models.ForeignKey('products.Subscription', on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    provider_payment_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    provider_order_id = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_method_details = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = 'billing_payments'
        ordering = ['-created_at']

    def __str__(self):
        return f"Payment {self.id} - {self.status}"


class Invoice(TenantScopedModel):
    """
    Official invoice generated for a billing cycle.
    """
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', _('Draft')
        OPEN = 'OPEN', _('Open')
        PAID = 'PAID', _('Paid')
        VOID = 'VOID', _('Void')
        REFUNDED = 'REFUNDED', _('Refunded')
        UNCOLLECTIBLE = 'UNCOLLECTIBLE', _('Uncollectible')

    subscription = models.ForeignKey('products.Subscription', on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    payment = models.OneToOneField(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoice')
    number = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    provider_invoice_id = models.CharField(max_length=255, null=True, blank=True)
    pdf_url = models.URLField(max_length=1024, blank=True)
    due_date = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'billing_invoices'
        ordering = ['-created_at']

    def __str__(self):
        return f"Invoice {self.number}"


class InvoiceLineItem(BaseModel):
    """
    Granular items on an invoice (e.g. Plan cost, Tax).
    """
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='line_items')
    product = models.ForeignKey('products.Product', on_delete=models.SET_NULL, null=True, blank=True)
    plan = models.ForeignKey('products.ProductPlan', on_delete=models.SET_NULL, null=True, blank=True)
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = 'billing_invoice_line_items'


class BillingEvent(TenantScopedModel):
    """
    Idempotent event log for processing webhooks and internal transitions.
    """
    event_type = models.CharField(max_length=100)
    provider_event_id = models.CharField(max_length=255, unique=True)
    payload = models.JSONField()
    processed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=50, default='PENDING')
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = 'billing_events'

    def __str__(self):
        return f"Event {self.provider_event_id} - {self.status}"
