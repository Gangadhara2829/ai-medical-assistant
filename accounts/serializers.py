from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Patient, Doctor, DoctorRating

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'role', 'first_name', 'last_name')


class PatientSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Patient
        fields = '__all__'


class DoctorSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Doctor
        fields = '__all__'


class DoctorRatingSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    
    class Meta:
        model = DoctorRating
        fields = ('id', 'doctor', 'patient', 'patient_name', 'rating', 'review_text', 'created_at')
        read_only_fields = ('patient',)

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value


class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    role = serializers.ChoiceField(choices=(('patient', 'Patient'), ('doctor', 'Doctor')), default='patient')
    full_name = serializers.CharField(required=True)

    class Meta:
        model = User
        fields = ('username', 'password', 'email', 'role', 'full_name')

    def create(self, validated_data):
        username = validated_data['username']
        password = validated_data['password']
        email = validated_data['email']
        role = validated_data['role']
        full_name = validated_data['full_name']
        
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            role=role
        )
        
        # Build profiles
        if role == 'patient':
            Patient.objects.create(user=user, full_name=full_name, email=email)
        elif role == 'doctor':
            Doctor.objects.create(
                user=user,
                name=full_name,
                email=email,
                specialization="General Physician",
                qualification="MBBS",
                experience=1,
                hospital="City Health Hospital",
                consultation_fee=50.0,
                available_days="Monday, Tuesday, Wednesday, Thursday, Friday",
                available_time_start="09:00:00",
                available_time_end="17:00:00",
                is_approved=False
            )
            
        return user
