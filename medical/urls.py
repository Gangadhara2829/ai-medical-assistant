from django.urls import path
from .views import (
    index_view, dashboard_router, patient_dashboard, doctor_dashboard, admin_analytics,
    SymptomCheckerPredictionView, book_appointment, update_appointment_status,
    telemedicine_consultation, add_prescription, download_prescription_pdf,
    medicine_search, HealthReportUploadView, hospital_finder, approve_doctor
)

urlpatterns = [
    # Landing page & Dashboard router
    path('', index_view, name='index'),
    path('dashboard/', dashboard_router, name='dashboard'),
    path('patient/dashboard/', patient_dashboard, name='patient_dashboard'),
    path('doctor/dashboard/', doctor_dashboard, name='doctor_dashboard'),
    path('analytics/', admin_analytics, name='admin_analytics'),
    path('admin-portal/approve-doctor/<int:doctor_id>/', approve_doctor, name='approve_doctor'),
    
    # Clinical modules
    path('patient/symptom-checker/', SymptomCheckerPredictionView.as_view(), name='symptom_checker'),
    path('patient/book-appointment/', book_appointment, name='book_appointment'),
    path('appointment/status/<int:pk>/<str:status_action>/', update_appointment_status, name='update_appointment_status'),
    path('appointment/telemedicine/<int:appointment_id>/', telemedicine_consultation, name='telemedicine_consultation'),
    
    # Prescriptions
    path('doctor/prescription/add/<int:appointment_id>/', add_prescription, name='add_prescription'),
    path('prescription/download/<int:pk>/', download_prescription_pdf, name='download_prescription'),
    
    # Medicines
    path('patient/medicine-search/', medicine_search, name='medicine_search'),
    
    # Reports
    path('patient/health-reports/', HealthReportUploadView.as_view(), name='health_reports'),
    
    # Map Finder
    path('patient/hospital-finder/', hospital_finder, name='hospital_finder'),
]
