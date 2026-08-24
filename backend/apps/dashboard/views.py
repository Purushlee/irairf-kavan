"""
KAVAN v6.0 — Dashboard Stats API
============================================================
Returns real aggregated data from DB — never hardcoded values.
"""

from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.models import User
from apps.audit.models import AuditEvent
from common.tenant.permissions import IsSecurityAnalystOrAbove


class DashboardStatsView(APIView):
    permission_classes = [IsSecurityAnalystOrAbove]

    def get(self, request):
        user = request.user
        is_super = getattr(user, 'role', None) == 'SUPER_ADMIN'
        tenant_id = getattr(user, 'tenant_id', None)

        # Tenant count — SUPER_ADMIN sees all
        try:
            from apps.tenants.models import Tenant
            total_tenants = Tenant.objects.count() if is_super else 1
            active_tenants = Tenant.objects.filter(status='ACTIVE').count() if is_super else (
                1 if Tenant.objects.filter(id=tenant_id, status='ACTIVE').exists() else 0
            )
        except Exception:
            total_tenants = active_tenants = 0

        # User count (tenant-scoped)
        try:
            user_qs = User.objects.all() if is_super else User.objects.filter(tenant_id=tenant_id)
            active_users  = user_qs.filter(status='ACTIVE').count()
            total_users   = user_qs.count()
        except Exception:
            active_users = total_users = 0

        # Device count
        try:
            from apps.devices.models import Device
            device_qs = Device.objects.all() if is_super else Device.objects.filter(tenant_id=tenant_id)
            online_devices = device_qs.filter(status='ONLINE').count()
            total_devices  = device_qs.count()
        except Exception:
            online_devices = total_devices = 0

        # Security events
        try:
            from apps.security_events.models import SecurityEvent
            event_qs = SecurityEvent.objects.all() if is_super else SecurityEvent.objects.filter(tenant_id=tenant_id)
            security_alerts = event_qs.filter(is_resolved=False).count()
            threat_breakdown = {
                'critical': event_qs.filter(severity='CRITICAL', is_resolved=False).count(),
                'high':     event_qs.filter(severity='HIGH', is_resolved=False).count(),
                'medium':   event_qs.filter(severity='MEDIUM', is_resolved=False).count(),
                'low':      event_qs.filter(severity='LOW', is_resolved=False).count(),
            }
        except Exception:
            security_alerts = 0
            threat_breakdown = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}

        # Critical incidents
        try:
            from apps.incidents.models import Incident
            incident_qs = Incident.objects.all() if is_super else Incident.objects.filter(tenant_id=tenant_id)
            critical_incidents = incident_qs.filter(severity='CRITICAL', status__in=['OPEN', 'IN_PROGRESS']).count()
        except Exception:
            critical_incidents = 0

        return Response({
            'total_tenants':      total_tenants,
            'active_tenants':     active_tenants,
            'total_users':        total_users,
            'active_users':       active_users,
            'online_devices':     online_devices,
            'total_devices':      total_devices,
            'security_alerts':    security_alerts,
            'critical_incidents': critical_incidents,
            'threat_breakdown':   threat_breakdown,
        })


class DashboardActivityView(APIView):
    """Recent audit events for the dashboard feed."""
    permission_classes = [IsSecurityAnalystOrAbove]

    def get(self, request):
        user = request.user
        is_super = getattr(user, 'role', None) == 'SUPER_ADMIN'
        tenant_id = getattr(user, 'tenant_id', None)

        qs = AuditEvent.objects.all()
        if not is_super and tenant_id:
            qs = qs.filter(tenant_id=tenant_id)

        events = qs.order_by('-created_at')[:20]
        data = [
            {
                'id':         str(e.id),
                'event_type': e.event_type,
                'user_email': e.user_email,
                'ip_address': e.ip_address,
                'success':    e.success,
                'created_at': e.created_at.isoformat(),
            }
            for e in events
        ]
        return Response({'results': data})
