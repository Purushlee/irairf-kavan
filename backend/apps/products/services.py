"""
KAVAN v6.0 — Product Registry Service (Phase 7)
============================================================
All mutations go through ProductService.
Every method is wrapped in transaction.atomic() and writes to AuditLog.
"""

import logging
import uuid
from django.db import transaction
from django.utils import timezone

from apps.products.models import (
    Product,
    ProductVersion,
    ProductDependency,
    TenantProductAssignment,
    ProductHealth,
    VersionStatus,
    LifecycleStatus,
    HealthStatus,
    ProductPlan,
    Subscription,
    ProductLicense,
    ProductPlanStatus,
    SubscriptionStatus,
    BillingInterval,
)

logger = logging.getLogger('kavan.products')


class ProductServiceError(Exception):
    pass


class ProductService:

    # ── Product CRUD ─────────────────────────────────────────

    @staticmethod
    @transaction.atomic
    def create_product(data: dict, actor) -> Product:
        """Create a new product in the global registry."""
        from apps.audit.models import AuditEvent
        product = Product.objects.create(**data)
        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_CREATED',
                'resource_type': 'Product',
                'resource_id': str(product.id),
                'name': product.name,
                'type': product.product_type
            },
        )
        logger.info('Product created: %s by %s', product.name, actor.email if actor else 'System')
        return product

    @staticmethod
    @transaction.atomic
    def update_product(product: Product, data: dict, actor) -> Product:
        """Update product metadata."""
        from apps.audit.models import AuditEvent
        for field, value in data.items():
            setattr(product, field, value)
        product.save()
        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_UPDATED',
                'resource_type': 'Product',
                'resource_id': str(product.id),
                'updated_fields': list(data.keys())
            },
        )
        return product

    VALID_LIFECYCLE_TRANSITIONS = {
        LifecycleStatus.DRAFT: [LifecycleStatus.REVIEW, LifecycleStatus.ARCHIVED],
        LifecycleStatus.REVIEW: [LifecycleStatus.APPROVED, LifecycleStatus.DRAFT, LifecycleStatus.ARCHIVED],
        LifecycleStatus.APPROVED: [LifecycleStatus.PUBLISHED, LifecycleStatus.SUSPENDED, LifecycleStatus.ARCHIVED],
        LifecycleStatus.PUBLISHED: [LifecycleStatus.SUSPENDED, LifecycleStatus.DEPRECATED, LifecycleStatus.ARCHIVED],
        LifecycleStatus.SUSPENDED: [LifecycleStatus.PUBLISHED, LifecycleStatus.DEPRECATED, LifecycleStatus.ARCHIVED],
        LifecycleStatus.DEPRECATED: [LifecycleStatus.ARCHIVED],
        LifecycleStatus.ARCHIVED: [],
    }

    @staticmethod
    @transaction.atomic
    def transition_product_lifecycle(product: Product, target_status: str, actor) -> Product:
        """Transitions product lifecycle status through the strict state machine."""
        from apps.audit.models import AuditEvent
        current = product.lifecycle_status
        allowed = ProductService.VALID_LIFECYCLE_TRANSITIONS.get(current, [])

        if target_status not in allowed:
            raise ProductServiceError(
                f"Invalid lifecycle transition from {current} to {target_status}. Allowed next states: {allowed}"
            )

        product.lifecycle_status = target_status
        if target_status == LifecycleStatus.PUBLISHED:
            product.is_active = True
        elif target_status in [LifecycleStatus.SUSPENDED, LifecycleStatus.DEPRECATED, LifecycleStatus.ARCHIVED]:
            product.is_active = False

        product.save(update_fields=['lifecycle_status', 'is_active', 'updated_at'])

        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_LIFECYCLE_TRANSITION',
                'resource_type': 'Product',
                'resource_id': str(product.id),
                'from_status': current,
                'to_status': target_status,
            },
        )
        return product

    # ── Version lifecycle ────────────────────────────────────

    @staticmethod
    @transaction.atomic
    def create_version(product: Product, data: dict, actor) -> ProductVersion:
        """Create a new DRAFT version."""
        from apps.audit.models import AuditEvent
        version = ProductVersion.objects.create(product=product, **data)
        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_VERSION_CREATED',
                'resource_type': 'ProductVersion',
                'resource_id': str(version.id),
                'product': product.name, 
                'version': version.version
            },
        )
        return version

    @staticmethod
    @transaction.atomic
    def publish_version(version: ProductVersion, actor) -> ProductVersion:
        """Transition DRAFT → PUBLISHED and set as current_version on the product."""
        from apps.audit.models import AuditEvent
        if version.status != VersionStatus.DRAFT:
            raise ProductServiceError(
                f'Cannot publish version in state: {version.status}'
            )
        version.status       = VersionStatus.PUBLISHED
        version.published_at = timezone.now()
        version.save(update_fields=['status', 'published_at', 'updated_at'])

        # Promote to current version on the product
        product = version.product
        product.current_version = version
        product.save(update_fields=['current_version_id', 'updated_at'])

        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_VERSION_PUBLISHED',
                'resource_type': 'ProductVersion',
                'resource_id': str(version.id),
                'product': product.name, 
                'version': version.version
            },
        )
        logger.info('Version published: %s v%s', product.name, version.version)
        return version

    @staticmethod
    @transaction.atomic
    def deprecate_version(version: ProductVersion, actor) -> ProductVersion:
        """Transition PUBLISHED → DEPRECATED."""
        from apps.audit.models import AuditEvent
        if version.status != VersionStatus.PUBLISHED:
            raise ProductServiceError(
                f'Cannot deprecate version in state: {version.status}'
            )
        version.status = VersionStatus.DEPRECATED
        version.save(update_fields=['status', 'updated_at'])
        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_VERSION_DEPRECATED',
                'resource_type': 'ProductVersion',
                'resource_id': str(version.id),
                'product': version.product.name, 
                'version': version.version
            },
        )
        return version

    @staticmethod
    @transaction.atomic
    def yank_version(version: ProductVersion, reason: str, actor) -> ProductVersion:
        """
        Emergency pull — transitions to YANKED.
        Yanked versions cannot be newly assigned to tenants.
        """
        from apps.audit.models import AuditEvent
        if version.status == VersionStatus.YANKED:
            raise ProductServiceError('Version is already yanked.')
        version.status = VersionStatus.YANKED
        version.save(update_fields=['status', 'updated_at'])
        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_VERSION_YANKED',
                'resource_type': 'ProductVersion',
                'resource_id': str(version.id),
                'product': version.product.name, 
                'version': version.version, 
                'reason': reason
            },
        )
        logger.warning('Version YANKED: %s v%s — %s', version.product.name, version.version, reason)
        return version

    # ── Tenant assignment ────────────────────────────────────

    @staticmethod
    @transaction.atomic
    def assign_product_to_tenant(
        product: Product,
        tenant,
        version: ProductVersion,
        actor,
    ) -> TenantProductAssignment:
        """Grant a tenant access to a specific product version."""
        from apps.audit.models import AuditEvent
        if version.status == VersionStatus.YANKED:
            raise ProductServiceError('Cannot assign a yanked version.')
        if version.status != VersionStatus.PUBLISHED:
            raise ProductServiceError('Only PUBLISHED versions can be assigned.')

        assignment, created = TenantProductAssignment.objects.update_or_create(
            product=product,
            tenant=tenant,
            defaults={
                'assigned_version': version,
                'assigned_by': actor,
                'is_active': True,
            },
        )
        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_ASSIGNED_TO_TENANT',
                'resource_type': 'TenantProductAssignment',
                'resource_id': str(assignment.id),
                'product': product.name,
                'tenant': tenant.name,
                'version': version.version,
            },
        )
        return assignment

    @staticmethod
    @transaction.atomic
    def revoke_product_from_tenant(assignment: TenantProductAssignment, actor) -> None:
        """Deactivate a tenant's product assignment."""
        from apps.audit.models import AuditEvent
        assignment.is_active = False
        assignment.save(update_fields=['is_active', 'updated_at'])
        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'PRODUCT_REVOKED_FROM_TENANT',
                'resource_type': 'TenantProductAssignment',
                'resource_id': str(assignment.id),
                'product': assignment.product.name,
                'tenant': assignment.tenant.name,
            },
        )

    # ── Health ───────────────────────────────────────────────

    @staticmethod
    @transaction.atomic
    def update_product_health(
        product: Product,
        tenant,
        status: str,
        details: dict,
    ) -> ProductHealth:
        """Upsert a health record for (product, tenant)."""
        health, _ = ProductHealth.objects.update_or_create(
            product=product,
            tenant=tenant,
            defaults={
                'status': status,
                'last_checked_at': timezone.now(),
                'details': details,
            },
        )
        return health

    # ── Dependency chain ─────────────────────────────────────

    @staticmethod
    def get_dependency_chain(product: Product, _visited=None) -> list:
        """
        Recursively resolve the full dependency tree for a product.
        Returns a flat list of Product objects in dependency order.
        Guards against circular references via _visited set.
        """
        if _visited is None:
            _visited = set()
        if product.id in _visited:
            return []
        _visited.add(product.id)

        chain = []
        for dep in ProductDependency.objects.filter(product=product).select_related('depends_on'):
            chain += ProductService.get_dependency_chain(dep.depends_on, _visited)
            chain.append(dep.depends_on)
        return chain


# ─────────────────────────────────────────────
# Phase 8 — Billing & Subscription Services
# ─────────────────────────────────────────────

class BillingGateway:
    """Mock billing gateway abstraction for marketplace compliance boundary."""
    @staticmethod
    def create_customer(tenant) -> str:
        return f"cus_mock_{tenant.id.hex[:10]}"

    @staticmethod
    def create_subscription(tenant, plan) -> str:
        # Generates mock checkout session subscription token
        return f"sub_mock_{uuid.uuid4().hex[:12]}"

    @staticmethod
    def cancel_subscription(billing_subscription_id: str) -> None:
        pass


class LicenseService:
    """Zero-trust tenant entitlement licensing orchestration."""
    @staticmethod
    @transaction.atomic
    def activate_license(tenant, product: Product, plan: ProductPlan, subscription: Subscription) -> ProductLicense:
        from apps.audit.models import AuditEvent
        
        # Deactivate any existing active licenses for this product and tenant
        ProductLicense.objects.filter(tenant=tenant, product=product, is_active=True).update(
            is_active=False, updated_at=timezone.now()
        )

        expires_at = subscription.trial_end if subscription.status == SubscriptionStatus.TRIALING else subscription.end_date

        license_obj = ProductLicense.objects.create(
            tenant=tenant,
            product=product,
            plan=plan,
            subscription=subscription,
            is_active=True,
            expires_at=expires_at,
        )

        AuditEvent.objects.create(
            user=None,
            user_email="system@kavan.internal",
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'LICENSE_ACTIVATED',
                'resource_type': 'ProductLicense',
                'resource_id': str(license_obj.id),
                'product': product.name,
                'tenant': tenant.name,
                'license_key': str(license_obj.license_key)
            },
        )
        return license_obj

    @staticmethod
    @transaction.atomic
    def revoke_license(license_obj: ProductLicense, actor) -> None:
        from apps.audit.models import AuditEvent
        license_obj.is_active = False
        license_obj.save(update_fields=['is_active', 'updated_at'])

        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'LICENSE_REVOKED',
                'resource_type': 'ProductLicense',
                'resource_id': str(license_obj.id),
                'product': license_obj.product.name,
                'tenant': license_obj.tenant.name
            },
        )


class SubscriptionService:
    """Enterprise commercial entitlement subscription orchestrator."""
    @staticmethod
    @transaction.atomic
    def enroll_tenant(tenant, plan: ProductPlan, actor) -> Subscription:
        from apps.audit.models import AuditEvent
        
        if plan.status != ProductPlanStatus.ACTIVE:
            raise ProductServiceError("Cannot enroll in an inactive or archived plan.")

        # Check existing subscription for the product to prevent duplicate active enrollment
        existing = Subscription.objects.filter(
            tenant=tenant,
            plan__product=plan.product,
            status__in=[SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING, SubscriptionStatus.PENDING]
        ).first()
        if existing:
            raise ProductServiceError("Tenant already has an active subscription to this product.")

        # Billing registration
        customer_id = BillingGateway.create_customer(tenant)
        billing_sub_id = BillingGateway.create_subscription(tenant, plan)

        now = timezone.now()
        status = SubscriptionStatus.ACTIVE
        trial_start = None
        trial_end = None

        if plan.trial_days > 0:
            status = SubscriptionStatus.TRIALING
            trial_start = now
            trial_end = now + timezone.timedelta(days=plan.trial_days)

        subscription = Subscription.objects.create(
            tenant=tenant,
            plan=plan,
            status=status,
            start_date=now,
            end_date=now + timezone.timedelta(days=365) if plan.billing_interval == BillingInterval.YEARLY else now + timezone.timedelta(days=30),
            trial_start=trial_start,
            trial_end=trial_end,
            billing_customer_id=customer_id,
            billing_subscription_id=billing_sub_id
        )

        # Grant access via ProductLicense
        LicenseService.activate_license(tenant, plan.product, plan, subscription)

        # Automatically create TenantProductAssignment if the product has a published version
        if plan.product.current_version:
            TenantProductAssignment.objects.update_or_create(
                product=plan.product,
                tenant=tenant,
                defaults={
                    'assigned_version': plan.product.current_version,
                    'assigned_by': actor,
                    'is_active': True,
                }
            )

        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'SUBSCRIPTION_CREATED',
                'resource_type': 'Subscription',
                'resource_id': str(subscription.id),
                'product': plan.product.name,
                'plan': plan.name,
                'tenant': tenant.name,
                'status': subscription.status,
            },
        )
        return subscription

    @staticmethod
    @transaction.atomic
    def cancel_subscription(subscription: Subscription, actor, cancel_at_period_end: bool = True) -> Subscription:
        from apps.audit.models import AuditEvent
        
        if subscription.status in [SubscriptionStatus.CANCELED, SubscriptionStatus.EXPIRED]:
            raise ProductServiceError("Subscription is already canceled or expired.")

        BillingGateway.cancel_subscription(subscription.billing_subscription_id)

        if cancel_at_period_end:
            subscription.cancel_at_period_end = True
        else:
            subscription.status = SubscriptionStatus.CANCELED
            subscription.cancel_at_period_end = False
            subscription.canceled_at = timezone.now()
            
            # Revoke the associated license
            for license_obj in subscription.licenses.filter(is_active=True):
                LicenseService.revoke_license(license_obj, actor)

            # Revoke tenant product assignments for the product
            TenantProductAssignment.objects.filter(
                product=subscription.plan.product, tenant=subscription.tenant
            ).update(is_active=False, updated_at=timezone.now())

        subscription.save(update_fields=['status', 'cancel_at_period_end', 'canceled_at', 'updated_at'])

        AuditEvent.objects.create(
            user=actor,
            user_email=actor.email if actor else None,
            event_type='PRODUCT_ACTION',
            success=True,
            metadata={
                'action': 'SUBSCRIPTION_CANCELED',
                'resource_type': 'Subscription',
                'resource_id': str(subscription.id),
                'product': subscription.plan.product.name,
                'plan': subscription.plan.name,
                'tenant': subscription.tenant.name
            },
        )
        return subscription

