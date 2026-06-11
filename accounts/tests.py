from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()

class AuthenticationTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = reverse('api_register')
        self.token_url = reverse('token_obtain_pair')
        self.profile_url = reverse('api_profile')
        
        self.patient_data = {
            "username": "testpatient",
            "password": "testpassword123",
            "email": "patient@test.com",
            "role": "patient",
            "full_name": "Test Patient"
        }

    def test_user_registration_api(self):
        """Verify registration endpoint successfully creates user and profiles."""
        response = self.client.post(self.register_url, self.patient_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('tokens', response.data)
        self.assertEqual(User.objects.count(), 1)
        
        user = User.objects.get(username="testpatient")
        self.assertEqual(user.role, 'patient')
        self.assertTrue(hasattr(user, 'patient_profile'))

    def test_jwt_token_acquisition(self):
        """Verify users can acquire JWT Access/Refresh tokens."""
        # Create user
        User.objects.create_user(username="testuser", password="password123", email="user@test.com", role="patient")
        
        response = self.client.post(self.token_url, {
            "username": "testuser",
            "password": "password123"
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_profile_retrieval_api(self):
        """Verify authenticated profile retrieval API works."""
        user = User.objects.create_user(username="testuser", password="password123", email="user@test.com", role="patient")
        from accounts.models import Patient
        Patient.objects.create(user=user, full_name="Test User", email=user.email)
        
        # Authenticate
        self.client.force_authenticate(user=user)
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['full_name'], "Test User")
