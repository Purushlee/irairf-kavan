from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.billing.views import CheckoutView, RazorpayWebhookView, InvoiceViewSet, PaymentViewSet

app_name = 'billing'

router = DefaultRouter()
router.register(r'invoices', InvoiceViewSet, basename='invoice')
router.register(r'payments', PaymentViewSet, basename='payment')

urlpatterns = [
    path('checkout/', CheckoutView.as_view(), name='checkout'),
    path('webhooks/razorpay/', RazorpayWebhookView.as_view(), name='webhook-razorpay'),
    path('', include(router.urls)),
]
