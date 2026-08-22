"""
KAVAN v6.0 — Tenant Models
============================================================
Core multi-tenancy models: Tenant, TenantDomain, TenantSettings,
TenantMembership, TenantSubscription, TenantLifecycleEvent.
"""

import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from common.models.mixins import TimestampMixin, UUIDMixin, AuditMixin


class TenantStatus(models.TextChoices):
    TRIAL     = 'TRIAL',     _('Trial')
    ACTIVE    = 'ACTIVE',    _('Active')
    SUSPENDED = 'SUSPENDED', _('Suspended')
    DELETED   = 'DELETED',   _('Deleted')


class TenantPlan(models.TextChoices):
    FREE       = 'FREE',       _('Free')
    STARTER    = 'STARTER',    _('Starter')
    PRO        = 'PRO',        _('Professional')
    ENTERPRISE = 'ENTERPRISE', _('Enterprise')


class Tenant(UUIDMixin, TimestampMixin, AuditMixin):
    """
    Top-level organizational unit of the KAVAN platform.
    Every user, device, event, and policy is scoped to a Tenant.
    """
    name     = models.CharField(max_length=255, verbose_name=_('Name'))
    slug     = models.SlugField(max_length=100, unique=True, verbose_name=_('Slug'))
    plan     = models.CharField(max_length=20, choices=TenantPlan.choices, default=TenantPlan.FREE)
    status   = models.CharField(max_length=20, choices=TenantStatus.choices, default=TenantStatus.TRIAL, db_index=True)
    max_users = models.PositiveIntegerField(default=10, verbose_name=_('Max Users'))
    logo_url  = models.URLField(blank=True, verbose_name=_('Logo URL'))
    description = models.TextField(blank=True)

    class Meta:
        db_table = 'kavan_tenants'
        verbose_name = _('Tenant')
        verbose_name_plural = _('Tenants')
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.status})'

    @property
    def is_active(self):
        return self.status == TenantStatus.ACTIVE


class TenantDomain(UUIDMixin, TimestampMixin):
    """Custom domains belonging to a Tenant."""
    tenant     = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='domains')
    domain     = models.CharField(max_length=255, unique=True, verbose_name=_('Domain'))
    is_primary = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    class Meta:
        db_table = 'kavan_tenant_domains'
        verbose_name = _('Tenant Domain')

    def __str__(self):
        return self.domain


class TenantSettings(TimestampMixin):
    """Security and configuration settings scoped to a Tenant."""
    tenant              = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name='settings', primary_key=True)
    mfa_required        = models.BooleanField(default=False)
    session_timeout_sec = models.PositiveIntegerField(default=3600)
    max_sessions        = models.PositiveSmallIntegerField(default=5)
    allowed_ip_ranges   = models.JSONField(default=list, blank=True)
    sso_enabled         = models.BooleanField(default=False)
    password_min_length = models.PositiveSmallIntegerField(default=8)
    password_expiry_days = models.PositiveSmallIntegerField(default=0, help_text='0 = never expires')
    require_device_trust = models.BooleanField(default=False)

    class Meta:
        db_table = 'kavan_tenant_settings'
        verbose_name = _('Tenant Settings')

    def __str__(self):
        return f'Settings for {self.tenant.name}'


class TenantMembership(UUIDMixin, TimestampMixin):
    """User membership within a Tenant, with a role per tenant."""
    user      = models.ForeignKey('authentication.User', on_delete=models.CASCADE, related_name='memberships')
    tenant    = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='memberships')
    role      = models.CharField(max_length=30, db_index=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'kavan_tenant_memberships'
        unique_together = [('user', 'tenant')]
        verbose_name = _('Tenant Membership')

    def __str__(self):
        return f'{self.user.email} @ {self.tenant.name} [{self.role}]'


class TenantSubscription(TimestampMixin):
    """Subscription/billing record for a Tenant."""
    tenant      = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name='subscription', primary_key=True)
    plan        = models.CharField(max_length=20, choices=TenantPlan.choices, default=TenantPlan.FREE)
    starts_at   = models.DateTimeField(auto_now_add=True)
    expires_at  = models.DateTimeField(null=True, blank=True)
    is_active   = models.BooleanField(default=True)
    max_users   = models.PositiveIntegerField(default=10)

    class Meta:
        db_table = 'kavan_tenant_subscriptions'
        verbose_name = _('Tenant Subscription')

    def __str__(self):
        return f'{self.tenant.name} — {self.plan}'


class TenantLifecycleEvent(TimestampMixin):
    """Immutable log of tenant state transitions."""
    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant     = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='lifecycle_events')
    event_type = models.CharField(max_length=50, db_index=True)  # CREATED, ACTIVATED, SUSPENDED, DELETED
    actor      = models.ForeignKey('authentication.User', on_delete=models.SET_NULL, null=True)
    reason     = models.TextField(blank=True)
    metadata   = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'kavan_tenant_lifecycle_events'
        ordering = ['-created_at']
        verbose_name = _('Tenant Lifecycle Event')

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise PermissionError('TenantLifecycleEvent is immutable.')
        super().save(*args, **kwargs)
