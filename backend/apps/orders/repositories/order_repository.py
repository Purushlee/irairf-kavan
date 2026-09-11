from common.repositories.base_repository import BaseRepository
from apps.orders.models import Cart, CartItem, Order, OrderItem


class CartRepository(BaseRepository):
    model = Cart

    @classmethod
    def get_or_create_for_user(cls, user) -> Cart:
        cart, _ = cls.model.objects.get_or_create(user=user)
        return cart


class CartItemRepository(BaseRepository):
    model = CartItem


class OrderRepository(BaseRepository):
    model = Order

    @classmethod
    def get_by_order_number(cls, order_number: str):
        return cls.get_queryset().filter(order_number=order_number).first()

    @classmethod
    def get_for_user(cls, user):
        return cls.get_queryset().filter(user=user).order_by('-created_at')


class OrderItemRepository(BaseRepository):
    model = OrderItem
