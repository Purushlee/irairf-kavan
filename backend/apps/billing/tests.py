from django.test import TestCase
from apps.billing.models import BillingCustomer
from apps.tenants.models import Tenant

class BillingTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(name="Test Tenant", slug="test-tenant")

    def test_billing_customer_creation(self):
        customer = BillingCustomer.objects.create(
            tenant=self.tenant,
            provider_customer_id="cust_123",
            email="test@kavan.com"
        )
        self.assertEqual(customer.provider_customer_id, "cust_123")
        self.assertEqual(customer.tenant, self.tenant)
