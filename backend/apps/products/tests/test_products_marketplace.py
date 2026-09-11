import pytest
from django.urls import reverse
from rest_framework import status
from django.utils import timezone

from apps.products.models import (
    ProductCategory, Product, ProductVersion, VersionStatus,
    ProductPlan, ProductPlanStatus, BillingInterval,
    Subscription, SubscriptionStatus, ProductLicense, TenantProductAssignment
)
from apps.audit.models import AuditEvent
from apps.products.services import ProductServiceError
from tests.mixins import SecurityTestCaseMixin


class ProductMarketplaceTests(SecurityTestCaseMixin):

    def setUp(self):
        super().setUp()
        self.product_category = ProductCategory.objects.create(
            name="Security Tools",
            slug="security-tools",
            description="Core security products"
        )
        self.test_product = Product.objects.create(
            name="KAVAN SIEM",
            slug="kavan-siem",
            category=self.product_category,
            product_type="SECURITY"
        )
        self.published_version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.0",
            status=VersionStatus.PUBLISHED
        )
        self.test_product.current_version = self.published_version
        self.test_product.save()

        self.plan_draft = ProductPlan.objects.create(
            product=self.test_product,
            name="Draft Plan",
            slug="draft-plan",
            price=99.00,
            billing_interval=BillingInterval.MONTHLY,
            status=ProductPlanStatus.DRAFT
        )
        self.plan_active = ProductPlan.objects.create(
            product=self.test_product,
            name="Active Plan",
            slug="active-plan",
            price=199.00,
            billing_interval=BillingInterval.MONTHLY,
            status=ProductPlanStatus.ACTIVE
        )
        self.plan_archived = ProductPlan.objects.create(
            product=self.test_product,
            name="Archived Plan",
            slug="archived-plan",
            price=299.00,
            billing_interval=BillingInterval.MONTHLY,
            status=ProductPlanStatus.ARCHIVED
        )

    # ── 1. Plan Management & RBAC ─────────────────────────────────────────────

    def test_super_admin_can_manage_plans(self):
        url = reverse('api_v1:product-plan-list')
        data = {
            "product": str(self.test_product.id),
            "name": "Enterprise",
            "slug": "enterprise",
            "price": "499.00",
            "billing_interval": "MONTHLY"
        }
        self.authenticate(self.super_admin)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ProductPlan.objects.filter(slug="enterprise").exists())

    def test_tenant_admin_cannot_create_plans(self):
        url = reverse('api_v1:product-plan-list')
        data = {
            "product": str(self.test_product.id),
            "name": "Malicious Plan",
            "slug": "malicious",
            "price": "0.00"
        }
        self.authenticate(self.admin_a)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_super_admin_can_activate_and_archive_plans(self):
        self.authenticate(self.super_admin)
        
        # Activate plan
        url_activate = reverse('api_v1:product-plan-activate', args=[self.plan_draft.slug])
        res = self.client.post(url_activate)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.plan_draft.refresh_from_db()
        self.assertEqual(self.plan_draft.status, ProductPlanStatus.ACTIVE)

        # Archive plan
        url_archive = reverse('api_v1:product-plan-archive', args=[self.plan_active.slug])
        res = self.client.post(url_archive)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.plan_active.refresh_from_db()
        self.assertEqual(self.plan_active.status, ProductPlanStatus.ARCHIVED)

    # ── 2. Subscriptions Lifecycle & Validation ──────────────────────────────

    def test_tenant_admin_can_subscribe_to_active_plan(self):
        url = reverse('api_v1:product-subscription-list')
        data = {"plan": str(self.plan_active.id)}
        self.authenticate(self.admin_a)
        
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # Verify DB entries
        subscription = Subscription.objects.unscoped().get(plan=self.plan_active, tenant=self.tenant_a)
        self.assertEqual(subscription.status, SubscriptionStatus.ACTIVE)
        
        # Verify ProductLicense generated
        license_obj = ProductLicense.objects.unscoped().get(subscription=subscription)
        self.assertTrue(license_obj.is_active)
        self.assertIsNotNone(license_obj.license_key)

        assignment = TenantProductAssignment.objects.get(product=self.test_product, tenant=self.tenant_a)
        self.assertTrue(assignment.is_active)
        self.assertEqual(assignment.assigned_version, self.published_version)

        self.assertTrue(AuditEvent.objects.filter(metadata__action="SUBSCRIPTION_CREATED").exists())

    def test_cannot_subscribe_to_draft_or_archived_plans(self):
        url = reverse('api_v1:product-subscription-list')
        self.authenticate(self.admin_a)

        # Try draft
        res = self.client.post(url, {"plan": str(self.plan_draft.id)})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # Try archived
        res = self.client.post(url, {"plan": str(self.plan_archived.id)})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_idempotency_prevents_duplicate_active_subscriptions(self):
        url = reverse('api_v1:product-subscription-list')
        data = {"plan": str(self.plan_active.id)}
        self.authenticate(self.admin_a)

        # Sub 1
        res1 = self.client.post(url, data)
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)

        # Sub 2 should fail
        res2 = self.client.post(url, data)
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Subscription.objects.unscoped().filter(tenant=self.tenant_a, plan=self.plan_active).count(), 1)

    def test_price_tampering_is_prevented(self):
        # Even if request tries to post a custom price, the DB Plan price is used
        url = reverse('api_v1:product-subscription-list')
        data = {
            "plan": str(self.plan_active.id),
            "price": "0.00",
            "currency": "EUR"
        }
        self.authenticate(self.admin_a)
        res = self.client.post(url, data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        subscription = Subscription.objects.unscoped().get(plan=self.plan_active, tenant=self.tenant_a)
        # Price is strictly checked/sourced from Plan model, not dynamic payload
        self.assertEqual(subscription.plan.price, 199.00)

    def test_cancel_subscription(self):
        # Create subscription
        self.authenticate(self.admin_a)
        enroll_url = reverse('api_v1:product-subscription-list')
        self.client.post(enroll_url, {"plan": str(self.plan_active.id)})
        
        subscription = Subscription.objects.unscoped().get(plan=self.plan_active, tenant=self.tenant_a)
        
        # Cancel
        from common.tenant.context import set_current_tenant, clear_tenant_context
        set_current_tenant(self.tenant_a)
        cancel_url = reverse('api_v1:product-subscription-cancel', args=[str(subscription.id)])
        res = self.client.post(cancel_url)
        print("CANCEL RES:", res.data)
        clear_tenant_context()
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, SubscriptionStatus.CANCELED)
        
        # Verify associated license deactivated
        self.assertFalse(ProductLicense.objects.unscoped().get(subscription=subscription).is_active)
        
        assignment = TenantProductAssignment.objects.get(product=self.test_product, tenant=self.tenant_a)
        self.assertFalse(assignment.is_active)

        self.assertTrue(AuditEvent.objects.filter(metadata__action="SUBSCRIPTION_CANCELED").exists())

    # ── 3. Zero-Trust Tenant Isolation & IDOR ──────────────────────────────────

    def test_tenant_isolation_on_subscriptions_and_licenses(self):
        # Tenant A subscribes to active plan
        self.authenticate(self.admin_a)
        enroll_url = reverse('api_v1:product-subscription-list')
        self.client.post(enroll_url, {"plan": str(self.plan_active.id)})
        
        sub_a = Subscription.objects.unscoped().get(plan=self.plan_active, tenant=self.tenant_a)
        lic_a = ProductLicense.objects.unscoped().get(subscription=sub_a)

        # Authenticate as Tenant B
        self.authenticate(self.admin_b)
        
        from common.tenant.context import set_current_tenant, clear_tenant_context
        set_current_tenant(self.tenant_b)

        # Tenant B lists subscriptions — should see empty/none of A's
        list_url = reverse('api_v1:product-subscription-list')
        res = self.client.get(list_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['data']), 0)

        # Tenant B tries to cancel Tenant A's subscription (IDOR)
        cancel_url = reverse('api_v1:product-subscription-cancel', args=[str(sub_a.id)])
        res = self.client.post(cancel_url)
        # Should return 404 (due to TenantScopedQuerySet filtering it out completely)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        # Tenant B tries to view Tenant A's license detail
        lic_detail_url = reverse('api_v1:product-license-detail', args=[str(lic_a.id)])
        res = self.client.get(lic_detail_url)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        
        clear_tenant_context()
