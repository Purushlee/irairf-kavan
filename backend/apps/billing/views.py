import logging
from rest_framework import viewsets, views, status, permissions
from rest_framework.response import Response
from rest_framework.decorators import action
from django.conf import settings
from django.shortcuts import get_object_or_404

from apps.billing.models import Payment, Invoice
from apps.billing.serializers import (
    PaymentSerializer, InvoiceSerializer, CheckoutRequestSerializer, CheckoutResponseSerializer
)
from apps.billing.services import PaymentService, BillingService
from apps.billing.providers import RazorpayProvider
from apps.products.models import ProductPlan
from common.tenant.permissions import IsTenantAdmin

logger = logging.getLogger(__name__)

class CheckoutView(views.APIView):
    """
    Initiate checkout for a product plan.
    """
    permission_classes = [permissions.IsAuthenticated, IsTenantAdmin]

    def post(self, request, *args, **kwargs):
        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        plan_id = serializer.validated_data['plan_id']
        plan = get_object_or_404(ProductPlan.objects.all(), id=plan_id)
        
        try:
            checkout_data = PaymentService.initialize_checkout(plan)
            response_serializer = CheckoutResponseSerializer(checkout_data)
            return Response(response_serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Checkout error: {str(e)}")
            return Response({"error": "Failed to initialize checkout."}, status=status.HTTP_400_BAD_REQUEST)


class RazorpayWebhookView(views.APIView):
    """
    Secure webhook endpoint for Razorpay events.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        payload = request.body.decode('utf-8')
        signature = request.META.get('HTTP_X_RAZORPAY_SIGNATURE', '')
        secret = getattr(settings, 'RAZORPAY_WEBHOOK_SECRET', 'test_secret')

        provider = RazorpayProvider()
        if not provider.verify_signature(payload, signature, secret):
            return Response({"error": "Invalid signature"}, status=status.HTTP_400_BAD_REQUEST)

        # Parse JSON
        import json
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return Response({"error": "Invalid JSON"}, status=status.HTTP_400_BAD_REQUEST)

        event_type = data.get('event')
        provider_event_id = request.META.get('HTTP_X_RAZORPAY_EVENT_ID', data.get('id', ''))

        # Idempotent processing
        BillingService.process_webhook(event_type, provider_event_id, data)

        return Response({"status": "ok"}, status=status.HTTP_200_OK)


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Tenant billing history and invoices.
    """
    serializer_class = InvoiceSerializer
    permission_classes = [permissions.IsAuthenticated, IsTenantAdmin]

    def get_queryset(self):
        return Invoice.objects.all()


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Tenant payment history.
    """
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated, IsTenantAdmin]

    def get_queryset(self):
        return Payment.objects.all()
