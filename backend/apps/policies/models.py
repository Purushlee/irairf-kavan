"""KAVAN v6.0 — Zero Trust Policy Models"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from common.models.mixins import TimestampMixin, UUIDMixin


class PolicyType(models.TextChoices):
    ACCESS      = 'ACCESS',      _('Access Policy')
    SESSION     = 'SESSION',     _('Session Policy')
    MFA         = 'MFA',         _('MFA Policy')
    IP_ALLOWLIST = 'IP_ALLOWLIST', _('IP Allowlist Policy')
    DEVICE_TRUST = 'DEVICE_TRUST', _('Device Trust Policy')
    RATE_LIMIT  = 'RATE_LIMIT',  _('Rate Limit Policy')


class Policy(UUIDMixin, TimestampMixin):
    """
    Zero Trust policy defining access conditions and actions.
    Example: Require MFA + Trusted Device for SECURITY_ANALYST role.
    """
    tenant      = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='policies')
    name        = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    policy_type = models.CharField(max_length=20, choices=PolicyType.choices, db_index=True)
    conditions  = models.JSONField(default=dict, help_text='JSON rule conditions e.g. {"mfa_required": true}')
    actions     = models.JSONField(default=dict, help_text='JSON actions e.g. {"block": true, "alert": true}')
    priority    = models.PositiveSmallIntegerField(default=0, help_text='Higher = evaluated first')
    is_active   = models.BooleanField(default=True, db_index=True)
    applies_to_roles = models.JSONField(default=list, help_text='List of roles this policy applies to')

    class Meta:
        db_table = 'kavan_policies'
        verbose_name = _('Policy')
        ordering = ['-priority', 'name']

    def __str__(self):
        return f'{self.name} [{self.policy_type}] (active={self.is_active})'
