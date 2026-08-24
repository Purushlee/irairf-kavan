import datetime
import hashlib
import secrets
import time

from django.db import transaction
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.throttling import SimpleRateThrottle

from config.feature_flags import ENABLE_RATE_LIMIT
from common.tenant.permissions import IsTenantAdmin, IsDeveloperOrAbove
from apps.audit.models import AuditEvent, AuditEventType
from .models import Device, DeviceEnrollmentToken, AgentIdentity, EnrollmentStatus, OperationalStatus, AgentHeartbeat, DeviceTelemetry
from .serializers import DeviceDetailSerializer, DeviceListSerializer, DeviceRegisterSerializer, HeartbeatSerializer
from .authentication import AgentAuthentication, IsAgentAuthenticated


class EnrollAnonRateThrottle(SimpleRateThrottle):
    """Throttle anonymous agent enrollment requests to prevent token brute force."""
    scope = 'enroll'
    rate = '5/min'

    def allow_request(self, request, view) -> bool:
        if not ENABLE_RATE_LIMIT:
            return True
        return super().allow_request(request, view)


def get_json_depth(data):
    """Helper to calculate JSON structure depth."""
    if isinstance(data, dict):
        if not data:
            return 1
        return 1 + max(get_json_depth(v) for v in data.values())
    elif isinstance(data, list):
        if not data:
            return 1
        return 1 + max(get_json_depth(v) for v in data)
    return 1


class DeviceViewSet(ModelViewSet):
    def get_permissions(self):
        if self.action == 'enroll':
            return [AllowAny()]
        elif self.action in ('heartbeat', 'telemetry'):
            return [IsAgentAuthenticated()]
        elif self.action in ('list', 'retrieve'):
            return [IsDeveloperOrAbove()]
        return [IsTenantAdmin()]

    def get_queryset(self):
        # Isolation boundary for lists
        user = self.request.user
        if getattr(user, 'role', None) == 'SUPER_ADMIN':
            return Device.objects.all()
        return Device.objects.filter(tenant_id=user.tenant_id)

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return DeviceDetailSerializer
        elif self.action == 'create':
            return DeviceRegisterSerializer
        return DeviceListSerializer

    def perform_create(self, serializer):
        import uuid
        device_id = str(uuid.uuid4())

        raw_token = f"KAVAN-{secrets.token_urlsafe(18)}"
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        expires_at = timezone.now() + datetime.timedelta(minutes=10)

        with transaction.atomic():
            device = serializer.save(
                device_id=device_id,
                status='PENDING',
                enrollment_status=EnrollmentStatus.PENDING,
                operational_status=OperationalStatus.OFFLINE,
                registered_by=self.request.user,
                tenant_id=self.request.user.tenant_id
            )

            DeviceEnrollmentToken.objects.create(
                device=device,
                token_hash=token_hash,
                expires_at=expires_at,
                is_used=False
            )

            serializer.context['enrollment_token'] = raw_token

            # Log audit event
            AuditEvent.objects.create(
                user=self.request.user,
                user_email=self.request.user.email,
                event_type=AuditEventType.DEVICE_REGISTERED,
                success=True,
                metadata={
                    "device_id": str(device.id),
                    "hostname": device.hostname,
                    "tenant_id": str(device.tenant_id)
                }
            )

    @action(detail=False, methods=['post'], permission_classes=[AllowAny], throttle_classes=[EnrollAnonRateThrottle])
    def enroll(self, request):
        """
        Secure, rate-limited endpoint for Edge Agents to redeem one-time enrollment tokens.
        """
        # 1. Size limit check (max 10KB)
        if len(request.body) > 10 * 1024:
            return Response({"error": "Payload too large."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

        raw_token = request.data.get('enrollment_token')
        device_fingerprint = request.data.get('device_fingerprint')

        if not raw_token or not device_fingerprint:
            return Response({"error": "enrollment_token and device_fingerprint are required."}, status=status.HTTP_400_BAD_REQUEST)

        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        with transaction.atomic():
            # select_for_update to handle race conditions
            try:
                token_record = DeviceEnrollmentToken.objects.select_for_update().select_related('device').get(
                    token_hash=token_hash
                )
            except DeviceEnrollmentToken.DoesNotExist:
                # Audit event for failure
                AuditEvent.objects.create(
                    event_type=AuditEventType.DEVICE_ENROLLMENT_FAILED,
                    success=False,
                    metadata={"reason": "Invalid enrollment token"}
                )
                return Response({"error": "Invalid enrollment token."}, status=status.HTTP_400_BAD_REQUEST)

            # Check expired/used status
            if token_record.is_used:
                AuditEvent.objects.create(
                    event_type=AuditEventType.DEVICE_ENROLLMENT_FAILED,
                    success=False,
                    metadata={"reason": "Token already used", "device_id": str(token_record.device.id)}
                )
                return Response({"error": "Token has already been used."}, status=status.HTTP_400_BAD_REQUEST)

            if timezone.now() > token_record.expires_at:
                AuditEvent.objects.create(
                    event_type=AuditEventType.DEVICE_ENROLLMENT_FAILED,
                    success=False,
                    metadata={"reason": "Token expired", "device_id": str(token_record.device.id)}
                )
                return Response({"error": "Token has expired."}, status=status.HTTP_400_BAD_REQUEST)

            device = token_record.device

            if device.operational_status == OperationalStatus.BLOCKED:
                return Response({"error": "Device is blocked."}, status=status.HTTP_400_BAD_REQUEST)

            # Record enrollment started audit
            AuditEvent.objects.create(
                event_type=AuditEventType.DEVICE_ENROLLMENT_STARTED,
                success=True,
                metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
            )

            # Process enrollment
            token_record.is_used = True
            token_record.save()

            device.fingerprint_hash = hashlib.sha256(device_fingerprint.encode()).hexdigest()
            device.enrollment_status = EnrollmentStatus.ENROLLED
            device.operational_status = OperationalStatus.OFFLINE
            device.status = 'OFFLINE'
            device.save()

            # Create Agent Identity
            raw_credential = f"AGENT-{secrets.token_urlsafe(32)}"
            credential_hash = hashlib.sha256(raw_credential.encode()).hexdigest()

            identity, created = AgentIdentity.objects.get_or_create(device=device)
            identity.credential_hash = credential_hash
            identity.status = 'ACTIVE'
            identity.save()

            # Log successful enrollment and credential issuance
            AuditEvent.objects.create(
                event_type=AuditEventType.DEVICE_ENROLLED,
                success=True,
                metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
            )
            AuditEvent.objects.create(
                event_type=AuditEventType.AGENT_CREDENTIAL_ISSUED,
                success=True,
                metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
            )

            return Response({
                "device_id": device.device_id,
                "agent_credential": raw_credential
            }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], authentication_classes=[AgentAuthentication], permission_classes=[IsAgentAuthenticated])
    def heartbeat(self, request):
        """
        Secure endpoint for Edge Agents to report heartbeats.
        Resolves device strictly from authentication.
        """
        device = request.user.device

        # Anti-Replay Verification (drift window check + nonce caching)
        timestamp = request.data.get('timestamp')
        nonce = request.data.get('nonce')

        if not isinstance(timestamp, int) or abs(int(time.time()) - timestamp) > 300:
            return Response({"error": "Request timestamp is outside allowed drift window."}, status=status.HTTP_400_BAD_REQUEST)

        if not nonce or not isinstance(nonce, str):
            return Response({"error": "Valid nonce is required."}, status=status.HTTP_400_BAD_REQUEST)

        cache_key = f"nonce:{device.device_id}:{nonce}"
        if cache.get(cache_key):
            return Response({"error": "Replay attack detected. Nonce already consumed."}, status=status.HTTP_400_BAD_REQUEST)

        # Cache nonce with 5-minute timeout
        cache.set(cache_key, True, timeout=300)

        # Log heartbeat details
        serializer = HeartbeatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(device=device)

        device.last_seen = timezone.now()
        device.agent_version = request.data.get('agent_version', device.agent_version)

        # Health Utilization Alerts
        cpu = request.data.get('cpu_usage')
        memory = request.data.get('memory_usage')
        disk = request.data.get('disk_usage')

        if (cpu and cpu > 90) or (memory and memory > 90) or (disk and disk > 90):
            device.operational_status = OperationalStatus.DEGRADED
        else:
            device.operational_status = OperationalStatus.ONLINE

        device.status = device.operational_status
        device.save(update_fields=['last_seen', 'status', 'operational_status', 'agent_version'])

        return Response({'status': 'ok'})

    @action(detail=False, methods=['post'], authentication_classes=[AgentAuthentication], permission_classes=[IsAgentAuthenticated])
    def telemetry(self, request):
        """
        Secure endpoint for Edge Agents to report telemetry.
        """
        # Payload size limits (max 50KB)
        if len(request.body) > 50 * 1024:
            return Response({"error": "Telemetry payload exceeds size limit."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

        # Depth Limit (max 3 levels)
        if get_json_depth(request.data) > 3:
            return Response({"error": "Telemetry JSON nesting depth exceeds limit."}, status=status.HTTP_400_BAD_REQUEST)

        device = request.user.device

        # Create Telemetry
        DeviceTelemetry.objects.create(
            device=device,
            payload=request.data
        )

        # Basic Security Event Detection Rules
        processes = request.data.get('processes', [])
        suspicious_processes = ['mimikatz.exe', 'psexec.exe']
        matched_processes = [p for p in processes if p.lower() in suspicious_processes]

        if matched_processes:
            from apps.security_events.models import SecurityEvent, Severity
            SecurityEvent.objects.create(
                event_type='SUSPICIOUS_PROCESS_DETECTED',
                severity=Severity.HIGH,
                device=device,
                tenant_id=device.tenant_id,
                description=f"Suspicious process execution matched: {', '.join(matched_processes)}",
                raw_data={"matched": matched_processes, "telemetry": request.data}
            )

        return Response({'status': 'telemetry_processed'})

    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):
        device = self.get_object()
        device.operational_status = OperationalStatus.BLOCKED
        device.status = 'BLOCKED'
        device.save(update_fields=['status', 'operational_status'])

        # Log audit event
        AuditEvent.objects.create(
            user=request.user,
            user_email=request.user.email,
            event_type=AuditEventType.DEVICE_BLOCKED,
            success=True,
            metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
        )

        return Response({'status': 'blocked'})

    @action(detail=True, methods=['post'])
    def unblock(self, request, pk=None):
        device = self.get_object()
        device.operational_status = OperationalStatus.OFFLINE
        device.status = 'OFFLINE'
        device.save(update_fields=['status', 'operational_status'])

        # Log audit event
        AuditEvent.objects.create(
            user=request.user,
            user_email=request.user.email,
            event_type=AuditEventType.DEVICE_UNBLOCKED,
            success=True,
            metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
        )

        return Response({'status': 'unblocked'})

    @action(detail=True, methods=['post'])
    def revoke(self, request, pk=None):
        """
        Permanently revoke device credentials and enrollment.
        """
        device = self.get_object()
        with transaction.atomic():
            device.enrollment_status = EnrollmentStatus.REVOKED
            device.operational_status = OperationalStatus.OFFLINE
            device.status = 'REVOKED'
            device.save(update_fields=['status', 'enrollment_status', 'operational_status'])

            AgentIdentity.objects.filter(device=device, status='ACTIVE').update(status='REVOKED')

            # Log audit events
            AuditEvent.objects.create(
                user=request.user,
                user_email=request.user.email,
                event_type=AuditEventType.DEVICE_REVOKED,
                success=True,
                metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
            )
            AuditEvent.objects.create(
                user=request.user,
                user_email=request.user.email,
                event_type=AuditEventType.AGENT_CREDENTIAL_REVOKED,
                success=True,
                metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
            )

        return Response({'status': 'revoked'})

    @action(detail=True, methods=['post'])
    def rotate_credential(self, request, pk=None):
        """
        Rotate active credential for Edge Agent.
        """
        device = self.get_object()
        if device.enrollment_status != EnrollmentStatus.ENROLLED:
            return Response({"error": "Device is not enrolled."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            raw_credential = f"AGENT-{secrets.token_urlsafe(32)}"
            credential_hash = hashlib.sha256(raw_credential.encode()).hexdigest()

            identity, created = AgentIdentity.objects.get_or_create(device=device)
            identity.credential_hash = credential_hash
            identity.status = 'ACTIVE'
            identity.save()

            # Log audit events
            AuditEvent.objects.create(
                user=request.user,
                user_email=request.user.email,
                event_type=AuditEventType.AGENT_CREDENTIAL_REVOKED,
                success=True,
                metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
            )
            AuditEvent.objects.create(
                user=request.user,
                user_email=request.user.email,
                event_type=AuditEventType.AGENT_CREDENTIAL_ISSUED,
                success=True,
                metadata={"device_id": str(device.id), "tenant_id": str(device.tenant_id)}
            )

        return Response({
            "device_id": device.device_id,
            "agent_credential": raw_credential
        }, status=status.HTTP_200_OK)
