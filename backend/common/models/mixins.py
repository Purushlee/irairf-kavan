"""
KAVAN v6.0 — Model Mixins
============================================================
Reusable model mixins following the Single Responsibility principle.
Compose mixins to add specific functionality to any model.
"""

import uuid

from django.db import models


class UUIDMixin(models.Model):
    """Adds a UUID4 primary key field."""
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name='ID',
        help_text='Unique identifier (UUID4)',
    )

    class Meta:
        abstract = True


class TimestampMixin(models.Model):
    """Adds auto-managed created_at and updated_at timestamps."""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Created At')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated At')

    class Meta:
        abstract = True


class SoftDeleteMixin(models.Model):
    """Adds is_active flag for soft delete."""
    is_active = models.BooleanField(
        default=True, db_index=True, verbose_name='Is Active',
        help_text='False means this record has been soft-deleted.',
    )

    class Meta:
        abstract = True


class ActiveManager(models.Manager):
    """Returns only active (non-soft-deleted) records."""
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)


class AuditMixin(models.Model):
    """Adds created_by and updated_by fields."""
    created_by = models.UUIDField(null=True, blank=True, verbose_name='Created By')
    updated_by = models.UUIDField(null=True, blank=True, verbose_name='Updated By')

    class Meta:
        abstract = True


class TenantMixin(models.Model):
    """Legacy placeholder — use TenantIsolationMixin for new models."""
    tenant_id = models.UUIDField(
        null=True, blank=True, db_index=True, verbose_name='Tenant ID',
    )

    class Meta:
        abstract = True


from common.tenant.managers import TenantScopedManager

class TenantIsolationMixin(models.Model):
    """
    Full multi-tenant isolation mixin for KAVAN Platform models.

    Adds a FK to Tenant and uses TenantScopedManager as default manager
    so all queries are automatically filtered by the current tenant.

    Usage:
        class MyModel(TenantIsolationMixin, UUIDMixin, TimestampMixin):
            ...
    """
    tenant = models.ForeignKey(
        'tenants.Tenant',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_index=True,
        related_name='+',
        verbose_name='Tenant',
        help_text='The tenant this record belongs to. Never null.',
    )

    objects = TenantScopedManager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        from common.tenant.context import get_current_tenant
        if self._state.adding:
            tenant = get_current_tenant()
            if tenant:
                self.tenant = tenant
        else:
            # Enforce tenant immutability on update
            original = type(self).objects.unscoped().filter(pk=self.pk).first()
            if original and original.tenant_id != self.tenant_id:
                from rest_framework.exceptions import ValidationError
                raise ValidationError("Tenant ownership is immutable after creation.")
        super().save(*args, **kwargs)
