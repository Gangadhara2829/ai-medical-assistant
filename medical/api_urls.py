from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    APIDiseaseViewSet, APIMedicineViewSet, APIAppointmentViewSet, 
    APIPrescriptionViewSet, AIChatbotView, APIAnalyticsDataView
)

router = DefaultRouter()
router.register(r'diseases', APIDiseaseViewSet, basename='api_disease')
router.register(r'medicines', APIMedicineViewSet, basename='api_medicine')
router.register(r'appointments', APIAppointmentViewSet, basename='api_appointment')
router.register(r'prescriptions', APIPrescriptionViewSet, basename='api_prescription')

urlpatterns = [
    # Router viewsets
    path('', include(router.urls)),
    
    # Custom operations APIs
    path('chatbot/', AIChatbotView.as_view(), name='api_chatbot'),
    path('analytics-data/', APIAnalyticsDataView.as_view(), name='api_analytics_data'),
]
