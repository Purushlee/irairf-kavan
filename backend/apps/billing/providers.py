import abc
import uuid
from decimal import Decimal
from typing import Dict, Any, Optional

import razorpay
from django.conf import settings


class PaymentProviderError(Exception):
    """
    Raised when a payment gateway operation fails.

    NEVER swallow this exception silently. Callers must return a
    proper API error response so that failed payments are never
    treated as successful.
    """
    pass


class PaymentProvider(abc.ABC):
    """
    Abstract interface for payment gateways.
    Ensures business logic is decoupled from specific providers.
    """
    @abc.abstractmethod
    def create_customer(self, name: str, email: str, **kwargs) -> str:
        pass

    @abc.abstractmethod
    def create_order(self, amount: Decimal, currency: str, receipt_id: str, **kwargs) -> Dict[str, Any]:
        pass

    @abc.abstractmethod
    def verify_signature(self, payload: str, signature: str, secret: str) -> bool:
        pass

    @abc.abstractmethod
    def fetch_payment(self, payment_id: str) -> Dict[str, Any]:
        pass

    @abc.abstractmethod
    def refund_payment(self, payment_id: str, amount: Optional[Decimal] = None) -> Dict[str, Any]:
        pass


class RazorpayProvider(PaymentProvider):
    """
    Razorpay integration.

    All methods raise PaymentProviderError on failure.
    No silent fallbacks — every failure must surface as a real error.
    """
    def __init__(self):
        self.key_id = getattr(settings, 'RAZORPAY_KEY_ID', '')
        self.key_secret = getattr(settings, 'RAZORPAY_KEY_SECRET', '')
        if not self.key_id or not self.key_secret:
            raise PaymentProviderError(
                "Razorpay credentials are not configured. "
                "Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET environment variables."
            )
        self.client = razorpay.Client(auth=(self.key_id, self.key_secret))

    def create_customer(self, name: str, email: str, **kwargs) -> str:
        """
        Creates a Razorpay customer. Raises PaymentProviderError on failure.
        """
        try:
            customer = self.client.customer.create({
                "name": name,
                "email": email,
                "fail_existing": "0"
            })
            return customer['id']
        except Exception as e:
            raise PaymentProviderError(f"Razorpay customer creation failed: {e}") from e

    def create_order(self, amount: Decimal, currency: str, receipt_id: str, **kwargs) -> Dict[str, Any]:
        """
        Creates a Razorpay order. Amount is converted to paise/cents.
        Raises PaymentProviderError on failure — never returns a fake order ID.
        """
        amount_in_smallest_unit = int(amount * 100)
        try:
            order = self.client.order.create({
                "amount": amount_in_smallest_unit,
                "currency": currency,
                "receipt": receipt_id,
                "payment_capture": 1
            })
            return order
        except Exception as e:
            raise PaymentProviderError(f"Razorpay order creation failed: {e}") from e

    def verify_signature(self, payload: str, signature: str, secret: str) -> bool:
        """
        Verifies a Razorpay webhook signature.
        Returns False on signature mismatch; raises PaymentProviderError on unexpected errors.
        """
        try:
            return self.client.utility.verify_webhook_signature(payload, signature, secret)
        except razorpay.errors.SignatureVerificationError:
            return False
        except Exception as e:
            raise PaymentProviderError(f"Razorpay signature verification error: {e}") from e

    def fetch_payment(self, payment_id: str) -> Dict[str, Any]:
        """
        Fetches payment details from Razorpay.
        Raises PaymentProviderError on failure — never returns fake 'captured' status.
        """
        try:
            return self.client.payment.fetch(payment_id)
        except Exception as e:
            raise PaymentProviderError(f"Razorpay payment fetch failed for {payment_id}: {e}") from e

    def refund_payment(self, payment_id: str, amount: Optional[Decimal] = None) -> Dict[str, Any]:
        """
        Issues a refund for a payment.
        Raises PaymentProviderError on failure — never returns a fake refund ID.
        """
        data = {}
        if amount:
            data['amount'] = int(amount * 100)
        try:
            return self.client.payment.refund(payment_id, data)
        except Exception as e:
            raise PaymentProviderError(f"Razorpay refund failed for {payment_id}: {e}") from e
