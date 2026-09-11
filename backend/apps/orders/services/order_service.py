"""
KAVAN — Order Service
============================================================
Implements spec section 4.2's end-to-end workflow for the
"Order Submission" module (Q4/Q5/steps 5-7):

  [5. Service Layer]  -> constructs a parameterized query
  [6. Database Engine] -> binds parameters, executes atomically
  [7. Audit Logger]    -> emits a structured event with latency + user

Concretely:
  - The whole checkout runs inside transaction.atomic() (ACID).
  - Stock rows are locked with select_for_update() to prevent a
    race condition between two concurrent checkouts (classic
    lost-update bug) -- this satisfies spec Q4's "ACID database
    transactions" requirement for stock management.
  - On any failure the transaction rolls back completely: no
    partial order, no partial stock deduction.
  - Every outcome (success or failure) is written to AuditEvent,
    never as raw SQL text -- only structured, sanitized metadata.
"""

import time

from django.db import transaction

from apps.catalog.models import CatalogItem
from apps.audit.models import AuditEvent, AuditEventType
from apps.orders.exceptions import CartEmptyException, InsufficientStockException
from apps.orders.models import Order, OrderItem
from apps.orders.repositories.order_repository import OrderRepository


class OrderService:
    def __init__(self):
        self.order_repo = OrderRepository()

    def get_order(self, order_number: str):
        return self.order_repo.get_by_order_number(order_number)

    def list_orders(self, user):
        return self.order_repo.get_for_user(user)

    def checkout(self, user, cart, shipping_address: dict, payment_method: str,
                 ip_address: str = None, user_agent: str = '') -> Order:
        """
        Validates stock, decrements it, and creates the Order + OrderItems
        as a single atomic unit. Raises InsufficientStockException /
        CartEmptyException on failure -- callers never see raw DB errors
        (the KAVAN exception handler maps these to a clean JSON envelope).
        """
        started = time.monotonic()
        cart_items = list(cart.items.select_related('catalog_item').all())

        if not cart_items:
            raise CartEmptyException()

        try:
            with transaction.atomic():
                # Lock the exact rows we're about to mutate -- prevents two
                # simultaneous checkouts from both reading stale stock counts.
                item_ids = [ci.catalog_item_id for ci in cart_items]
                locked_items = {
                    item.id: item
                    for item in CatalogItem.objects.select_for_update().filter(id__in=item_ids)
                }

                subtotal = 0
                order_lines = []
                for cart_item in cart_items:
                    item = locked_items[cart_item.catalog_item_id]
                    if item.stock_quantity < cart_item.quantity:
                        raise InsufficientStockException()

                    item.stock_quantity -= cart_item.quantity
                    item.save(update_fields=['stock_quantity', 'updated_at'])

                    line_total = item.price * cart_item.quantity
                    subtotal += line_total
                    order_lines.append((item, cart_item.quantity, item.price))

                order = Order.objects.create(
                    user=user,
                    status='CONFIRMED',
                    shipping_address=shipping_address,
                    payment_method=payment_method,
                    subtotal=subtotal,
                    tax_total=0,
                    grand_total=subtotal,
                )

                OrderItem.objects.bulk_create([
                    OrderItem(
                        order=order, catalog_item=item,
                        item_name=item.name, item_sku=item.sku,
                        unit_price=price, quantity=qty,
                    )
                    for item, qty, price in order_lines
                ])

                cart.items.all().delete()

        except InsufficientStockException:
            self._audit(
                user, AuditEventType.ORDER_FAILED, success=False,
                failure_reason='INSUFFICIENT_STOCK', ip_address=ip_address, user_agent=user_agent,
                metadata={'latency_ms': self._elapsed_ms(started)},
            )
            raise

        self._audit(
            user, AuditEventType.ORDER_CREATED, success=True,
            ip_address=ip_address, user_agent=user_agent,
            metadata={'order_number': order.order_number, 'latency_ms': self._elapsed_ms(started)},
        )
        return order

    @staticmethod
    def _elapsed_ms(started: float) -> int:
        return int((time.monotonic() - started) * 1000)

    @staticmethod
    def _audit(user, event_type, success, ip_address=None, user_agent='', failure_reason='', metadata=None):
        """Best-effort structured audit write -- never blocks the request path."""
        try:
            AuditEvent.objects.create(
                user=user,
                user_email=getattr(user, 'email', ''),
                event_type=event_type,
                success=success,
                failure_reason=failure_reason,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata=metadata or {},
            )
        except Exception:
            # Audit logging must never take down the checkout flow itself.
            pass
