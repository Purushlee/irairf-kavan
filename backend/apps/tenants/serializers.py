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
    admin_email = serializers.EmailField(write_only=True)
    slug = serializers.SlugField(required=False)
    admin_first_name = serializers.CharField(max_length=64, required=False, default="Admin", write_only=True)
    admin_last_name = serializers.CharField(max_length=64, required=False, default="User", write_only=True)
    mfa_required = serializers.BooleanField(default=False, write_only=True)
    invite_link = serializers.CharField(read_only=True)

    class Meta:
        model = Tenant
        fields = [
            'id', 'name', 'slug', 'plan', 'max_users', 'logo_url', 'description',
            'mfa_required', 'admin_email', 'admin_first_name', 'admin_last_name',
            'invite_link'
        ]

    def validate_admin_email(self, value):
        from apps.authentication.models import User
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email address already exists.")
        return value

    def create(self, validated_data):
        from django.db import transaction
        import django.utils.text as text_utils
        import secrets
        import hashlib
        from django.utils import timezone
        import datetime
        from django.conf import settings
        from apps.authentication.models import User, PasswordReset
        from apps.tenants.models import TenantSettings, TenantSubscription, TenantMembership
        from apps.audit.models import AuditEvent, AuditEventType

        admin_email = validated_data.pop('admin_email')
        admin_first_name = validated_data.pop('admin_first_name', 'Admin')
        admin_last_name = validated_data.pop('admin_last_name', 'User')
        mfa_required = validated_data.pop('mfa_required', False)

        if not validated_data.get('slug'):
            validated_data['slug'] = text_utils.slugify(validated_data['name'])

        with transaction.atomic():
            # 1. Create Tenant
            tenant = Tenant.objects.create(**validated_data)

            # 2. Create TenantSettings and TenantSubscription
            TenantSettings.objects.create(tenant=tenant, mfa_required=mfa_required)
            TenantSubscription.objects.create(tenant=tenant, plan=validated_data.get('plan', 'FREE'))

            # 3. Create Tenant Admin User (with unusable password)
            user = User.objects.create_user(
                email=admin_email,
                first_name=admin_first_name,
                last_name=admin_last_name,
                role='TENANT_ADMIN',
                tenant_id=tenant.id,
                status='PENDING'
            )
            user.set_unusable_password()
            user.save()

            # 4. Create TenantMembership
            TenantMembership.objects.create(user=user, tenant=tenant, role='TENANT_ADMIN')

            # 5. Generate Password Reset Invitation Token
            raw_token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
            expires_at = timezone.now() + datetime.timedelta(minutes=15)

            PasswordReset.objects.create(
                user=user,
                token_hash=token_hash,
                expires_at=expires_at,
            )

            invite_link = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}&email={user.email}"
            self.context['invite_link'] = invite_link

            # 6. Structured audit log event
            request = self.context.get('request')
            actor = request.user if (request and request.user and request.user.is_authenticated) else None
            actor_email = actor.email if actor else 'system'
            
            AuditEvent.objects.create(
                user=actor,
                user_email=actor_email,
                event_type=AuditEventType.TENANT_CREATED,
                success=True,
                metadata={
                    "tenant_name": tenant.name,
                    "tenant_id": str(tenant.id),
                    "plan": tenant.plan,
                    "admin_email": user.email,
                }
            )

        return tenant

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['invite_link'] = self.context.get('invite_link')
        from apps.authentication.models import User
        admin_user = User.objects.filter(tenant_id=instance.id, role='TENANT_ADMIN').first()
        if admin_user:
            data['admin'] = {
                "email": admin_user.email,
                "first_name": admin_user.first_name,
                "last_name": admin_user.last_name,
            }
        return data

