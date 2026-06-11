from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Avg

class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('doctor', 'Doctor'),
        ('patient', 'Patient'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='patient')
    email = models.EmailField(unique=True)

    # Ensure email is unique and used for authentication if desired
    # For flexibility, we will use default username authentication but enforce unique emails.
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class Patient(models.Model):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )
    BLOOD_GROUPS = (
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='patient_profile')
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True, null=True)
    age = models.PositiveIntegerField(blank=True, null=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, null=True)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    profile_photo = models.ImageField(upload_to='profiles/patients/', blank=True, null=True)
    profile_photo_base64 = models.TextField(blank=True, null=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True, null=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True, null=True)
    health_risk_score = models.PositiveIntegerField(default=0) # Health score from 0-100

    def save(self, *args, **kwargs):
        # Convert uploaded profile photo to base64 for persistent serverless rendering
        if self.profile_photo:
            try:
                import base64
                self.profile_photo.open()
                data = self.profile_photo.read()
                self.profile_photo_base64 = base64.b64encode(data).decode('utf-8')
            except Exception:
                pass
        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name or self.user.username


class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    name = models.CharField(max_length=150)
    email = models.EmailField()
    license_number = models.CharField(max_length=50, blank=True, null=True)
    is_approved = models.BooleanField(default=True)
    specialization = models.CharField(max_length=100)
    qualification = models.CharField(max_length=200)
    experience = models.PositiveIntegerField(help_text="Years of experience")
    hospital = models.CharField(max_length=200)
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2)
    available_days = models.CharField(
        max_length=200, 
        help_text="Comma-separated days of availability (e.g. Monday, Wednesday, Friday)",
        default="Monday, Tuesday, Wednesday, Thursday, Friday"
    )
    available_time_start = models.TimeField()
    available_time_end = models.TimeField()
    rating = models.FloatField(default=0.0)
    signature_image = models.ImageField(upload_to='signatures/doctors/', blank=True, null=True)
    signature_base64 = models.TextField(blank=True, null=True)

    def save(self, *args, **kwargs):
        # Convert uploaded signature image to base64 for persistent serverless rendering
        if self.signature_image:
            try:
                import base64
                self.signature_image.open()
                data = self.signature_image.read()
                self.signature_base64 = base64.b64encode(data).decode('utf-8')
            except Exception:
                pass
        super().save(*args, **kwargs)

    def update_average_rating(self):
        avg_rating = self.ratings.aggregate(Avg('rating'))['rating__avg']
        self.rating = round(avg_rating, 1) if avg_rating else 0.0
        super().save(update_fields=['rating'])

    def __str__(self):
        return f"Dr. {self.name} ({self.specialization})"


class DoctorRating(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='ratings')
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    review_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('doctor', 'patient') # A patient can review a doctor once

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.doctor.update_average_rating()

    def delete(self, *args, **kwargs):
        doctor = self.doctor
        super().delete(*args, **kwargs)
        doctor.update_average_rating()

    def __str__(self):
        return f"{self.patient} -> {self.doctor} ({self.rating}★)"
