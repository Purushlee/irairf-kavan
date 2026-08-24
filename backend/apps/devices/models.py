"""
KAVAN v6.0 — Device Management Models
============================================================
Tracks devices registered to tenants.
Future: KAVAN Edge Agent telemetry integration.
"""

import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from common.models.mixins import TimestampMixin, UUIDMixin, TenantIsolationMixin


class DeviceStatus(models.TextChoices):
    ONLINE       = 'ONLINE',       _('Online')
    OFFLINE      = 'OFFLINE',      _('Offline')
    UNRESPONSIVE = 'UNRESPONSIVE', _('Unresponsive')
    BLOCKED      = 'BLOCKED',      _('Blocked')
    PENDING      = 'PENDING',      _('Pending Approval')


class EnrollmentStatus(models.TextChoices):
    PENDING  = 'PENDING',  _('Pending')
    ENROLLED = 'ENROLLED', _('Enrolled')
    REVOKED  = 'REVOKED',  _('Revoked')


class OperationalStatus(models.TextChoices):
    OFFLINE  = 'OFFLINE',  _('Offline')
    ONLINE   = 'ONLINE',   _('Online')
    DEGRADED = 'DEGRADED', _('Degraded')
    BLOCKED  = 'BLOCKED',  _('Blocked')


class Device(TenantIsolationMixin, UUIDMixin, TimestampMixin):
    """A registered device under a tenant."""
    device_id          = models.CharField(max_length=255, unique=True, db_index=True, verbose_name=_('Device Fingerprint'))
    hostname           = models.CharField(max_length=255, verbose_name=_('Hostname'))
    os                 = models.CharField(max_length=100, blank=True, verbose_name=_('Operating System'))
    agent_version      = models.CharField(max_length=50, blank=True, verbose_name=_('Agent Version'))
    ip_address         = models.GenericIPAddressField(null=True, blank=True)
    last_seen          = models.DateTimeField(null=True, blank=True, db_index=True)
    status             = models.CharField(max_length=20, choices=DeviceStatus.choices, default=DeviceStatus.PENDING, db_index=True)
    
    # Separated States (Phase 6)
    enrollment_status  = models.CharField(max_length=20, choices=EnrollmentStatus.choices, default=EnrollmentStatus.PENDING, db_index=True)
    operational_status = models.CharField(max_length=20, choices=OperationalStatus.choices, default=OperationalStatus.OFFLINE, db_index=True)
    fingerprint_hash   = models.CharField(max_length=64, blank=True, null=True, db_index=True)

    risk_score    = models.PositiveSmallIntegerField(default=0, help_text='0–100 risk score. 0=safe, 100=critical.')
    registered_by = models.ForeignKey('authentication.User', on_delete=models.SET_NULL, null=True)
    is_trusted    = models.BooleanField(default=False)
    metadata      = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'kavan_devices'
        verbose_name = _('Device')
        ordering = ['-last_seen']

    def __str__(self):
        return f'{self.hostname} ({self.operational_status})'

    @property
    def risk_level(self):
        if self.risk_score >= 81:
            return 'CRITICAL'
        elif self.risk_score >= 61:
            return 'HIGH'
        elif self.risk_score >= 31:
            return 'MEDIUM'
        return 'LOW'


class DeviceEnrollmentToken(UUIDMixin, TimestampMixin):
    device      = models.OneToOneField(Device, on_delete=models.CASCADE, related_name='enrollment_token')
    token_hash  = models.CharField(max_length=64, db_index=True)
    expires_at  = models.DateTimeField(db_index=True)
    is_used     = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = 'kavan_device_enrollment_tokens'
        verbose_name = _('Device Enrollment Token')


class AgentIdentity(UUIDMixin, TimestampMixin):
    device          = models.OneToOneField(Device, on_delete=models.CASCADE, related_name='agent_identity')
    credential_hash = models.CharField(max_length=64, db_index=True)
    issued_at       = models.DateTimeField(auto_now_add=True)
    expires_at      = models.DateTimeField(null=True, blank=True)
    status          = models.CharField(max_length=20, choices=[('ACTIVE', 'Active'), ('REVOKED', 'Revoked'), ('EXPIRED', 'Expired')], default='ACTIVE', db_index=True)

    class Meta:
        db_table = 'kavan_agent_identities'
        verbose_name = _('Agent Identity')


class AgentHeartbeat(TimestampMixin):
    """Periodic heartbeat from the KAVAN Edge Agent."""
    id            = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device        = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='heartbeats')
    ip_address    = models.GenericIPAddressField(null=True, blank=True)
    agent_version = models.CharField(max_length=50, blank=True)
    cpu_usage     = models.FloatField(null=True, blank=True)
    memory_usage  = models.FloatField(null=True, blank=True)
    disk_usage    = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'kavan_agent_heartbeats'
        verbose_name = _('Agent Heartbeat')
        ordering = ['-created_at']


class DeviceTelemetry(TimestampMixin):
    """Raw telemetry from KAVAN Edge Agent — flexible schema."""
    id      = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device  = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='telemetry')
    payload = models.JSONField(default=dict)

    class Meta:
        db_table = 'kavan_device_telemetry'
        verbose_name = _('Device Telemetry')


class DeviceSession(UUIDMixin, TimestampMixin):
    """Maps a user login session to a device."""
    device     = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='device_sessions')
    user       = models.ForeignKey('authentication.User', on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at   = models.DateTimeField(null=True, blank=True)
    is_active  = models.BooleanField(default=True)

    class Meta:
        db_table = 'kavan_device_sessions'
        verbose_name = _('Device Session')
