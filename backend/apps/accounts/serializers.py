"""KAVAN v6.0 — Accounts Serializers"""

from rest_framework import serializers
from apps.authentication.models import User
from .models import UserProfile, UserSession


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        exclude = ['user']


class UserListSerializer(serializers.ModelSerializer):
    mfa_enabled = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'role',
            'status', 'last_login_at', 'mfa_enabled', 'display_name', 'tenant_id', 'created_at',
        ]

    def get_mfa_enabled(self, obj):
        profile = getattr(obj, 'profile', None)
        return profile.mfa_enabled if profile else False

    def get_display_name(self, obj):
        profile = getattr(obj, 'profile', None)
        return profile.display_name if profile else ''


class UserDetailSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'username', 'role',
            'status', 'email_verified', 'last_login_at', 'last_login_ip',
            'failed_login_count', 'tenant_id', 'profile', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'email', 'last_login_at', 'last_login_ip', 'failed_login_count', 'tenant_id', 'role']


class UserCreateSerializer(serializers.Serializer):
    email       = serializers.EmailField()
    first_name  = serializers.CharField(max_length=64, required=False, default='')
    last_name   = serializers.CharField(max_length=64, required=False, default='')
    role        = serializers.ChoiceField(choices=User.Role.choices)
    password    = serializers.CharField(write_only=True)
    tenant_id   = serializers.UUIDField(required=False, allow_null=True)


class AssignRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User.Role.choices)


class UserSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSession
        fields = ['id', 'ip_address', 'user_agent', 'last_active', 'is_active', 'created_at']
