from apps.catalog.models import CatalogItem
from apps.orders.exceptions import InvalidQuantityException, CatalogItemUnavailableException
from apps.orders.models import Cart, CartItem
from apps.orders.repositories.order_repository import CartRepository, CartItemRepository


class CartService:
    def __init__(self):
        self.cart_repo = CartRepository()
        self.cart_item_repo = CartItemRepository()

    def get_cart(self, user) -> Cart:
        return self.cart_repo.get_or_create_for_user(user)

    def add_item(self, user, catalog_item_id: str, quantity: int = 1) -> Cart:
        if quantity < 1:
            raise InvalidQuantityException()

        item = CatalogItem.objects.filter(id=catalog_item_id, is_active=True).first()
        if item is None:
            raise CatalogItemUnavailableException()

        cart = self.get_cart(user)
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart, catalog_item=item, defaults={'quantity': quantity},
        )
        if not created:
            cart_item.quantity += quantity
            cart_item.save(update_fields=['quantity', 'updated_at'])

        return cart

    def update_item_quantity(self, user, catalog_item_id: str, quantity: int) -> Cart:
        if quantity < 1:
            raise InvalidQuantityException()

        cart = self.get_cart(user)
        cart_item = cart.items.filter(catalog_item_id=catalog_item_id).first()
        if cart_item:
            cart_item.quantity = quantity
            cart_item.save(update_fields=['quantity', 'updated_at'])
        return cart

    def remove_item(self, user, catalog_item_id: str) -> Cart:
        cart = self.get_cart(user)
        cart.items.filter(catalog_item_id=catalog_item_id).delete()
        return cart

    def clear(self, cart: Cart) -> None:
        cart.items.all().delete()
