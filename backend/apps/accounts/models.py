"""
KAVAN v6.0 — Accounts Models
============================================================
UserProfile: extended profile info per user.
UserSession: tracks active sessions (enables Force Logout).
"""

import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

from common.models.mixins import TimestampMixin, UUIDMixin


class UserProfile(UUIDMixin, TimestampMixin):
    """Extended profile information for a KAVAN user."""
    user         = models.OneToOneField('authentication.User', on_delete=models.CASCADE, related_name='profile')
    display_name = models.CharField(max_length=100, blank=True)
    avatar_url   = models.URLField(blank=True)
    phone        = models.CharField(max_length=30, blank=True)
    department   = models.CharField(max_length=100, blank=True)
    job_title    = models.CharField(max_length=100, blank=True)
    timezone     = models.CharField(max_length=60, default='UTC')
    bio          = models.TextField(blank=True)
    mfa_enabled  = models.BooleanField(default=False)
    totp_secret  = models.TextField(blank=True, null=True)
    mfa_backup_codes = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = 'kavan_user_profiles'
        verbose_name = _('User Profile')

    def __str__(self):
        return f'Profile({self.user.email})'


class UserSession(UUIDMixin, TimestampMixin):
    """
    Active user session record.
    Enables: view all sessions, revoke specific session, force logout.
    """
    user        = models.ForeignKey('authentication.User', on_delete=models.CASCADE, related_name='sessions')
    session_key = models.CharField(max_length=128, unique=True, db_index=True)
    ip_address  = models.GenericIPAddressField(null=True, blank=True)
    user_agent  = models.TextField(blank=True)
    last_active = models.DateTimeField(auto_now=True)
    is_active   = models.BooleanField(default=True, db_index=True)
    tenant_id   = models.UUIDField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = 'kavan_user_sessions'
        verbose_name = _('User Session')
        ordering = ['-last_active']

    def __str__(self):
        return f'Session({self.user.email}, active={self.is_active})'
