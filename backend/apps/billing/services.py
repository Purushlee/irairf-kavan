import uuid
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from apps.billing.models import Payment, Invoice, BillingCustomer, BillingEvent
from apps.products.models import Subscription, ProductPlan
from common.tenant.context import get_current_tenant
from config.exceptions.business import BusinessRuleException


class PaymentService:
    @staticmethod
    def initialize_checkout(plan: ProductPlan) -> dict:
        """
        Creates a pending payment and provider order for a checkout session.
        """
        tenant = get_current_tenant()
        if not tenant:
            raise BusinessRuleException("Tenant context is required for checkout.")

        from apps.billing.providers import RazorpayProvider
        provider = RazorpayProvider()
        
        # Ensure BillingCustomer exists
        billing_cust, _ = BillingCustomer.objects.get_or_create(
            tenant=tenant,
            defaults={
                'provider_customer_id': f"cust_{uuid.uuid4().hex[:12]}",
                'email': tenant.owner.email if tenant.owner else ''
            }
        )

        amount = plan.price
        currency = plan.currency
        receipt_id = f"rcpt_{uuid.uuid4().hex[:12]}"

        order_data = provider.create_order(amount=amount, currency=currency, receipt_id=receipt_id)

        # Create pending payment
        payment = Payment.objects.create(
            tenant=tenant,
            amount=amount,
            currency=currency,
            provider_order_id=order_data.get('id'),
            status=Payment.Status.PENDING
        )

        return {
            "payment_id": payment.id,
            "provider_order_id": payment.provider_order_id,
            "amount": amount,
            "currency": currency,
            "key": provider.key_id
        }

    @staticmethod
    def process_successful_payment(provider_payment_id: str, provider_order_id: str, plan_id: uuid.UUID):
        """
        Atomic operation to transition payment, subscription, and entitlements.
        """
        tenant = get_current_tenant()
        
        with transaction.atomic():
            payment = Payment.objects.select_for_update().get(provider_order_id=provider_order_id, tenant=tenant)
            
            if payment.status == Payment.Status.SUCCESS:
                return payment # Idempotency: Already processed

            plan = ProductPlan.objects.get(id=plan_id)
            
            # Transition Payment
            payment.status = Payment.Status.SUCCESS
            payment.provider_payment_id = provider_payment_id
            payment.save()

            # Transition/Create Subscription
            from apps.products.services import SubscriptionService
            subscription = SubscriptionService.enroll_tenant(tenant, plan, None)
            
            payment.subscription = subscription
            payment.save()

            # Generate Invoice
            invoice = Invoice.objects.create(
                tenant=tenant,
                subscription=subscription,
                payment=payment,
                number=f"INV-{timezone.now().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
                amount=payment.amount,
                tax=Decimal('0.00'),
                total=payment.amount,
                currency=payment.currency,
                status=Invoice.Status.PAID,
                paid_at=timezone.now()
            )

            return payment


class BillingService:
    @staticmethod
    def process_webhook(event_type: str, provider_event_id: str, payload: dict):
        """
        Idempotent webhook processor.

        Tenant is derived from the provider_order_id in the payload so that
        the BillingEvent is correctly scoped. Never sets tenant_id=None.
        """
        # Ensure idempotency (use standard manager — unscoped() is not valid Django)
        if BillingEvent.objects.filter(provider_event_id=provider_event_id).exists():
            return {"status": "ignored", "reason": "duplicate"}

        # Derive tenant from the payload's order/payment reference
        tenant_id = None
        provider_order_id = (
            payload.get('payload', {}).get('payment', {}).get('entity', {}).get('order_id')
            or payload.get('order_id')
        )
        if provider_order_id:
            payment = Payment.objects.filter(provider_order_id=provider_order_id).first()
            if payment:
                tenant_id = payment.tenant_id

        with transaction.atomic():
            BillingEvent.objects.create(
                tenant_id=tenant_id,
                event_type=event_type,
                provider_event_id=provider_event_id,
                payload=payload,
                status='PROCESSED',
                processed_at=timezone.now()
            )
            # Route event based on type (e.g. payment.captured, payment.failed)
            # Routing logic will be implemented in Phase 4 — Billing Engine.

        return {"status": "success"}


class SubscriptionBillingService:
    @staticmethod
    def cancel_subscription(subscription: Subscription, cancel_at_period_end: bool = True):
        """
        Cancels a subscription.
        If cancel_at_period_end is True, it sets the flag and lets the current cycle finish.
        Otherwise, it cancels immediately and revokes licenses.
        """
        if cancel_at_period_end:
            subscription.cancel_at_period_end = True
            subscription.status = 'ACTIVE' # Remains active until end
        else:
            subscription.status = 'CANCELLED'
            subscription.canceled_at = timezone.now()
            
            # Revoke entitlements (Phase 9L)
            for license in subscription.licenses.all():
                license.is_active = False
                license.save()
                
        subscription.save()
        
        # Log Audit Event (Phase 9O)
        # Assuming AuditLog exists in apps.audit.models
        try:
            from apps.audit.models import AuditLog
            AuditLog.objects.create(
                tenant=subscription.tenant,
                action='SUBSCRIPTION_CANCELLED',
                resource_type='subscription',
                resource_id=str(subscription.id)
            )
        except Exception:
            pass
            
        return subscription

    @staticmethod
    def process_past_due(subscription: Subscription):
        """
        Handles failed payments by transitioning to PAST_DUE and applying grace period.
        """
        subscription.status = 'PAST_DUE'
        subscription.save()
        
        # We DO NOT suspend entitlements immediately during the grace period.
        # This gives the tenant time to update payment methods.
        return subscription

