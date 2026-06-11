from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views import View
from django.core.mail import send_mail
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator

# DRF Imports
from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Patient, Doctor, DoctorRating
from .forms import UserRegisterForm, UserUpdateForm, PatientProfileForm, DoctorProfileForm, DoctorRatingForm
from .serializers import UserSerializer, PatientSerializer, DoctorSerializer, DoctorRatingSerializer, UserRegisterSerializer

User = get_user_model()

# ==========================================
# WEB VIEWS (TEMPLATES)
# ==========================================

class PatientDoctorRegisterView(View):
    template_name = 'accounts/register.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard')
        form = UserRegisterForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Send verification email mock
            current_site = get_current_site(request)
            mail_subject = 'Verify your Healthcare Account'
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            activation_link = f"http://{current_site.domain}/accounts/verify/{uid}/{token}/"
            
            message = f"Hi {user.username},\n\nPlease click the link below to verify your email and activate your account:\n{activation_link}\n\nThank you!"
            
            # Sending via Django's SMTP / Console backend
            try:
                send_mail(
                    mail_subject,
                    message,
                    'no-reply@healthcare.com',
                    [user.email],
                    fail_silently=False,
                )
                messages.success(request, 'Registration successful! A verification email has been sent to your inbox.')
            except Exception as e:
                messages.warning(request, f'Registration successful, but email notification failed: {e}')
                
            return redirect('login')
        return render(request, self.template_name, {'form': form})


class ActivateAccountView(View):
    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None

        if user is not None and default_token_generator.check_token(user, token):
            user.is_active = True
            user.save()
            messages.success(request, 'Your email has been verified! You can now log in.')
            return redirect('login')
        else:
            messages.error(request, 'The verification link is invalid or has expired.')
            return render(request, 'accounts/verify_email.html')


class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        # Dynamically redirect user based on their role
        user = self.request.user
        if user.role == 'admin' or user.is_superuser:
            return reverse_lazy('admin_analytics')
        elif user.role == 'doctor':
            return reverse_lazy('doctor_dashboard')
        else:
            return reverse_lazy('patient_dashboard')


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('index')


@login_required
def profile_view(request):
    user = request.user
    patient = None
    doctor = None
    p_form = None
    d_form = None

    u_form = UserUpdateForm(instance=user)

    if user.role == 'patient':
        patient = getattr(user, 'patient_profile', None)
        if not patient:
            patient = Patient.objects.create(user=user, full_name=user.get_full_name() or user.username, email=user.email)
        
        if request.method == 'POST':
            u_form = UserUpdateForm(request.POST, instance=user)
            p_form = PatientProfileForm(request.POST, request.FILES, instance=patient)
            if u_form.is_valid() and p_form.is_valid():
                u_form.save()
                p_form.save()
                messages.success(request, "Patient profile updated successfully!")
                return redirect('profile')
        else:
            p_form = PatientProfileForm(instance=patient)
            
    elif user.role == 'doctor':
        doctor = getattr(user, 'doctor_profile', None)
        if not doctor:
            doctor = Doctor.objects.create(
                user=user,
                name=user.get_full_name() or user.username,
                email=user.email,
                specialization="General",
                qualification="MBBS",
                experience=1,
                hospital="City Clinic",
                consultation_fee=30.0
            )
            
        if request.method == 'POST':
            u_form = UserUpdateForm(request.POST, instance=user)
            d_form = DoctorProfileForm(request.POST, request.FILES, instance=doctor)
            if u_form.is_valid() and d_form.is_valid():
                u_form.save()
                d_form.save()
                messages.success(request, "Doctor profile updated successfully!")
                return redirect('profile')
        else:
            d_form = DoctorProfileForm(instance=doctor)
            
    else: # Admin profile editing
        if request.method == 'POST':
            u_form = UserUpdateForm(request.POST, instance=user)
            if u_form.is_valid():
                u_form.save()
                messages.success(request, "Admin settings updated!")
                return redirect('profile')

    context = {
        'u_form': u_form,
        'p_form': p_form,
        'd_form': d_form,
        'role': user.role
    }
    return render(request, 'accounts/profile.html', context)


# ==========================================
# REST API VIEWS (DRF)
# ==========================================

class APIRegisterView(generics.CreateAPIView):
    serializer_class = UserRegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Issue JWT tokens
        refresh = RefreshToken.for_user(user)
        return Response({
            "user": UserSerializer(user).data,
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)


class APIProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.user.role == 'doctor':
            return DoctorSerializer
        return PatientSerializer

    def get_object(self):
        user = self.request.user
        if user.role == 'doctor':
            return user.doctor_profile
        return user.patient_profile


class APIDoctorRatingViewSet(viewsets.ModelViewSet):
    serializer_class = DoctorRatingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Can filter ratings by doctor ID
        doctor_id = self.request.query_params.get('doctor_id')
        if doctor_id:
            return DoctorRating.objects.filter(doctor_id=doctor_id)
        return DoctorRating.objects.all()

    def perform_create(self, serializer):
        # Link the logged-in user's patient profile
        patient = self.request.user.patient_profile
        serializer.save(patient=patient)
