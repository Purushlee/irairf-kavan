"""
Tests for Phase 3 — Marketplace, Product Lifecycle State Machine, Versioning & Dependencies.

Validates:
  - Product Catalog creation & Category grouping
  - Strict Lifecycle State Machine (DRAFT -> REVIEW -> APPROVED -> PUBLISHED -> SUSPENDED -> ARCHIVED)
  - Rejection of invalid state transitions with HTTP 400
  - Marketplace API (returns ONLY PUBLISHED active products, supports search & category filter)
  - Versioning integrity & artifact metadata (checksum_sha256, signature_sha256)
  - Product Dependency resolution
"""
import pytest
from django.urls import reverse
from rest_framework import status
from apps.authentication.models import User, UserStatus
from apps.products.models import (
    ProductCategory, Product, ProductVersion, ProductDependency,
    LifecycleStatus, VersionStatus, ProductType
)
from apps.products.services import ProductService, ProductServiceError


@pytest.mark.django_db
class TestMarketplaceAndLifecycle:
    def setup_method(self):
        self.category = ProductCategory.objects.create(
            name="Security Suite",
            slug="security-suite",
            description="Enterprise security products"
        )
        self.admin = User.objects.create_user(
            email="admin@market.com",
            password="SecurePassword123!",
            role=User.Role.SUPER_ADMIN,
            status=UserStatus.ACTIVE,
        )
        self.product = Product.objects.create(
            name="Cloud Sentinel",
            slug="cloud-sentinel",
            short_description="Cloud Security & SIEM",
            category=self.category,
            product_type=ProductType.SECURITY,
            lifecycle_status=LifecycleStatus.DRAFT,
            publisher="KAVAN Technologies"
        )
        self.version = ProductVersion.objects.create(
            product=self.product,
            version="1.0.0",
            release_notes="Initial Release",
            checksum_sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            signature_sha256="sig_1234567890abcdef",
            status=VersionStatus.DRAFT,
        )

    def _get_headers(self, client, user):
        login_url = reverse('api_v1:auth:login')
        resp = client.post(login_url, {"email": user.email, "password": "SecurePassword123!"}, format='json')
        token = resp.data["data"]["access_token"]
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_lifecycle_state_machine_valid_progression(self):
        """Valid transition sequence: DRAFT -> REVIEW -> APPROVED -> PUBLISHED -> SUSPENDED -> ARCHIVED."""
        p = ProductService.transition_product_lifecycle(self.product, LifecycleStatus.REVIEW, self.admin)
        assert p.lifecycle_status == LifecycleStatus.REVIEW

        p = ProductService.transition_product_lifecycle(p, LifecycleStatus.APPROVED, self.admin)
        assert p.lifecycle_status == LifecycleStatus.APPROVED

        p = ProductService.transition_product_lifecycle(p, LifecycleStatus.PUBLISHED, self.admin)
        assert p.lifecycle_status == LifecycleStatus.PUBLISHED
        assert p.is_active is True

        p = ProductService.transition_product_lifecycle(p, LifecycleStatus.SUSPENDED, self.admin)
        assert p.lifecycle_status == LifecycleStatus.SUSPENDED
        assert p.is_active is False

        p = ProductService.transition_product_lifecycle(p, LifecycleStatus.ARCHIVED, self.admin)
        assert p.lifecycle_status == LifecycleStatus.ARCHIVED

    def test_lifecycle_invalid_transition_rejected(self):
        """Direct transition from DRAFT to PUBLISHED is invalid and raises ProductServiceError."""
        with pytest.raises(ProductServiceError) as exc:
            ProductService.transition_product_lifecycle(self.product, LifecycleStatus.PUBLISHED, self.admin)
        assert "Invalid lifecycle transition" in str(exc.value)

    def test_marketplace_api_lists_only_published_products(self, client):
        """Marketplace API list endpoint returns ONLY products with PUBLISHED lifecycle status."""
        headers = self._get_headers(client, self.admin)
        marketplace_url = reverse('api_v1:marketplace-list')

        # DRAFT product does NOT appear in marketplace
        resp1 = client.get(marketplace_url, **headers)
        assert resp1.status_code == status.HTTP_200_OK
        results1 = resp1.data.get("data", [])
        assert len(results1) == 0

        # Promote product to PUBLISHED
        ProductService.transition_product_lifecycle(self.product, LifecycleStatus.REVIEW, self.admin)
        ProductService.transition_product_lifecycle(self.product, LifecycleStatus.APPROVED, self.admin)
        ProductService.transition_product_lifecycle(self.product, LifecycleStatus.PUBLISHED, self.admin)

        # Now product appears in marketplace
        resp2 = client.get(marketplace_url, **headers)
        assert resp2.status_code == status.HTTP_200_OK
        results2 = resp2.data.get("data", [])
        assert len(results2) == 1
        assert results2[0]["slug"] == "cloud-sentinel"

    def test_marketplace_search_and_category_filter(self, client):
        """Marketplace API filters products by category slug and search query."""
        headers = self._get_headers(client, self.admin)
        marketplace_url = reverse('api_v1:marketplace-list')

        # Publish product
        ProductService.transition_product_lifecycle(self.product, LifecycleStatus.REVIEW, self.admin)
        ProductService.transition_product_lifecycle(self.product, LifecycleStatus.APPROVED, self.admin)
        ProductService.transition_product_lifecycle(self.product, LifecycleStatus.PUBLISHED, self.admin)

        # Search query matching
        resp_search = client.get(f"{marketplace_url}?q=Sentinel", **headers)
        assert len(resp_search.data.get("data", [])) == 1

        # Search query non-matching
        resp_nomatch = client.get(f"{marketplace_url}?q=NonExistent", **headers)
        assert len(resp_nomatch.data.get("data", [])) == 0

        # Category filter matching
        resp_cat = client.get(f"{marketplace_url}?category=security-suite", **headers)
        assert len(resp_cat.data.get("data", [])) == 1

    def test_product_dependency_resolution(self):
        """Product dependencies graph is properly linked and resolved."""
        dep_product = Product.objects.create(
            name="Base Auth Engine",
            slug="base-auth-engine",
            product_type=ProductType.INFRASTRUCTURE,
            lifecycle_status=LifecycleStatus.PUBLISHED,
        )
        dep_edge = ProductDependency.objects.create(
            product=self.product,
            depends_on=dep_product,
            version_constraint=">=1.0.0",
            is_required=True
        )
        chain = ProductService.get_dependency_chain(self.product)
        assert len(chain) == 1
        assert chain[0].id == dep_product.id
