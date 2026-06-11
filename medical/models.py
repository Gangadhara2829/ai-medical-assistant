from django.db import models
from accounts.models import Patient, Doctor

class Disease(models.Model):
    disease_name = models.CharField(max_length=150, unique=True)
    description = models.TextField()
    symptoms = models.TextField(help_text="JSON representation or text description of associated symptoms")
    precautions = models.TextField(help_text="JSON or comma-separated precautions")
    treatment = models.TextField()

    def __str__(self):
        return self.disease_name


class Medicine(models.Model):
    medicine_name = models.CharField(max_length=150, unique=True)
    manufacturer = models.CharField(max_length=150)
    dosage = models.CharField(max_length=100)
    usage = models.TextField()
    side_effects = models.TextField(blank=True, null=True)
    precautions = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.medicine_name


class Appointment(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='appointments')
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    remarks = models.TextField(blank=True, null=True)
    telemedicine_link = models.URLField(max_length=500, blank=True, null=True)

    def save(self, *args, **kwargs):
        # Generate dynamic Jitsi Video Consultation link if approved
        if self.status == 'approved' and not self.telemedicine_link:
            room_name = f"health-consult-{self.pk}-{self.appointment_date.strftime('%Y%m%d')}"
            self.telemedicine_link = f"https://meet.jit.si/{room_name}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient} & Dr. {self.doctor.name} - {self.appointment_date} @ {self.appointment_time}"


class Prescription(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='prescription')
    medicines = models.TextField(help_text="JSON serialized list of dictionaries: [{'name': 'Drug', 'dosage': '10mg', 'frequency': 'Daily', 'duration': '5 days'}, ...]")
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Prescription for {self.appointment.patient} by Dr. {self.appointment.doctor.name}"


class MedicalHistory(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='medical_histories')
    disease = models.CharField(max_length=150)
    treatment = models.TextField()
    report_file = models.FileField(upload_to='reports/history/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient} - {self.disease} ({self.created_at.date()})"


class HealthReport(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='health_reports')
    report_name = models.CharField(max_length=200)
    report_file = models.FileField(upload_to='reports/health_reports/')
    extracted_text = models.TextField(blank=True, null=True)
    ai_summary = models.TextField(blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient} - {self.report_name}"
