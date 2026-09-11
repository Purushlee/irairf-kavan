from rest_framework import serializers

from apps.catalog.api.serializers import CatalogItemSerializer
from apps.orders.models import Cart, CartItem, Order, OrderItem


class CartItemSerializer(serializers.ModelSerializer):
    catalog_item_details = CatalogItemSerializer(source='catalog_item', read_only=True)
    line_total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'catalog_item', 'catalog_item_details', 'quantity', 'line_total']


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Cart
        fields = ['id', 'items', 'subtotal', 'updated_at']


class AddCartItemSerializer(serializers.Serializer):
    catalog_item_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, default=1)


class UpdateCartItemSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)


class CheckoutSerializer(serializers.Serializer):
    """Mirrors spec Q5's Order Submission input contract."""
    shipping_address = serializers.JSONField()
    payment_method = serializers.CharField(max_length=64)


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'item_name', 'item_sku', 'unit_price', 'quantity', 'line_total']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'status', 'shipping_address', 'payment_method',
            'subtotal', 'tax_total', 'grand_total', 'currency', 'items', 'created_at',
        ]
        read_only_fields = fields
