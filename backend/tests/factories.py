from apps.tenants.models import Tenant
from apps.authentication.models import User
from apps.accounts.models import UserProfile
from apps.devices.models import Device
from apps.security_events.models import SecurityEvent
from apps.incidents.models import Incident
from apps.policies.models import Policy
import uuid

def create_tenant(name, slug, plan='FREE'):
    tenant = Tenant.objects.create(name=name, slug=slug, plan=plan, status='ACTIVE')
    from apps.tenants.models import TenantSettings
    TenantSettings.objects.get_or_create(tenant=tenant)
    return tenant

def create_user(tenant, email, role, password='password123'):
    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=email.split('@')[0],
        role=role,
    )
    user.tenant_id = tenant.id
    user.status = 'ACTIVE'
    user.save(update_fields=['tenant_id', 'status'])
    UserProfile.objects.get_or_create(user=user)
    return user

def create_super_admin(email, password='password123'):
    user = User.objects.create_superuser(
        email=email,
        password=password,
        first_name='Super',
        last_name='Admin',
    )
    user.role = 'SUPER_ADMIN'
    user.status = 'ACTIVE'
    user.save(update_fields=['role', 'status'])
    UserProfile.objects.get_or_create(user=user)
    return user

def create_device(tenant, hostname, os_name='Windows', ip_address='192.168.1.1'):
    return Device.objects.create(
        tenant=tenant,
        device_id=str(uuid.uuid4()),
        hostname=hostname,
        os=os_name,
        ip_address=ip_address,
        status='ONLINE'
    )

def create_security_event(tenant, event_type, severity='HIGH'):
    return SecurityEvent.objects.create(
        tenant=tenant,
        event_type=event_type,
        severity=severity,
        description=f"Test event {event_type}"
    )

def create_incident(tenant, title, severity='HIGH'):
    return Incident.objects.create(
        tenant=tenant,
        title=title,
        severity=severity,
        status='OPEN',
        description=f"Test incident {title}"
    )

def create_policy(tenant, name, policy_type='ACCESS'):
    return Policy.objects.create(
        tenant=tenant,
        name=name,
        policy_type=policy_type,
        conditions={"time": "any"},
        is_active=True
    )
