from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Patient, Doctor, DoctorRating

class UserRegisterForm(UserCreationForm):
    role = forms.ChoiceField(
        choices=(('patient', 'Patient'), ('doctor', 'Doctor')),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text="Register as a Doctor or Patient"
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'})
    )
    full_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'John Doe'})
    )
    
    # Doctor Professional Fields
    license_number = forms.CharField(
        required=False,
        label="Medical License Number",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. LIC-123456-US'})
    )
    specialization = forms.CharField(
        required=False,
        label="Specialization Area",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Cardiology'})
    )
    qualification = forms.CharField(
        required=False,
        label="Medical Qualifications",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. MBBS, MD'})
    )
    experience = forms.IntegerField(
        required=False,
        label="Years of Clinical Experience",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 8', 'min': 0})
    )
    hospital = forms.CharField(
        required=False,
        label="Affiliated Hospital / Clinic",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. City General Hospital'})
    )
    consultation_fee = forms.DecimalField(
        required=False,
        label="Consultation Fee (USD)",
        max_digits=8,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 75.00', 'min': 0})
    )
    available_days = forms.CharField(
        required=False,
        label="Available Days",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Monday, Tuesday, Thursday'})
    )
    available_time_start = forms.TimeField(
        required=False,
        label="Shift Start Time",
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )
    available_time_end = forms.TimeField(
        required=False,
        label="Shift End Time",
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('role', 'email')

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        if role == 'doctor':
            doc_fields = [
                'license_number', 'specialization', 'qualification',
                'experience', 'hospital', 'consultation_fee',
                'available_days', 'available_time_start', 'available_time_end'
            ]
            for f in doc_fields:
                val = cleaned_data.get(f)
                if val is None or (isinstance(val, str) and not val.strip()):
                    self.add_error(f, "This field is required for Doctor registration.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = self.cleaned_data['role']
        if commit:
            user.save()
            # Automatically build empty Profile
            full_name = self.cleaned_data['full_name']
            if user.role == 'patient':
                Patient.objects.create(user=user, full_name=full_name, email=user.email)
            elif user.role == 'doctor':
                Doctor.objects.create(
                    user=user,
                    name=full_name,
                    email=user.email,
                    license_number=self.cleaned_data['license_number'],
                    specialization=self.cleaned_data['specialization'],
                    qualification=self.cleaned_data['qualification'],
                    experience=self.cleaned_data['experience'],
                    hospital=self.cleaned_data['hospital'],
                    consultation_fee=self.cleaned_data['consultation_fee'],
                    available_days=self.cleaned_data['available_days'],
                    available_time_start=self.cleaned_data['available_time_start'],
                    available_time_end=self.cleaned_data['available_time_end'],
                    is_approved=False # starts as unapproved!
                )
        return user


class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }


class PatientProfileForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ['full_name', 'phone', 'age', 'gender', 'blood_group', 'address', 'profile_photo', 'emergency_contact_name', 'emergency_contact_phone']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'age': forms.NumberInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'blood_group': forms.Select(attrs={'class': 'form-select'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'profile_photo': forms.FileInput(attrs={'class': 'form-control'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
        }


class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ['name', 'specialization', 'qualification', 'experience', 'hospital', 'consultation_fee', 'available_days', 'available_time_start', 'available_time_end', 'signature_image']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'specialization': forms.TextInput(attrs={'class': 'form-control'}),
            'qualification': forms.TextInput(attrs={'class': 'form-control'}),
            'experience': forms.NumberInput(attrs={'class': 'form-control'}),
            'hospital': forms.TextInput(attrs={'class': 'form-control'}),
            'consultation_fee': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'available_days': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Monday, Wednesday, Friday'}),
            'available_time_start': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'available_time_end': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'signature_image': forms.FileInput(attrs={'class': 'form-control'}),
        }


class DoctorRatingForm(forms.ModelForm):
    class Meta:
        model = DoctorRating
        fields = ['rating', 'review_text']
        widgets = {
            'rating': forms.Select(choices=[(i, f"{i} Star{'s' if i > 1 else ''}") for i in range(1, 6)], attrs={'class': 'form-select'}),
            'review_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Share your consultation experience...'}),
        }
