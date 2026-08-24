"""
KAVAN v6.0 — Product Registry Serializers (Phase 7)
"""

from rest_framework import serializers

from apps.products.models import (
    ProductCategory,
    Product,
    ProductVersion,
    ProductDependency,
    ProductConfiguration,
    TenantProductAssignment,
    ProductHealth,
    ProductPlan,
    Subscription,
    ProductLicense,
)


class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = ProductCategory
        fields = ['id', 'name', 'slug', 'description', 'icon', 'is_active',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ProductVersion
        fields = ['id', 'product', 'version', 'release_notes', 'min_agent_version',
                  'artifact_url', 'checksum_sha256', 'status', 'published_at',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'published_at', 'created_at', 'updated_at']


class ProductVersionLightSerializer(serializers.ModelSerializer):
    """Minimal version info for embedding in product list/detail."""
    class Meta:
        model  = ProductVersion
        fields = ['id', 'version', 'status', 'published_at']


class ProductDependencySerializer(serializers.ModelSerializer):
    depends_on_name = serializers.CharField(source='depends_on.name', read_only=True)
    depends_on_slug = serializers.CharField(source='depends_on.slug', read_only=True)

    class Meta:
        model  = ProductDependency
        fields = ['id', 'product', 'depends_on', 'depends_on_name', 'depends_on_slug',
                  'version_constraint', 'is_required', 'created_at']
        read_only_fields = ['id', 'created_at']


class ProductConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ProductConfiguration
        fields = ['id', 'product_version', 'schema', 'defaults', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""
    category_name   = serializers.CharField(source='category.name', read_only=True, default=None)
    current_version = ProductVersionLightSerializer(read_only=True)

    class Meta:
        model  = Product
        fields = ['id', 'name', 'slug', 'short_description', 'product_type',
                  'lifecycle_status', 'is_active', 'is_featured', 'publisher',
                  'icon_url', 'category_name', 'current_version']


class ProductDetailSerializer(serializers.ModelSerializer):
    """Full product detail including versions and dependencies."""
    category       = ProductCategorySerializer(read_only=True)
    category_id    = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    current_version = ProductVersionLightSerializer(read_only=True)
    versions       = ProductVersionLightSerializer(many=True, read_only=True)
    dependencies   = ProductDependencySerializer(many=True, read_only=True)

    class Meta:
        model  = Product
        fields = ['id', 'name', 'slug', 'short_description', 'long_description',
                  'product_type', 'lifecycle_status', 'is_active', 'is_featured',
                  'publisher', 'icon_url', 'banner_url',
                  'category', 'category_id', 'current_version',
                  'versions', 'dependencies',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def create(self, validated_data):
        category_id = validated_data.pop('category_id', None)
        if category_id:
            validated_data['category_id'] = category_id
        return super().create(validated_data)

    def update(self, instance, validated_data):
        category_id = validated_data.pop('category_id', None)
        if category_id is not None:
            validated_data['category_id'] = category_id
        return super().update(instance, validated_data)


class TenantProductAssignmentSerializer(serializers.ModelSerializer):
    product_name        = serializers.CharField(source='product.name', read_only=True)
    product_slug        = serializers.CharField(source='product.slug', read_only=True)
    tenant_name         = serializers.CharField(source='tenant.name', read_only=True)
    assigned_version_label = serializers.CharField(
        source='assigned_version.version', read_only=True, default=None
    )

    class Meta:
        model  = TenantProductAssignment
        fields = ['id', 'product', 'product_name', 'product_slug',
                  'tenant', 'tenant_name',
                  'assigned_version', 'assigned_version_label',
                  'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductHealthSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    tenant_name  = serializers.CharField(source='tenant.name', read_only=True)

    class Meta:
        model  = ProductHealth
        fields = ['id', 'product', 'product_name', 'tenant', 'tenant_name',
                  'status', 'last_checked_at', 'details', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductPlanSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = ProductPlan
        fields = [
            'id', 'product', 'product_name', 'name', 'slug', 'description',
            'price', 'currency', 'billing_interval', 'trial_days', 'status',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SubscriptionSerializer(serializers.ModelSerializer):
    plan_name = serializers.CharField(source='plan.name', read_only=True)
    product_name = serializers.CharField(source='plan.product.name', read_only=True)
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)

    class Meta:
        model = Subscription
        fields = [
            'id', 'tenant', 'tenant_name', 'plan', 'plan_name', 'product_name',
            'status', 'start_date', 'end_date', 'trial_start', 'trial_end',
            'cancel_at_period_end', 'canceled_at', 'billing_customer_id',
            'billing_subscription_id', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'tenant', 'tenant_name', 'status', 'start_date', 'end_date',
            'trial_start', 'trial_end', 'cancel_at_period_end', 'canceled_at',
            'billing_customer_id', 'billing_subscription_id', 'created_at', 'updated_at'
        ]


class ProductLicenseSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    plan_name = serializers.CharField(source='plan.name', read_only=True)
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)

    class Meta:
        model = ProductLicense
        fields = [
            'id', 'tenant', 'tenant_name', 'product', 'product_name', 'plan',
            'plan_name', 'subscription', 'license_key', 'is_active', 'expires_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'tenant', 'tenant_name', 'product', 'product_name', 'plan',
            'plan_name', 'subscription', 'license_key', 'is_active', 'expires_at',
            'created_at', 'updated_at'
        ]

