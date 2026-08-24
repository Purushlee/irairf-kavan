from rest_framework import serializers
from .models import Device, AgentHeartbeat


class DeviceListSerializer(serializers.ModelSerializer):
    risk_level = serializers.ReadOnlyField()

    class Meta:
        model = Device
        fields = [
            'id', 'device_id', 'hostname', 'os', 'agent_version',
            'ip_address', 'last_seen', 'status', 'enrollment_status', 'operational_status',
            'risk_score', 'risk_level', 'is_trusted', 'created_at',
        ]


class DeviceDetailSerializer(serializers.ModelSerializer):
    risk_level = serializers.ReadOnlyField()

    class Meta:
        model = Device
        fields = '__all__'


class DeviceRegisterSerializer(serializers.ModelSerializer):
    enrollment_token = serializers.CharField(read_only=True)
    device_type = serializers.CharField(write_only=True, required=False, default="WORKSTATION")
    environment = serializers.CharField(write_only=True, required=False, default="PRODUCTION")
    description = serializers.CharField(write_only=True, required=False, allow_blank=True, default="")

    class Meta:
        model = Device
        fields = [
            'id', 'device_id', 'hostname', 'os', 'ip_address', 'enrollment_token',
            'device_type', 'environment', 'description', 'enrollment_status',
            'operational_status', 'created_at'
        ]
        read_only_fields = ['id', 'device_id', 'enrollment_status', 'operational_status', 'created_at']

    def create(self, validated_data):
        device_type = validated_data.pop('device_type', 'WORKSTATION')
        environment = validated_data.pop('environment', 'PRODUCTION')
        description = validated_data.pop('description', '')
        validated_data['metadata'] = {
            "device_type": device_type,
            "environment": environment,
            "description": description
        }
        return super().create(validated_data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['enrollment_token'] = self.context.get('enrollment_token')
        return data

    def validate_hostname(self, value):
        request = self.context.get('request')
        # Check hostname case-insensitively unique within the tenant boundary
        if request and request.user and request.user.is_authenticated:
            tenant_id = request.user.tenant_id
            if Device.objects.filter(tenant_id=tenant_id, hostname__iexact=value).exists():
                raise serializers.ValidationError("A device with this hostname is already registered in your organization.")
        return value


class HeartbeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentHeartbeat
        fields = '__all__'
        read_only_fields = ['device']

