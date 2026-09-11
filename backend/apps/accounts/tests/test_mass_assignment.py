from tests.mixins import SecurityTestCaseMixin
from django.urls import reverse
from apps.authentication.models import User

class MassAssignmentTests(SecurityTestCaseMixin):
    def test_tenant_admin_cannot_assign_user_to_another_tenant(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-list')
        
        # Admin A tries to create a user but supplies Tenant B's ID
        response = self.client.post(url, data={
            "email": "hacker@test.com",
            "password": "Password123!",
            "role": "DEVELOPER",
            "tenant_id": str(self.tenant_b.id)
        }, format='json')
        
        # Even if the creation succeeds, the tenant_id should be ignored or forced to Tenant A
        if response.status_code == 201:
            user = User.objects.get(email="hacker@test.com")
            self.assertEqual(
                str(user.tenant_id), str(self.tenant_a.id), 
                "Tenant Admin successfully assigned a user to a different tenant via mass assignment!"
            )
        else:
            # If it's a validation error or 403, that's also acceptable
            pass

    def test_super_admin_can_assign_user_to_specific_tenant(self):
        self.authenticate(self.super_admin)
        url = reverse('api_v1:user-list')
        
        response = self.client.post(url, data={
            "email": "legit@gamps.com",
            "password": "Password123!",
            "role": "DEVELOPER",
            "tenant_id": str(self.tenant_b.id)
        }, format='json')
        
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="legit@gamps.com")
        self.assertEqual(str(user.tenant_id), str(self.tenant_b.id))

    def test_tenant_admin_cannot_move_existing_user_to_another_tenant(self):
        self.authenticate(self.admin_a)
        url = reverse('api_v1:user-detail', args=[self.dev_a.id])
        
        response = self.client.patch(url, data={
            "tenant_id": str(self.tenant_b.id)
        }, format='json')
        
        self.dev_a.refresh_from_db()
        self.assertEqual(str(self.dev_a.tenant_id), str(self.tenant_a.id), "Tenant Admin moved a user to another tenant!")
