from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import Patient, Doctor
from medical.models import Appointment, Disease

User = get_user_model()

class ClinicalTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        
        # Create users
        self.patient_user = User.objects.create_user(username="patient1", password="pass", email="p1@test.com", role="patient")
        self.doctor_user = User.objects.create_user(username="doctor1", password="pass", email="d1@test.com", role="doctor")
        
        # Create profiles
        self.patient = Patient.objects.create(user=self.patient_user, full_name="John Patient", email="p1@test.com")
        self.doctor = Doctor.objects.create(
            user=self.doctor_user, 
            name="Jane Doctor", 
            email="d1@test.com",
            specialization="Cardiology",
            qualification="MD",
            experience=10,
            hospital="City Heart Center",
            consultation_fee=150.00,
            available_time_start="09:00:00",
            available_time_end="17:00:00"
        )
        
        # Pre-seed a Disease in DB
        Disease.objects.create(
            disease_name="Influenza (Flu)",
            description="Viral infection affecting respiratory tract.",
            symptoms='["fever", "cough"]',
            precautions='["Stay hydrated", "Rest"]',
            treatment="Antivirals, bed rest"
        )

    def test_appointment_booking(self):
        """Verify patient can book appointment successfully."""
        self.client.force_authenticate(user=self.patient_user)
        booking_url = reverse('api_appointment-list')
        
        data = {
            "doctor": self.doctor.id,
            "appointment_date": "2026-06-15",
            "appointment_time": "10:00:00",
            "remarks": "Frequent coughing"
        }
        
        response = self.client.post(booking_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertEqual(Appointment.objects.first().status, 'pending')

    def test_symptom_prediction_view(self):
        """Verify symptom checker page accepts POST and returns predictions."""
        # Simple template post test
        self.client.force_authenticate(user=self.patient_user)
        prediction_url = reverse('symptom_checker')
        
        # Toggle fever and cough on
        response = self.client.post(prediction_url, {
            "fever": "1",
            "cough": "1"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Check that context holds predictions list
        self.assertIn('predictions', response.context)
        self.assertGreater(len(response.context['predictions']), 0)

    def test_chatbot_api(self):
        """Verify AI Medical chatbot responds to symptom requests."""
        chatbot_url = reverse('api_chatbot')
        
        response = self.client.post(chatbot_url, {
            "message": "Explain what Ibuprofen is used for."
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('reply', response.data)
        self.assertTrue(len(response.data['reply']) > 0)

    def test_analytics_data_api(self):
        """Verify analytics data api works and counts monthly appointments correctly."""
        from datetime import date
        
        # Create admin user
        admin_user = User.objects.create_user(username="admin1", password="pass", email="admin@test.com", role="admin")
        
        # Create an appointment in the current year/month
        current_date = date.today()
        Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=current_date,
            appointment_time="10:00:00",
            status="pending"
        )
        
        # Authenticate as admin
        self.client.force_authenticate(user=admin_user)
        analytics_url = reverse('api_analytics_data')
        
        response = self.client.get(analytics_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify that current month has 1 appointment in data
        current_month = current_date.month
        monthly_appointments = response.data.get('monthly_appointments')
        self.assertIsNotNone(monthly_appointments)
        self.assertEqual(monthly_appointments[current_month - 1], 1)

    def test_download_prescription_pdf_without_signature(self):
        """Verify downloading PDF prescription fallback works when doctor has no signature."""
        from medical.models import Prescription
        import json
        
        appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date="2026-06-15",
            appointment_time="10:00:00",
            status="approved"
        )
        prescription = Prescription.objects.create(
            appointment=appointment,
            medicines=json.dumps([{"name": "Aspirin", "dosage": "100mg", "frequency": "Once daily", "duration": "30 days"}]),
            notes="Rest well"
        )
        
        self.client.force_authenticate(user=self.patient_user)
        pdf_url = reverse('download_prescription', kwargs={'pk': prescription.pk})
        response = self.client.get(pdf_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    def test_download_prescription_pdf_with_signature(self):
        """Verify downloading PDF prescription works when doctor has a signature."""
        from medical.models import Prescription
        from django.core.files.uploadedfile import SimpleUploadedFile
        import json
        
        # Add a dummy signature image to the doctor
        gif_data = b'GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
        self.doctor.signature_image = SimpleUploadedFile('signature.gif', gif_data, content_type='image/gif')
        self.doctor.save()
        
        appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date="2026-06-15",
            appointment_time="10:00:00",
            status="approved"
        )
        prescription = Prescription.objects.create(
            appointment=appointment,
            medicines=json.dumps([{"name": "Aspirin", "dosage": "100mg", "frequency": "Once daily", "duration": "30 days"}]),
            notes="Rest well"
        )
        
        self.client.force_authenticate(user=self.patient_user)
        pdf_url = reverse('download_prescription', kwargs={'pk': prescription.pk})
        response = self.client.get(pdf_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        
        # Cleanup signature file
        if self.doctor.signature_image:
            self.doctor.signature_image.delete(save=False)

