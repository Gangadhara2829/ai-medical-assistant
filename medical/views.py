import os
import json
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Count
from django.core.mail import send_mail

# DRF Imports
from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response

# PDF Parser & Generator
import pypdf
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

# AI Module Imports
from ml_model.load_model import predict_disease
from .models import Disease, Medicine, Appointment, Prescription, MedicalHistory, HealthReport
from accounts.models import Patient, Doctor, DoctorRating
from .forms import AppointmentBookForm, PrescriptionForm, HealthReportUploadForm
from .serializers import (
    DiseaseSerializer, MedicineSerializer, AppointmentSerializer, 
    PrescriptionSerializer, MedicalHistorySerializer, HealthReportSerializer
)

User = get_user_model()

# ==========================================
# DASHBOARD VIEWS
# ==========================================

@login_required
def index_view(request):
    return render(request, 'index.html')


@login_required
def dashboard_router(request):
    user = request.user
    if user.is_superuser or user.role == 'admin':
        return redirect('admin_analytics')
    elif user.role == 'doctor':
        return redirect('doctor_dashboard')
    else:
        return redirect('patient_dashboard')


@login_required
def patient_dashboard(request):
    if request.user.role != 'patient':
        return redirect('dashboard')
        
    patient = get_object_or_404(Patient, user=request.user)
    appointments = Appointment.objects.filter(patient=patient).order_by('-appointment_date', '-appointment_time')[:5]
    prescriptions = Prescription.objects.filter(appointment__patient=patient).order_by('-created_at')[:5]
    reports = HealthReport.objects.filter(patient=patient).order_by('-uploaded_at')[:5]
    history = MedicalHistory.objects.filter(patient=patient).order_by('-created_at')
    
    # Calculate simple health risk score
    risk_score = 15 # base
    if patient.age and patient.age > 50:
        risk_score += 15
    if history.count() > 2:
        risk_score += 20
    # Bound
    patient.health_risk_score = min(risk_score, 100)
    patient.save(update_fields=['health_risk_score'])
    
    # Calculate circle stroke offset: 408.4 - (4.084 * risk_score)
    dashoffset = 408.4 - (4.084 * patient.health_risk_score)
    
    doctors = Doctor.objects.filter(is_approved=True).order_by('-rating')[:4]
    
    context = {
        'patient': patient,
        'appointments': appointments,
        'prescriptions': prescriptions,
        'reports': reports,
        'history': history,
        'doctors': doctors,
        'risk_score': patient.health_risk_score,
        'dashoffset': round(dashoffset, 2)
    }
    return render(request, 'patient/dashboard.html', context)


@login_required
def doctor_dashboard(request):
    if request.user.role != 'doctor':
        return redirect('dashboard')
        
    doctor = get_object_or_404(Doctor, user=request.user)
    appointments = Appointment.objects.filter(doctor=doctor).order_by('-appointment_date', '-appointment_time')
    pending_appointments = appointments.filter(status='pending')
    upcoming_appointments = appointments.filter(status='approved')
    
    context = {
        'doctor': doctor,
        'pending_appointments': pending_appointments,
        'upcoming_appointments': upcoming_appointments,
        'all_appointments': appointments[:10]
    }
    return render(request, 'doctor/dashboard.html', context)


@login_required
def admin_analytics(request):
    if request.user.role != 'admin' and not request.user.is_superuser:
        return redirect('dashboard')
        
    # Standard counts for dashboards
    patient_count = Patient.objects.count()
    doctor_count = Doctor.objects.count()
    appointment_count = Appointment.objects.count()
    medicine_count = Medicine.objects.count()
    
    # Fetch pending doctor approvals
    pending_doctors = Doctor.objects.filter(is_approved=False)
    
    context = {
        'patient_count': patient_count,
        'doctor_count': doctor_count,
        'appointment_count': appointment_count,
        'medicine_count': medicine_count,
        'pending_doctors': pending_doctors,
    }
    return render(request, 'admin/custom_analytics.html', context)


@login_required
def approve_doctor(request, doctor_id):
    if request.user.role != 'admin' and not request.user.is_superuser:
        return redirect('dashboard')
        
    doctor = get_object_or_404(Doctor, id=doctor_id)
    doctor.is_approved = True
    doctor.save()
    
    messages.success(request, f"Dr. {doctor.name} has been successfully verified and approved!")
    return redirect('admin_analytics')


# ==========================================
# SYMPTOM CHECKER & ML MODULE
# ==========================================

class SymptomCheckerPredictionView(View):
    template_name = 'patient/symptom_checker.html'
    
    SYMPTOMS_LIST = [
        {"id": "fever", "name": "Fever"},
        {"id": "cough", "name": "Cough"},
        {"id": "headache", "name": "Headache"},
        {"id": "fatigue", "name": "Fatigue"},
        {"id": "vomiting", "name": "Vomiting"},
        {"id": "chest_pain", "name": "Chest Pain"},
        {"id": "body_pain", "name": "Body Pain"},
        {"id": "sore_throat", "name": "Sore Throat"},
        {"id": "breathing_difficulty", "name": "Breathing Difficulty"},
        {"id": "stomach_pain", "name": "Stomach Pain"}
    ]

    def get(self, request):
        return render(request, self.template_name, {'s_list': self.SYMPTOMS_LIST})

    def post(self, request):
        # Retrieve symptoms values
        symptoms_keys = [
            "fever", "cough", "headache", "fatigue", "vomiting",
            "chest_pain", "body_pain", "sore_throat", "breathing_difficulty", "stomach_pain"
        ]
        symptoms_dict = {}
        for key in symptoms_keys:
            symptoms_dict[key] = 1 if request.POST.get(key) == 'on' or request.POST.get(key) == '1' else 0

        # Predict
        predictions = predict_disease(symptoms_dict)
        
        # Enrich predictions with Database details
        enriched_predictions = []
        for pred in predictions:
            disease_obj = Disease.objects.filter(disease_name__icontains=pred['disease']).first()
            
            # Populate fallback details if disease details aren't in DB yet
            if disease_obj:
                desc = disease_obj.description
                prec = disease_obj.precautions
                treat = disease_obj.treatment
            else:
                desc = "A health condition corresponding to the matched symptoms. Please consult a professional."
                prec = "Rest, stay hydrated, monitor vital signs."
                treat = "Symptomatic treatment, medication advice."
                
            enriched_predictions.append({
                "disease": pred['disease'],
                "confidence": pred['confidence'],
                "description": desc,
                "precautions": prec,
                "treatment": treat
            })

        # Save to user medical history if logged in as patient
        if request.user.is_authenticated and request.user.role == 'patient':
            patient = request.user.patient_profile
            # Save top prediction as history entry
            MedicalHistory.objects.create(
                patient=patient,
                disease=enriched_predictions[0]['disease'],
                treatment=enriched_predictions[0]['treatment']
            )

        context = {
            'predictions': enriched_predictions,
            'input_symptoms': symptoms_dict,
            's_list': self.SYMPTOMS_LIST
        }
        return render(request, self.template_name, context)


# ==========================================
# APPOINTMENT OPERATIONS
# ==========================================

@login_required
def book_appointment(request):
    if request.user.role != 'patient':
        return redirect('dashboard')
        
    patient = request.user.patient_profile
    if request.method == 'POST':
        form = AppointmentBookForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = patient
            appointment.save()
            
            # Send Notification Email (Mock)
            try:
                send_mail(
                    'Appointment Requested',
                    f"Hi Dr. {appointment.doctor.name},\n\nPatient {patient.full_name} has requested an appointment on {appointment.appointment_date} at {appointment.appointment_time}.\n\nPlease review this request in your Doctor Dashboard.",
                    'clinic-system@healthcare.com',
                    [appointment.doctor.email],
                    fail_silently=True
                )
            except:
                pass
                
            messages.success(request, "Appointment requested successfully! Waiting for Doctor's approval.")
            return redirect('patient_dashboard')
    else:
        form = AppointmentBookForm()
        
    doctors = Doctor.objects.filter(is_approved=True)
    return render(request, 'patient/book_appointment.html', {'form': form, 'doctors': doctors})


@login_required
def update_appointment_status(request, pk, status_action):
    # status_action: approve, reject, cancel
    appointment = get_object_or_404(Appointment, pk=pk)
    
    if request.user.role == 'doctor' and appointment.doctor.user == request.user:
        if status_action == 'approve':
            appointment.status = 'approved'
            messages.success(request, f"Appointment approved! A video consultation link has been generated.")
        elif status_action == 'reject':
            appointment.status = 'rejected'
            messages.success(request, "Appointment has been rejected.")
        appointment.save()
        
        # Email Notification (Mock)
        try:
            send_mail(
                'Appointment Status Update',
                f"Hi {appointment.patient.full_name},\n\nYour appointment with Dr. {appointment.doctor.name} has been {appointment.status}.\nDate: {appointment.appointment_date}\nTime: {appointment.appointment_time}\nTelemedicine consultation: {appointment.telemedicine_link or 'N/A'}",
                'clinic-system@healthcare.com',
                [appointment.patient.email],
                fail_silently=True
            )
        except:
            pass
            
    elif request.user.role == 'patient' and appointment.patient.user == request.user:
        if status_action == 'cancel':
            appointment.status = 'cancelled'
            appointment.save()
            messages.success(request, "Appointment has been cancelled.")
            
    return redirect('dashboard')


# ==========================================
# TELEMEDICINE VIDEO CONSULTATION
# ==========================================

@login_required
def telemedicine_consultation(request, appointment_id):
    appointment = get_object_or_404(Appointment, pk=appointment_id)
    
    # Ensure user has access
    if request.user.role == 'patient' and appointment.patient.user != request.user:
        return redirect('dashboard')
    elif request.user.role == 'doctor' and appointment.doctor.user != request.user:
        return redirect('dashboard')
        
    context = {
        'appointment': appointment,
        'room_name': f"health-consult-{appointment.pk}",
        'username': request.user.get_full_name() or request.user.username
    }
    return render(request, 'patient/telemedicine_video.html', context)


# ==========================================
# PRESCRIPTION GENERATION & PDF
# ==========================================

@login_required
def add_prescription(request, appointment_id):
    if request.user.role != 'doctor':
        return redirect('dashboard')
        
    doctor = request.user.doctor_profile
    appointment = get_object_or_404(Appointment, pk=appointment_id, doctor=doctor)
    
    if request.method == 'POST':
        form = PrescriptionForm(request.POST)
        if form.is_valid():
            prescription = form.save(commit=False)
            prescription.appointment = appointment
            prescription.save()
            
            # Complete the appointment
            appointment.status = 'completed'
            appointment.save()
            
            messages.success(request, "Prescription saved! Appointment completed.")
            return redirect('doctor_dashboard')
    else:
        # Load form, enforce pre-selected appointment
        form = PrescriptionForm(initial={'appointment': appointment})
        
    return render(request, 'doctor/prescriptions.html', {'form': form, 'appointment': appointment})


@login_required
def download_prescription_pdf(request, pk):
    prescription = get_object_or_404(Prescription, pk=pk)
    
    # Check access
    if request.user.role == 'patient' and prescription.appointment.patient.user != request.user:
        return HttpResponse("Unauthorized", status=403)
    elif request.user.role == 'doctor' and prescription.appointment.doctor.user != request.user:
        return HttpResponse("Unauthorized", status=403)
        
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="prescription_{prescription.id}.pdf"'
    
    # PDF Setup
    doc = SimpleDocTemplate(response, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#0d9488'), # Deep Teal
        spaceAfter=15
    )
    section_style = ParagraphStyle(
        'DocSection',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=10
    )
    text_style = ParagraphStyle(
        'DocText',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=5
    )
    
    story = []
    
    # Header Clinic Details
    story.append(Paragraph("AI MEDICAL ASSISTANT & HEALTHCARE", title_style))
    story.append(Paragraph(f"Hospital: {prescription.appointment.doctor.hospital}", text_style))
    story.append(Paragraph(f"Date: {prescription.created_at.strftime('%Y-%m-%d %H:%M')}", text_style))
    story.append(Spacer(1, 15))
    
    # Patient & Doctor Info Table
    data = [
        [Paragraph(f"<b>Patient:</b> {prescription.appointment.patient.full_name}", text_style), 
         Paragraph(f"<b>Doctor:</b> Dr. {prescription.appointment.doctor.name}", text_style)],
        [Paragraph(f"<b>Age/Gender:</b> {prescription.appointment.patient.age or 'N/A'} / {prescription.appointment.patient.get_gender_display() or 'N/A'}", text_style), 
         Paragraph(f"<b>Specialization:</b> {prescription.appointment.doctor.specialization}", text_style)],
    ]
    t = Table(data, colWidths=[260, 260])
    t.setStyle(TableStyle([
        ('LINEBELOW', (0, -1), (-1, -1), 1, colors.HexColor('#cbd5e1')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))
    
    # Prescription Rx Symbol
    story.append(Paragraph("<b>Rx - Medicines:</b>", section_style))
    
    # Load medicines
    try:
        meds_list = json.loads(prescription.medicines)
    except:
        meds_list = [{"name": prescription.medicines, "dosage": "", "frequency": "", "duration": ""}]
        
    med_table_data = [['Medicine Name', 'Dosage', 'Frequency', 'Duration']]
    for med in meds_list:
        med_table_data.append([
            med.get('name', 'N/A'),
            med.get('dosage', 'N/A'),
            med.get('frequency', 'N/A'),
            med.get('duration', 'N/A')
        ])
        
    med_table = Table(med_table_data, colWidths=[180, 100, 120, 120])
    med_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
    ]))
    story.append(med_table)
    story.append(Spacer(1, 20))
    
    # Notes
    story.append(Paragraph("<b>Instructions & Doctor Notes:</b>", section_style))
    story.append(Paragraph(prescription.notes or "No extra notes provided.", text_style))
    story.append(Spacer(1, 40))
    
    # Doctor Signature Line
    doctor = prescription.appointment.doctor
    signature_rendered = False
    
    # Try rendering from base64 string first (ideal for stateless serverless hosts like Vercel)
    if doctor.signature_base64:
        try:
            import base64
            import io
            img_data = base64.b64decode(doctor.signature_base64)
            img_buffer = io.BytesIO(img_data)
            story.append(Image(img_buffer, width=120, height=40))
            story.append(Spacer(1, 5))
            signature_rendered = True
        except Exception:
            pass
            
    # Fallback to local file path if base64 failed or wasn't populated
    if not signature_rendered and doctor.signature_image and os.path.exists(doctor.signature_image.path):
        try:
            story.append(Image(doctor.signature_image.path, width=120, height=40))
            story.append(Spacer(1, 5))
            signature_rendered = True
        except Exception:
            pass
            
    # Draw fallback text line if no signature was rendered
    if not signature_rendered:
        story.append(Paragraph("____________________________", text_style))
        
    story.append(Paragraph(f"Dr. {doctor.name}", text_style))
    story.append(Paragraph("Authorized Signature", text_style))
    
    doc.build(story)
    return response


# ==========================================
# MEDICINE SEARCH INDEX
# ==========================================

@login_required
def medicine_search(request):
    query = request.GET.get('q', '')
    if query:
        medicines = Medicine.objects.filter(medicine_name__icontains=query)
    else:
        medicines = Medicine.objects.all()[:20]
    return render(request, 'patient/medicine_search.html', {'medicines': medicines, 'query': query})


# ==========================================
# HEALTH REPORTS PDF UPLOAD & PARSER
# ==========================================

class HealthReportUploadView(View):
    template_name = 'patient/health_reports.html'

    @method_decorator(login_required)
    def get(self, request):
        form = HealthReportUploadForm()
        reports = HealthReport.objects.filter(patient=request.user.patient_profile).order_by('-uploaded_at')
        return render(request, self.template_name, {'form': form, 'reports': reports})

    @method_decorator(login_required)
    def post(self, request):
        form = HealthReportUploadForm(request.POST, request.FILES)
        reports = HealthReport.objects.filter(patient=request.user.patient_profile).order_by('-uploaded_at')
        
        if form.is_valid():
            report = form.save(commit=False)
            report.patient = request.user.patient_profile
            report.save()
            
            # 1. Parse Text from PDF
            extracted_text = ""
            try:
                reader = pypdf.PdfReader(report.report_file.path)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        extracted_text += text + "\n"
                report.extracted_text = extracted_text
            except Exception as e:
                extracted_text = f"Error extracting PDF: {e}"
                report.extracted_text = extracted_text

            # 2. Summarize via generative model (Gemini or OpenAI)
            ai_summary = ""
            api_key_set = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
            
            if api_key_set:
                # API Call logic
                try:
                    if os.getenv("GEMINI_API_KEY"):
                        import google.generativeai as genai
                        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
                        model = genai.GenerativeModel('gemini-pro')
                        prompt = f"Analyze and summarize this medical report text. List anomalies, explain values, and give structured recommendations. Keep it professional:\n\n{extracted_text[:4000]}"
                        response = model.generate_content(prompt)
                        ai_summary = response.text
                    else:
                        import openai
                        openai.api_key = os.getenv("OPENAI_API_KEY")
                        prompt = f"Analyze and summarize this medical report text. List anomalies, explain values, and give structured recommendations. Keep it professional:\n\n{extracted_text[:4000]}"
                        response = openai.chat.completions.create(
                            model="gpt-3.5-turbo",
                            messages=[
                                {"role": "system", "content": "You are a professional medical assistant."},
                                {"role": "user", "content": prompt}
                            ]
                        )
                        ai_summary = response.choices[0].message.content
                except Exception as e:
                    ai_summary = f"Unable to fetch AI review due to network/API limit: {e}. Falling back to keyword report parsing."
            
            # Fallback if no keys or API failed
            if not ai_summary or "Unable to fetch" in ai_summary:
                # Simple offline scanner for report anomalies
                issues = []
                for keyword in ["high", "elevated", "low", "abnormal", "critical", "positive"]:
                    if keyword in extracted_text.lower():
                        issues.append(f"Detected keyword '{keyword}' inside the report.")
                if issues:
                    ai_summary = "### Local Scanner Report Summary\n- **Scanner Findings**: Potential values flagged.\n- " + "\n- ".join(issues) + "\n\n*Notice: Setup GEMINI_API_KEY to retrieve detailed clinical interpretation.*"
                else:
                    ai_summary = "### Local Scanner Report Summary\n- **Scanner Findings**: No standard keywords found. Document appears within base parameters.\n\n*Notice: Setup GEMINI_API_KEY to retrieve detailed clinical interpretation.*"
            
            report.ai_summary = ai_summary
            report.save()
            messages.success(request, "Report uploaded and parsed successfully!")
            return redirect('health_reports')
            
        return render(request, self.template_name, {'form': form, 'reports': reports})


# ==========================================
# AI MEDICAL CHATBOT API
# ==========================================

class AIChatbotView(APIView):
    permission_classes = [permissions.AllowAny] # accessible from dashboard web interface

    def post(self, request):
        user_message = request.data.get('message', '').strip()
        if not user_message:
            return Response({"error": "Message is required"}, status=status.HTTP_400_BAD_REQUEST)
            
        ai_response = ""
        api_key_set = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
        
        system_instruction = (
            "You are Antigravity AI, a friendly, professional medical chatbot helper. "
            "Help the patient by explaining symptoms, discussing diseases, or medicines, "
            "always emphasizing that this is for educational purposes and that they should "
            "consult a real physician for official diagnoses. Keep safety first. Use clear bullet points."
        )

        if api_key_set:
            try:
                if os.getenv("GEMINI_API_KEY"):
                    import google.generativeai as genai
                    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
                    # Combine system instruction and message
                    model = genai.GenerativeModel('gemini-pro')
                    prompt = f"{system_instruction}\n\nPatient Question: {user_message}"
                    response = model.generate_content(prompt)
                    ai_response = response.text
                else:
                    import openai
                    openai.api_key = os.getenv("OPENAI_API_KEY")
                    response = openai.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=[
                            {"role": "system", "content": system_instruction},
                            {"role": "user", "content": user_message}
                        ]
                    )
                    ai_response = response.choices[0].message.content
            except Exception as e:
                ai_response = f"AI connectivity limit: {e}. Offline mode active."

        # Fallback Offline conversational logic
        if not ai_response or "Offline mode active" in ai_response:
            msg = user_message.lower()
            if "fever" in msg or "temperature" in msg:
                ai_response = (
                    "**Fever** is a temporary increase in body temperature, often due to an infection. \n"
                    "- *Suggestions*: Stay hydrated, rest, and take cool baths. \n"
                    "- *Medication*: Standard fever-reducing tablets like Paracetamol/Acetaminophen are commonly used.\n"
                    "- *Warning*: Seek immediate medical attention if temperature exceeds 39.4°C (103°F) or lasts over 3 days."
                )
            elif "cough" in msg:
                ai_response = (
                    "A **cough** helps clear irritants from your airways. \n"
                    "- *Suggestions*: Warm fluids, honey, or steam inhalations.\n"
                    "- *Warning*: Seek a doctor if cough is persistent, produces blood, or is accompanied by chest pain."
                )
            elif "headache" in msg or "migraine" in msg:
                ai_response = (
                    "**Headaches** can occur due to stress, lack of sleep, or underlying causes like migraines.\n"
                    "- *Suggestions*: Rest in a dark, quiet room. Stay hydrated.\n"
                    "- *Medication*: Ibuprofen or Paracetamol may help manage standard pain.\n"
                    "- *Warning*: Consult a doctor if the headache is sudden, severe ('thunderclap'), or follows a head injury."
                )
            elif "ibuprofen" in msg or "paracetamol" in msg or "medicine" in msg:
                ai_response = (
                    "**General Medication Guide**:\n"
                    "- *Paracetamol*: Used for fever and mild-to-moderate pain. Safe for stomach when used in correct dosage.\n"
                    "- *Ibuprofen*: Non-steroidal anti-inflammatory drug (NSAID). Reduces inflammation and pain. Take with food.\n"
                    "- *Precaution*: Never exceed daily limits. Consult a pharmacist or doctor."
                )
            else:
                ai_response = (
                    "Hello! I am your AI Health Assistant. I can help discuss symptoms like fever, coughs, headaches, or medications.\n\n"
                    "It looks like you asked about something general. Could you specify your symptoms, or are you looking for a doctor consultation? \n"
                    "If you feel very unwell, please book an appointment with our specialist doctors here."
                )

        return Response({"reply": ai_response})


# ==========================================
# HOSPITAL FINDER MAPS
# ==========================================

@login_required
def hospital_finder(request):
    return render(request, 'patient/hospital_finder.html')


# ==========================================
# REST API VIEWSETS & ANALYTICS DATA
# ==========================================

class APIDiseaseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Disease.objects.all()
    serializer_class = DiseaseSerializer
    permission_classes = [permissions.IsAuthenticated]


class APIMedicineViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer
    permission_classes = [permissions.IsAuthenticated]


class APIAppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'doctor':
            return Appointment.objects.filter(doctor__user=user)
        elif user.role == 'patient':
            return Appointment.objects.filter(patient__user=user)
        return Appointment.objects.all()

    def perform_create(self, serializer):
        patient = self.request.user.patient_profile
        serializer.save(patient=patient)


class APIPrescriptionViewSet(viewsets.ModelViewSet):
    serializer_class = PrescriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'doctor':
            return Prescription.objects.filter(appointment__doctor__user=user)
        elif user.role == 'patient':
            return Prescription.objects.filter(appointment__patient__user=user)
        return Prescription.objects.all()


# REST endpoint for Custom Chart.js Analytics (Admin Dashboard)
class APIAnalyticsDataView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != 'admin' and not request.user.is_superuser:
            return Response({"error": "Unauthorized"}, status=403)
            
        # 1. Registrations count by Role
        roles_data = User.objects.values('role').annotate(count=Count('id'))
        
        # 2. Appointment Status count
        status_data = Appointment.objects.values('status').annotate(count=Count('id'))
        
        # 3. Monthly Appointments Count (Current year)
        curr_year = datetime.now().year
        monthly_data = Appointment.objects.filter(appointment_date__year=curr_year)\
                                           .values('appointment_date__month')\
                                           .annotate(count=Count('id'))\
                                           .order_by('appointment_date__month')
        months = [0]*12
        for item in monthly_data:
            m = item['appointment_date__month']
            if 1 <= m <= 12:
                months[m-1] = item['count']

        # 4. Disease Frequencies (timeline prediction markers)
        disease_counts = MedicalHistory.objects.values('disease').annotate(count=Count('id')).order_by('-count')[:5]

        # 5. Doctor specialization activity
        spec_data = Doctor.objects.values('specialization').annotate(count=Count('id'))

        payload = {
            "roles": list(roles_data),
            "status": list(status_data),
            "monthly_appointments": months,
            "disease_freq": list(disease_counts),
            "specialization": list(spec_data)
        }
        return Response(payload)
