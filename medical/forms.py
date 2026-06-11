from django import forms
from .models import Appointment, Prescription, HealthReport, Disease, Medicine
from accounts.models import Doctor

class AppointmentBookForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['doctor', 'appointment_date', 'appointment_time', 'remarks']
        widgets = {
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'appointment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'appointment_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe your symptoms or reason for visit...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Load only doctors in dropdown
        self.fields['doctor'].queryset = Doctor.objects.all()


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ['appointment', 'medicines', 'notes']
        widgets = {
            'appointment': forms.Select(attrs={'class': 'form-select'}),
            'medicines': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': '[{"name": "Paracetamol", "dosage": "500mg", "frequency": "Twice daily", "duration": "5 days"}]'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Extra instructions like rest, diet, etc...'}),
        }

    def __init__(self, *args, **kwargs):
        doctor = kwargs.pop('doctor', None)
        super().__init__(*args, **kwargs)
        if doctor:
            # Only allow prescribing for approved appointments with the specific doctor
            self.fields['appointment'].queryset = Appointment.objects.filter(doctor=doctor, status='approved')


class HealthReportUploadForm(forms.ModelForm):
    class Meta:
        model = HealthReport
        fields = ['report_name', 'report_file']
        widgets = {
            'report_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Blood Test Report'}),
            'report_file': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf'}),
        }
        
    def clean_report_file(self):
        file = self.cleaned_data.get('report_file')
        if file:
            if not file.name.endswith('.pdf'):
                raise forms.ValidationError("Only PDF files are supported.")
        return file

