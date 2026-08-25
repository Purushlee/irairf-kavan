from django.urls import path

from apps.orders.api.views import (
    CartAPIView, CartItemAPIView, CheckoutAPIView,
    OrderDetailAPIView, OrderListAPIView,
)

app_name = 'orders'

urlpatterns = [
    path('cart/', CartAPIView.as_view(), name='cart'),
    path('cart/items/<uuid:catalog_item_id>/', CartItemAPIView.as_view(), name='cart-item'),
    path('orders/checkout/', CheckoutAPIView.as_view(), name='checkout'),
    path('orders/', OrderListAPIView.as_view(), name='order-list'),
    path('orders/<str:order_number>/', OrderDetailAPIView.as_view(), name='order-detail'),
]
