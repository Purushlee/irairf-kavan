import pytest
from django.urls import reverse
from rest_framework import status

from apps.products.models import (
    ProductCategory, Product, ProductVersion, VersionStatus
)
from apps.audit.models import AuditEvent
from tests.mixins import SecurityTestCaseMixin


class ProductRegistryTests(SecurityTestCaseMixin):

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

    def test_super_admin_can_create_category(self):
        url = reverse('api_v1:product-category-list')
        data = {
            "name": "Analytics",
            "slug": "analytics",
            "description": "Data analytics"
        }
        self.authenticate(self.super_admin)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ProductCategory.objects.filter(slug="analytics").exists())

    def test_tenant_admin_cannot_create_category(self):
        url = reverse('api_v1:product-category-list')
        data = {"name": "Test", "slug": "test"}
        self.authenticate(self.admin_a)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_tenant_admin_can_list_categories(self):
        url = reverse('api_v1:product-category-list')
        self.authenticate(self.admin_a)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(len(response.data['data']) >= 1)

    def test_super_admin_can_create_product(self):
        url = reverse('api_v1:product-list')
        data = {
            "name": "New Product",
            "slug": "new-product",
            "category_id": str(self.product_category.id),
            "product_type": "SECURITY"
        }
        self.authenticate(self.super_admin)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Product.objects.filter(slug="new-product").exists())
        
        # Check audit log
        audit = AuditEvent.objects.filter(metadata__action="PRODUCT_CREATED").first()
        self.assertIsNotNone(audit)
        self.assertEqual(audit.metadata['name'], "New Product")

    def test_create_and_publish_version(self):
        # 1. Create DRAFT version
        url = reverse('api_v1:product-version-list')
        data = {
            "product": str(self.test_product.id),
            "version": "1.0.0",
            "release_notes": "Initial release"
        }
        self.authenticate(self.super_admin)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        version = ProductVersion.objects.last()
        version_id = version.id
        
        # Verify it's draft
        version = ProductVersion.objects.get(id=version_id)
        self.assertEqual(version.status, VersionStatus.DRAFT)
        
        # 2. Publish it
        publish_url = reverse('api_v1:product-version-publish', args=[version_id])
        publish_response = self.client.post(publish_url)
        self.assertEqual(publish_response.status_code, status.HTTP_200_OK)
        
        version.refresh_from_db()
        self.assertEqual(version.status, VersionStatus.PUBLISHED)
        
        # Check product current_version is updated
        self.test_product.refresh_from_db()
        self.assertEqual(self.test_product.current_version_id, version.id)

    def test_yank_version_prevents_assignment(self):
        # Create and publish a version
        version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.0",
            status=VersionStatus.PUBLISHED
        )
        
        # Yank it
        yank_url = reverse('api_v1:product-version-yank', args=[str(version.id)])
        self.authenticate(self.super_admin)
        response = self.client.post(yank_url, {"reason": "Critical vulnerability"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        version.refresh_from_db()
        self.assertEqual(version.status, VersionStatus.YANKED)
        
        # Try to assign yanked version
        assign_url = reverse('api_v1:product-assignment-list')
        assign_data = {
            "product": str(self.test_product.id),
            "tenant": str(self.tenant_a.id),
            "assigned_version": str(version.id)
        }
        from apps.products.services import ProductServiceError
        with self.assertRaises(ProductServiceError):
            self.client.post(assign_url, assign_data)

    def test_tenant_assignment_and_read(self):
        version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.0",
            status=VersionStatus.PUBLISHED
        )
        
        # Super admin assigns
        assign_url = reverse('api_v1:product-assignment-list')
        assign_data = {
            "product": str(self.test_product.id),
            "tenant": str(self.tenant_a.id),
            "assigned_version": str(version.id)
        }
        self.authenticate(self.super_admin)
        res = self.client.post(assign_url, assign_data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        
        # Read assignment
        read_res = self.client.get(assign_url)
        self.assertTrue(len(read_res.data['data']) >= 1)

    def test_tenant_admin_cannot_create_product(self):
        url = reverse('api_v1:product-list')
        data = {
            "name": "New Product",
            "slug": "new-product-tenant",
            "category_id": str(self.product_category.id),
            "product_type": "SECURITY"
        }
        self.authenticate(self.admin_a)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_tenant_admin_can_list_products(self):
        url = reverse('api_v1:product-list')
        self.authenticate(self.admin_a)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(len(response.data['data']) >= 1)

    def test_tenant_admin_cannot_publish_version(self):
        version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.1",
            status=VersionStatus.DRAFT
        )
        url = reverse('api_v1:product-version-publish', args=[str(version.id)])
        self.authenticate(self.admin_a)
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_tenant_admin_cannot_yank_version(self):
        version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.1",
            status=VersionStatus.PUBLISHED
        )
        url = reverse('api_v1:product-version-yank', args=[str(version.id)])
        self.authenticate(self.admin_a)
        response = self.client.post(url, {"reason": "Test"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_super_admin_can_deprecate_version(self):
        version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.1",
            status=VersionStatus.PUBLISHED
        )
        url = reverse('api_v1:product-version-deprecate', args=[str(version.id)])
        self.authenticate(self.super_admin)
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        version.refresh_from_db()
        self.assertEqual(version.status, VersionStatus.DEPRECATED)

    def test_tenant_admin_cannot_deprecate_version(self):
        version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.1",
            status=VersionStatus.PUBLISHED
        )
        url = reverse('api_v1:product-version-deprecate', args=[str(version.id)])
        self.authenticate(self.admin_a)
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_tenant_admin_cannot_assign_product(self):
        version = ProductVersion.objects.create(
            product=self.test_product,
            version="1.0.1",
            status=VersionStatus.PUBLISHED
        )
        url = reverse('api_v1:product-assignment-list')
        data = {
            "product": str(self.test_product.id),
            "tenant": str(self.tenant_b.id),
            "assigned_version": str(version.id)
        }
        self.authenticate(self.admin_a)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_dependency_chain_retrieval(self):
        url = reverse('api_v1:product-dependencies', args=[self.test_product.slug])
        self.authenticate(self.super_admin)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('data', response.data)
        self.assertTrue(isinstance(response.data['data'], list))
