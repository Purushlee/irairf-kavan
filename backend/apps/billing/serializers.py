from rest_framework import serializers
from apps.billing.models import Payment, Invoice, InvoiceLineItem, BillingCustomer


class InvoiceLineItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceLineItem
        fields = ['id', 'description', 'quantity', 'unit_price', 'tax', 'total']


class InvoiceSerializer(serializers.ModelSerializer):
    line_items = InvoiceLineItemSerializer(many=True, read_only=True)

    class Meta:
        model = Invoice
        fields = [
            'id', 'number', 'subscription', 'amount', 'tax', 'total', 
            'currency', 'status', 'pdf_url', 'due_date', 'paid_at', 
            'line_items', 'created_at'
        ]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            'id', 'subscription', 'amount', 'currency', 'status', 
            'provider_payment_id', 'error_message', 'created_at'
        ]


class CheckoutRequestSerializer(serializers.Serializer):
    plan_id = serializers.UUIDField(required=True)


class CheckoutResponseSerializer(serializers.Serializer):
    payment_id = serializers.UUIDField()
    provider_order_id = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField()
    key = serializers.CharField()


class WebhookSerializer(serializers.Serializer):
    pass # Gateway dependent payload structure
