"""
KAVAN — Cart & Order API Views
============================================================
Implements spec Q5's Order Submission contract:

  POST /api/v1/orders/checkout/
    Input:  { cart items (implicit, server-side) via user's Cart,
              shipping_address, payment_method }
    Output: HTTP 201 Created -> order receipt, total price breakdown,
            order status.  HTTP 409 -> INSUFFICIENT_STOCK.

All views require JWT auth (IsAuthenticated). Orders are always
scoped to request.user -- a user can never read or act on another
user's cart or order (Broken Access Control mitigation, spec 1.2).
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.orders.api.serializers import (
    AddCartItemSerializer, CartSerializer, CheckoutSerializer,
    OrderSerializer, UpdateCartItemSerializer,
)
from apps.orders.services.cart_service import CartService
from apps.orders.services.order_service import OrderService


def _client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


class CartAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = CartService()

    @extend_schema(summary="Get the current user's cart")
    def get(self, request):
        cart = self.service.get_cart(request.user)
        return Response({'success': True, 'data': CartSerializer(cart).data})

    @extend_schema(summary="Add an item to the cart", request=AddCartItemSerializer)
    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = self.service.add_item(
            request.user,
            str(serializer.validated_data['catalog_item_id']),
            serializer.validated_data['quantity'],
        )
        return Response({'success': True, 'data': CartSerializer(cart).data}, status=status.HTTP_201_CREATED)


class CartItemAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = CartService()

    @extend_schema(summary="Update quantity of a cart line item", request=UpdateCartItemSerializer)
    def patch(self, request, catalog_item_id):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = self.service.update_item_quantity(
            request.user, str(catalog_item_id), serializer.validated_data['quantity'],
        )
        return Response({'success': True, 'data': CartSerializer(cart).data})

    @extend_schema(summary="Remove a line item from the cart")
    def delete(self, request, catalog_item_id):
        cart = self.service.remove_item(request.user, str(catalog_item_id))
        return Response({'success': True, 'data': CartSerializer(cart).data})


class CheckoutAPIView(APIView):
    """Spec Q5 'Order Submission' -- transactional, stock-safe checkout."""

    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.cart_service = CartService()
        self.order_service = OrderService()

    @extend_schema(summary="Checkout the current cart into a confirmed order", request=CheckoutSerializer)
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cart = self.cart_service.get_cart(request.user)
        order = self.order_service.checkout(
            user=request.user,
            cart=cart,
            shipping_address=serializer.validated_data['shipping_address'],
            payment_method=serializer.validated_data['payment_method'],
            ip_address=_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
        )
        return Response({'success': True, 'data': OrderSerializer(order).data}, status=status.HTTP_201_CREATED)


class OrderListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = OrderService()

    @extend_schema(summary="List the current user's orders")
    def get(self, request):
        orders = self.service.list_orders(request.user)
        return Response({'success': True, 'data': OrderSerializer(orders, many=True).data})


class OrderDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = OrderService()

    @extend_schema(summary="Get a single order by order number")
    def get(self, request, order_number):
        order = self.service.get_order(order_number)
        if order is None or order.user_id != request.user.id:
            return Response({'success': False, 'message': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'success': True, 'data': OrderSerializer(order).data})
