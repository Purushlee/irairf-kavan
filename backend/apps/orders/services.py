from django.db import transaction
from django.utils import timezone
from apps.orders.models import Order, OrderStatus
from apps.billing.services import PaymentService
from config.exceptions.business import BusinessRuleException
from common.tenant.context import get_current_tenant


class OrderService:
    @staticmethod
    @transaction.atomic
    def checkout_cart(cart):
        tenant = get_current_tenant()
        if not tenant:
            raise BusinessRuleException("Tenant context required for order checkout.")

        if not cart.items.exists():
            raise BusinessRuleException("Cart is empty.")

        subtotal = cart.subtotal
        tax_total = subtotal * 0.18  # 18% GST (Example)
        grand_total = subtotal + tax_total

        order = Order.objects.create(
            tenant_admin=cart.tenant_admin,
            tenant=tenant,
            subtotal=subtotal,
            tax_total=tax_total,
            grand_total=grand_total,
            status=OrderStatus.PENDING
        )

        for cart_item in cart.items.all():
            order.items.create(
                catalog_item=cart_item.catalog_item,
                item_name=cart_item.catalog_item.name,
                item_sku=cart_item.catalog_item.sku,
                unit_price=cart_item.catalog_item.price,
                quantity=cart_item.quantity
            )

        # Clear cart
        cart.items.all().delete()

        # Integrate with Billing Payment Service
        try:
            payment = PaymentService.initialize_checkout(
                amount=float(grand_total),
                currency=order.currency,
                description=f"Order {order.order_number}",
                customer_email=cart.tenant_admin.email,
                metadata={"order_id": str(order.id)}
            )
            order.payment = payment
            order.save(update_fields=['payment'])
        except Exception as e:
            order.status = OrderStatus.FAILED
            order.failure_reason = str(e)
            order.save(update_fields=['status', 'failure_reason'])
            raise BusinessRuleException(f"Payment Initialization Failed: {e}")

        return order

    @staticmethod
    @transaction.atomic
    def process_order_payment_success(order):
        if order.status != OrderStatus.PENDING:
            return order
        
        order.status = OrderStatus.CONFIRMED
        order.save(update_fields=['status', 'updated_at'])
        # You would typically trigger dispatch emails / provisioning here
        return order
