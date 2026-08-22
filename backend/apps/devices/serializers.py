from rest_framework import serializers
from .models import Device, AgentHeartbeat


class DeviceListSerializer(serializers.ModelSerializer):
    risk_level = serializers.ReadOnlyField()

    class Meta:
        model = Device
        fields = [
            'id', 'device_id', 'hostname', 'os', 'agent_version',
            'ip_address', 'last_seen', 'status', 'risk_score', 'risk_level',
            'is_trusted', 'created_at',
        ]


class DeviceDetailSerializer(serializers.ModelSerializer):
    risk_level = serializers.ReadOnlyField()

    class Meta:
        model = Device
        fields = '__all__'


class HeartbeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentHeartbeat
        fields = '__all__'
        read_only_fields = ['device']
