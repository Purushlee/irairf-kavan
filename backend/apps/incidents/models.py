"""KAVAN v6.0 — Incident Management Models"""

import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from common.models.mixins import TimestampMixin, UUIDMixin
from apps.security_events.models import Severity


class IncidentStatus(models.TextChoices):
    OPEN        = 'OPEN',        _('Open')
    IN_PROGRESS = 'IN_PROGRESS', _('In Progress')
    RESOLVED    = 'RESOLVED',    _('Resolved')
    CLOSED      = 'CLOSED',      _('Closed')


class Incident(UUIDMixin, TimestampMixin):
    """A security incident aggregating one or more security events."""
    tenant      = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='incidents')
    title       = models.CharField(max_length=255)
    description = models.TextField()
    severity    = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MEDIUM, db_index=True)
    status      = models.CharField(max_length=20, choices=IncidentStatus.choices, default=IncidentStatus.OPEN, db_index=True)
    assigned_to = models.ForeignKey('authentication.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_incidents')
    resolved_at = models.DateTimeField(null=True, blank=True)
    events      = models.ManyToManyField('security_events.SecurityEvent', blank=True, related_name='incidents')

    class Meta:
        db_table = 'kavan_incidents'
        verbose_name = _('Incident')
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.severity}] {self.title} ({self.status})'


class IncidentNote(UUIDMixin, TimestampMixin):
    """Analyst notes on an incident."""
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='notes')
    author   = models.ForeignKey('authentication.User', on_delete=models.SET_NULL, null=True)
    content  = models.TextField()

    class Meta:
        db_table = 'kavan_incident_notes'
        verbose_name = _('Incident Note')
        ordering = ['created_at']
