"""KAVAN v6.0 — Tenant Serializers"""

from rest_framework import serializers
from .models import Tenant, TenantDomain, TenantSettings, TenantMembership, TenantSubscription


class TenantSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantSettings
        exclude = ['tenant']


class TenantSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantSubscription
        exclude = ['tenant']


class TenantDomainSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantDomain
        fields = ['id', 'domain', 'is_primary', 'is_verified', 'created_at']


class TenantListSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()
    primary_domain = serializers.SerializerMethodField()

    class Meta:
        model = Tenant
        fields = [
            'id', 'name', 'slug', 'plan', 'status',
            'max_users', 'user_count', 'primary_domain', 'logo_url', 'created_at',
        ]

    def get_user_count(self, obj):
        return obj.memberships.filter(is_active=True).count()

    def get_primary_domain(self, obj):
        d = obj.domains.filter(is_primary=True).first()
        return d.domain if d else None


class TenantDetailSerializer(serializers.ModelSerializer):
    domains = TenantDomainSerializer(many=True, read_only=True)
    settings = TenantSettingsSerializer(read_only=True)
    subscription = TenantSubscriptionSerializer(read_only=True)
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = Tenant
        fields = '__all__'

    def get_user_count(self, obj):
        return obj.memberships.filter(is_active=True).count()


class TenantCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ['name', 'slug', 'plan', 'max_users', 'logo_url', 'description']

    def create(self, validated_data):
        import django.utils.text as text_utils
        if not validated_data.get('slug'):
            validated_data['slug'] = text_utils.slugify(validated_data['name'])
        tenant = super().create(validated_data)
        TenantSettings.objects.create(tenant=tenant)
        TenantSubscription.objects.create(tenant=tenant, plan=validated_data.get('plan', 'FREE'))
        return tenant
