"""
KAVAN v6.0 — Product Registry Models (Phase 7)
============================================================
Hierarchy:
  ProductCategory
      └─ Product  (global; SUPER_ADMIN managed)
             ├─ ProductVersion
             │       └─ ProductConfiguration
             └─ ProductDependency
  TenantProductAssignment  (bridge: global product ↔ tenant)
  ProductHealth            (per-tenant health snapshot)

Design rules:
  - ProductCategory / Product / ProductVersion are GLOBAL — no
    TenantIsolationMixin.  SUPER_ADMIN publishes to the platform;
    tenants receive access via TenantProductAssignment.
  - TenantProductAssignment + ProductHealth carry an explicit
    tenant FK but are NOT scoped through TenantScopedManager
    because queries are driven by (product, tenant) pairs, not
    the request-thread tenant context.
  - All writes go through ProductService, which wraps each
    mutation in transaction.atomic() and writes to AuditLog.
  - No raw SQL anywhere.
"""

import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from common.models.mixins import UUIDMixin, TimestampMixin, TenantIsolationMixin


# ─────────────────────────────────────────────
# Choices
# ─────────────────────────────────────────────

class ProductType(models.TextChoices):
    SECURITY       = 'SECURITY',       _('Security')
    BUSINESS       = 'BUSINESS',       _('Business')
    INFRASTRUCTURE = 'INFRASTRUCTURE', _('Infrastructure')
    ANALYTICS      = 'ANALYTICS',      _('Analytics')


class LifecycleStatus(models.TextChoices):
    DRAFT      = 'DRAFT',      _('Draft')
    REVIEW     = 'REVIEW',     _('Under Review')
    APPROVED   = 'APPROVED',   _('Approved')
    PUBLISHED  = 'PUBLISHED',  _('Published')
    SUSPENDED  = 'SUSPENDED',  _('Suspended')
    DEPRECATED = 'DEPRECATED', _('Deprecated')
    ARCHIVED   = 'ARCHIVED',   _('Archived')


class VersionStatus(models.TextChoices):
    DRAFT      = 'DRAFT',      _('Draft')
    REVIEW     = 'REVIEW',     _('Under Review')
    APPROVED   = 'APPROVED',   _('Approved')
    PUBLISHED  = 'PUBLISHED',  _('Published')
    DEPRECATED = 'DEPRECATED', _('Deprecated')
    YANKED     = 'YANKED',     _('Yanked')


class HealthStatus(models.TextChoices):
    HEALTHY  = 'HEALTHY',  _('Healthy')
    DEGRADED = 'DEGRADED', _('Degraded')
    CRITICAL = 'CRITICAL', _('Critical')
    UNKNOWN  = 'UNKNOWN',  _('Unknown')


# ─────────────────────────────────────────────
# Global models (SUPER_ADMIN managed)
# ─────────────────────────────────────────────

class ProductCategory(UUIDMixin, TimestampMixin):
    """Top-level grouping for products (e.g. Security, Business)."""
    name        = models.CharField(max_length=120, unique=True, verbose_name=_('Name'))
    slug        = models.SlugField(max_length=120, unique=True, verbose_name=_('Slug'))
    description = models.TextField(blank=True)
    icon        = models.CharField(max_length=50, blank=True, help_text='Lucide icon name')
    is_active   = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = 'kavan_product_categories'
        verbose_name = _('Product Category')
        verbose_name_plural = _('Product Categories')
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(UUIDMixin, TimestampMixin):
    """A product in the KAVAN platform registry."""
    name              = models.CharField(max_length=255, verbose_name=_('Name'))
    slug              = models.SlugField(max_length=255, unique=True, verbose_name=_('Slug'))
    short_description = models.CharField(max_length=512, blank=True)
    long_description  = models.TextField(blank=True)
    category          = models.ForeignKey(
        ProductCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='products', verbose_name=_('Category'),
    )
    product_type      = models.CharField(
        max_length=20, choices=ProductType.choices,
        default=ProductType.SECURITY, db_index=True,
    )
    publisher         = models.CharField(max_length=255, default='KAVAN Technologies')
    publisher_user    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='published_products', verbose_name=_('Publisher User')
    )
    icon_url          = models.URLField(blank=True, max_length=1024)
    banner_url        = models.URLField(blank=True, max_length=1024)
    is_active         = models.BooleanField(default=True, db_index=True)
    is_featured       = models.BooleanField(default=False)
    lifecycle_status  = models.CharField(
        max_length=15, choices=LifecycleStatus.choices,
        default=LifecycleStatus.DRAFT, db_index=True,
    )
    current_version   = models.ForeignKey(
        'ProductVersion', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', verbose_name=_('Current Version'),
    )

    class Meta:
        db_table = 'kavan_products'
        verbose_name = _('Product')
        ordering = ['name']
        indexes = [
            models.Index(fields=['product_type', 'lifecycle_status']),
        ]

    def __str__(self):
        return self.name


class ProductVersion(UUIDMixin, TimestampMixin):
    """A versioned release of a product."""
    product              = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='versions')
    version              = models.CharField(max_length=50, verbose_name=_('Version'))
    release_notes        = models.TextField(blank=True)
    min_agent_version    = models.CharField(max_length=50, blank=True, help_text='Minimum KAVAN Edge Agent version required')
    min_platform_version = models.CharField(max_length=50, default="6.0.0", help_text='Minimum KAVAN Platform version required')
    artifact_url         = models.URLField(blank=True, max_length=1024, help_text='Download / manifest URL')
    artifact_size_bytes  = models.BigIntegerField(default=0, help_text='Artifact size in bytes')
    checksum_sha256      = models.CharField(max_length=64, blank=True, help_text='SHA-256 checksum of the artifact')
    signature_sha256     = models.CharField(max_length=128, blank=True, help_text='Cryptographic signature of artifact')
    status               = models.CharField(
        max_length=12, choices=VersionStatus.choices,
        default=VersionStatus.DRAFT, db_index=True,
    )
    published_at         = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'kavan_product_versions'
        verbose_name = _('Product Version')
        unique_together = [('product', 'version')]
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.product.name} v{self.version} [{self.status}]'


class ProductDependency(UUIDMixin, TimestampMixin):
    """Directed dependency edge: product → depends_on."""
    product            = models.ForeignKey(Product, on_delete=models.CASCADE,
                                            related_name='dependencies')
    depends_on         = models.ForeignKey(Product, on_delete=models.CASCADE,
                                            related_name='required_by')
    version_constraint = models.CharField(max_length=100, blank=True,
                                           help_text='e.g. >=1.0.0  (free-text for now)')
    is_required        = models.BooleanField(default=True,
                                              help_text='True=hard dependency, False=optional')

    class Meta:
        db_table = 'kavan_product_dependencies'
        verbose_name = _('Product Dependency')
        unique_together = [('product', 'depends_on')]

    def __str__(self):
        req = 'required' if self.is_required else 'optional'
        return f'{self.product.name} → {self.depends_on.name} ({req})'


class ProductConfiguration(UUIDMixin, TimestampMixin):
    """JSON Schema + defaults for a product version's configuration."""
    product_version = models.OneToOneField(ProductVersion, on_delete=models.CASCADE,
                                            related_name='configuration')
    schema          = models.JSONField(default=dict,
                                       help_text='JSON Schema of allowed config keys/types')
    defaults        = models.JSONField(default=dict,
                                       help_text='Default values matching the schema')

    class Meta:
        db_table = 'kavan_product_configurations'
        verbose_name = _('Product Configuration')

    def __str__(self):
        return f'Config for {self.product_version}'


# ─────────────────────────────────────────────
# Tenant-scoped (explicit tenant FK)
# ─────────────────────────────────────────────

class TenantProductAssignment(UUIDMixin, TimestampMixin):
    """Records which product version a tenant has been given access to."""
    product          = models.ForeignKey(Product, on_delete=models.CASCADE,
                                          related_name='assignments')
    tenant           = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE,
                                          related_name='product_assignments')
    assigned_version = models.ForeignKey(ProductVersion, on_delete=models.SET_NULL,
                                          null=True, blank=True, related_name='assignments')
    assigned_by      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                          null=True, related_name='product_assignments_made')
    is_active        = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = 'kavan_tenant_product_assignments'
        verbose_name = _('Tenant Product Assignment')
        unique_together = [('product', 'tenant')]

    def __str__(self):
        return f'{self.tenant.name} → {self.product.name}'


class ProductHealth(UUIDMixin, TimestampMixin):
    """Per-tenant health snapshot for an installed product."""
    product         = models.ForeignKey(Product, on_delete=models.CASCADE,
                                         related_name='health_records')
    tenant          = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE,
                                         related_name='product_health_records')
    status          = models.CharField(max_length=10, choices=HealthStatus.choices,
                                        default=HealthStatus.UNKNOWN, db_index=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    details         = models.JSONField(default=dict, blank=True,
                                       help_text='Arbitrary health payload from agent')

    class Meta:
        db_table = 'kavan_product_health'
        verbose_name = _('Product Health')
        unique_together = [('product', 'tenant')]

    def __str__(self):
        return f'{self.product.name} @ {self.tenant.name}: {self.status}'


# ─────────────────────────────────────────────
# Phase 8 — Marketplace & Subscriptions Choices & Models
# ─────────────────────────────────────────────

class ProductPlanStatus(models.TextChoices):
    DRAFT    = 'DRAFT',    _('Draft')
    ACTIVE   = 'ACTIVE',   _('Active')
    ARCHIVED = 'ARCHIVED', _('Archived')


class BillingInterval(models.TextChoices):
    MONTHLY  = 'MONTHLY',  _('Monthly')
    YEARLY   = 'YEARLY',   _('Yearly')
    ONE_TIME = 'ONE_TIME', _('One Time')


class SubscriptionStatus(models.TextChoices):
    PENDING   = 'PENDING',   _('Pending')
    TRIALING  = 'TRIALING',  _('Trialing')
    ACTIVE    = 'ACTIVE',    _('Active')
    PAST_DUE  = 'PAST_DUE',  _('Past Due')
    PAUSED    = 'PAUSED',    _('Paused')
    CANCELED  = 'CANCELED',  _('Canceled')
    EXPIRED   = 'EXPIRED',   _('Expired')


class ProductPlan(UUIDMixin, TimestampMixin):
    """Commercial plans associated with a Product."""
    product          = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='plans')
    name             = models.CharField(max_length=120, verbose_name=_('Plan Name'))
    slug             = models.SlugField(max_length=120, verbose_name=_('Slug'))
    description      = models.TextField(blank=True)
    price            = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    currency         = models.CharField(max_length=3, default='USD')
    billing_interval = models.CharField(
        max_length=15, choices=BillingInterval.choices, default=BillingInterval.MONTHLY
    )
    trial_days       = models.IntegerField(default=0)
    status           = models.CharField(
        max_length=15, choices=ProductPlanStatus.choices, default=ProductPlanStatus.DRAFT, db_index=True
    )

    class Meta:
        db_table = 'kavan_product_plans'
        verbose_name = _('Product Plan')
        unique_together = [('product', 'slug')]
        ordering = ['price']

    def __str__(self):
        return f'{self.product.name} — {self.name} (${self.price}/{self.billing_interval})'


class Subscription(TenantIsolationMixin, UUIDMixin, TimestampMixin):
    """Entitlement billing contract scoping a Tenant's access to a ProductPlan."""
    plan                    = models.ForeignKey(ProductPlan, on_delete=models.PROTECT, related_name='subscriptions')
    status                  = models.CharField(
        max_length=15, choices=SubscriptionStatus.choices, default=SubscriptionStatus.PENDING, db_index=True
    )
    start_date              = models.DateTimeField(null=True, blank=True)
    end_date                = models.DateTimeField(null=True, blank=True)
    trial_start             = models.DateTimeField(null=True, blank=True)
    trial_end               = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end    = models.BooleanField(default=False)
    canceled_at             = models.DateTimeField(null=True, blank=True)
    billing_customer_id     = models.CharField(max_length=255, blank=True)
    billing_subscription_id = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'kavan_subscriptions'
        verbose_name = _('Subscription')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.tenant.name} — {self.plan.product.name} ({self.status})'


class ProductLicense(TenantIsolationMixin, UUIDMixin, TimestampMixin):
    """Zero-trust tenant scoped cryptographically trackable entitlement access record."""
    product      = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='licenses')
    plan         = models.ForeignKey(ProductPlan, on_delete=models.CASCADE, related_name='licenses')
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='licenses')
    license_key  = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    is_active    = models.BooleanField(default=True, db_index=True)
    expires_at   = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'kavan_product_licenses'
        verbose_name = _('Product License')

    def __str__(self):
        return f'{self.tenant.name} — {self.product.name} (Key: {self.license_key})'

