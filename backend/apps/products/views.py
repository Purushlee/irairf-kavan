"""
KAVAN v6.0 — Product Registry Views (Phase 7)
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.responses.standard_response import StandardResponse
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
from apps.products.serializers import (
    ProductCategorySerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    ProductVersionSerializer,
    ProductDependencySerializer,
    ProductConfigurationSerializer,
    TenantProductAssignmentSerializer,
    ProductHealthSerializer,
    ProductPlanSerializer,
    SubscriptionSerializer,
    ProductLicenseSerializer,
)
from apps.products.permissions import (
    IsSuperAdmin,
    IsSuperAdminOrReadOnly,
)
from common.tenant.permissions import IsTenantAdmin, IsSecurityAnalystOrAbove
from apps.products.services import ProductService, SubscriptionService


class ProductCategoryViewSet(viewsets.ModelViewSet):
    queryset = ProductCategory.objects.all().order_by('name')
    serializer_class = ProductCategorySerializer
    permission_classes = [IsSuperAdminOrReadOnly]
    lookup_field = 'slug'


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('category', 'current_version').order_by('name')
    permission_classes = [IsSuperAdminOrReadOnly]
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action == 'list':
            return ProductListSerializer
        return ProductDetailSerializer

    def perform_create(self, serializer):
        data = serializer.validated_data
        # Manually create via service
        ProductService.create_product(data, self.request.user)

    def perform_update(self, serializer):
        ProductService.update_product(serializer.instance, serializer.validated_data, self.request.user)

    @action(detail=True, methods=['get'])
    def dependencies(self, request, slug=None):
        """Recursively resolve the full dependency chain."""
        product = self.get_object()
        chain = ProductService.get_dependency_chain(product)
        serializer = ProductListSerializer(chain, many=True)
        return StandardResponse.success(
            data=serializer.data,
            message="Dependency chain retrieved successfully.",
            request=request
        )

    @action(detail=True, methods=['post'], url_path='submit-review')
    def submit_review(self, request, slug=None):
        product = self.get_object()
        try:
            p = ProductService.transition_product_lifecycle(product, 'REVIEW', request.user)
            return StandardResponse.success(data=ProductDetailSerializer(p).data, message="Product submitted for review.")
        except Exception as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def approve(self, request, slug=None):
        product = self.get_object()
        try:
            p = ProductService.transition_product_lifecycle(product, 'APPROVED', request.user)
            return StandardResponse.success(data=ProductDetailSerializer(p).data, message="Product approved.")
        except Exception as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def publish(self, request, slug=None):
        product = self.get_object()
        try:
            p = ProductService.transition_product_lifecycle(product, 'PUBLISHED', request.user)
            return StandardResponse.success(data=ProductDetailSerializer(p).data, message="Product published to marketplace.")
        except Exception as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def suspend(self, request, slug=None):
        product = self.get_object()
        try:
            p = ProductService.transition_product_lifecycle(product, 'SUSPENDED', request.user)
            return StandardResponse.success(data=ProductDetailSerializer(p).data, message="Product suspended.")
        except Exception as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def archive(self, request, slug=None):
        product = self.get_object()
        try:
            p = ProductService.transition_product_lifecycle(product, 'ARCHIVED', request.user)
            return StandardResponse.success(data=ProductDetailSerializer(p).data, message="Product archived.")
        except Exception as e:
            return StandardResponse.error(str(e), status=status.HTTP_400_BAD_REQUEST)


class MarketplaceViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public / Tenant Marketplace Browsing & Product Discovery API.
    Only returns products with lifecycle_status='PUBLISHED' and is_active=True.
    """
    serializer_class = ProductListSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        qs = Product.objects.filter(lifecycle_status='PUBLISHED', is_active=True).select_related('category', 'current_version')
        
        category_slug = self.request.query_params.get('category')
        if category_slug:
            qs = qs.filter(category__slug=category_slug)
            
        search_query = self.request.query_params.get('q') or self.request.query_params.get('search')
        if search_query:
            qs = qs.filter(name__icontains=search_query) | qs.filter(short_description__icontains=search_query)

        featured_only = self.request.query_params.get('featured')
        if featured_only and featured_only.lower() in ('true', '1'):
            qs = qs.filter(is_featured=True)

        return qs.order_by('-created_at')

    def retrieve(self, request, *args, **kwargs):
        product = self.get_object()
        detail_data = ProductDetailSerializer(product).data
        detail_data['deployment_ready'] = True
        return StandardResponse.success(data=detail_data, message="Marketplace product details retrieved successfully.")


class ProductVersionViewSet(viewsets.ModelViewSet):
    queryset = ProductVersion.objects.all().order_by('-created_at')
    serializer_class = ProductVersionSerializer
    permission_classes = [IsSuperAdminOrReadOnly]

    def perform_create(self, serializer):
        data = serializer.validated_data.copy()
        product = data.pop('product')
        ProductService.create_version(
            product=product,
            data=data,
            actor=self.request.user
        )

    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        version = self.get_object()
        ProductService.publish_version(version, request.user)
        return StandardResponse.success(
            data=self.get_serializer(version).data,
            message="Version published.",
            request=request
        )

    @action(detail=True, methods=['post'])
    def deprecate(self, request, pk=None):
        version = self.get_object()
        ProductService.deprecate_version(version, request.user)
        return StandardResponse.success(
            data=self.get_serializer(version).data,
            message="Version deprecated.",
            request=request
        )

    @action(detail=True, methods=['post'])
    def yank(self, request, pk=None):
        version = self.get_object()
        reason = request.data.get('reason', 'No reason provided')
        ProductService.yank_version(version, reason, request.user)
        return StandardResponse.success(
            data=self.get_serializer(version).data,
            message="Version yanked.",
            request=request
        )


class ProductDependencyViewSet(viewsets.ModelViewSet):
    queryset = ProductDependency.objects.all().order_by('id')
    serializer_class = ProductDependencySerializer
    permission_classes = [IsSuperAdminOrReadOnly]


class ProductConfigurationViewSet(viewsets.ModelViewSet):
    queryset = ProductConfiguration.objects.all().order_by('id')
    serializer_class = ProductConfigurationSerializer
    permission_classes = [IsSuperAdminOrReadOnly]


class TenantProductAssignmentViewSet(viewsets.ModelViewSet):
    queryset = TenantProductAssignment.objects.all().order_by('-created_at')
    serializer_class = TenantProductAssignmentSerializer
    permission_classes = [IsSuperAdmin]  # Only Super Admin assigns products

    def perform_create(self, serializer):
        ProductService.assign_product_to_tenant(
            product=serializer.validated_data['product'],
            tenant=serializer.validated_data['tenant'],
            version=serializer.validated_data['assigned_version'],
            actor=self.request.user
        )


class ProductHealthViewSet(viewsets.ModelViewSet):
    """Viewable by Tenant Admin, updatable by system/agent."""
    serializer_class = ProductHealthSerializer
    
    def get_queryset(self):
        return ProductHealth.objects.all().order_by('id')


class ProductPlanViewSet(viewsets.ModelViewSet):
    queryset = ProductPlan.objects.all().order_by('price')
    serializer_class = ProductPlanSerializer
    permission_classes = [IsSuperAdminOrReadOnly]
    lookup_field = 'slug'

    @action(detail=True, methods=['post'])
    def activate(self, request, slug=None):
        plan = self.get_object()
        plan.status = 'ACTIVE'
        plan.save(update_fields=['status', 'updated_at'])
        return StandardResponse.success(
            data=self.get_serializer(plan).data,
            message="Plan activated successfully.",
            request=request
        )

    @action(detail=True, methods=['post'])
    def archive(self, request, slug=None):
        plan = self.get_object()
        plan.status = 'ARCHIVED'
        plan.save(update_fields=['status', 'updated_at'])
        return StandardResponse.success(
            data=self.get_serializer(plan).data,
            message="Plan archived successfully.",
            request=request
        )


class SubscriptionViewSet(viewsets.ModelViewSet):
    serializer_class = SubscriptionSerializer
    permission_classes = [IsTenantAdmin]

    def get_queryset(self):
        return Subscription.objects.all().order_by('-created_at')

    def perform_create(self, serializer):
        from common.tenant.context import get_current_tenant
        from rest_framework.exceptions import ValidationError
        
        tenant = get_current_tenant()
        if not tenant:
            raise ValidationError("Tenant context not resolved.")
            
        plan_id = self.request.data.get('plan')
        if not plan_id:
            raise ValidationError("Plan ID is required to subscribe.")
            
        try:
            plan = ProductPlan.objects.get(id=plan_id)
        except (ProductPlan.DoesNotExist, ValueError):
            raise ValidationError("Invalid plan specified.")
            
        from apps.products.services import SubscriptionService, ProductServiceError
        try:
            serializer.instance = SubscriptionService.enroll_tenant(tenant, plan, self.request.user)
        except ProductServiceError as e:
            raise ValidationError(str(e))

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        subscription = self.get_object()
        SubscriptionService.cancel_subscription(subscription, request.user)
        return StandardResponse.success(
            data=self.get_serializer(subscription).data,
            message="Subscription canceled.",
            request=request
        )


class ProductLicenseViewSet(viewsets.ModelViewSet):
    serializer_class = ProductLicenseSerializer
    permission_classes = [IsSecurityAnalystOrAbove]

    def get_queryset(self):
        return ProductLicense.objects.all().order_by('-created_at')

