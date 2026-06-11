from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from .views import APIRegisterView, APIProfileView, APIDoctorRatingViewSet

router = DefaultRouter()
router.register(r'ratings', APIDoctorRatingViewSet, basename='rating')

urlpatterns = [
    # JWT authentication endpoints
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Registration & Profiles
    path('register/', APIRegisterView.as_view(), name='api_register'),
    path('profile/', APIProfileView.as_view(), name='api_profile'),
    
    # Custom routers (Ratings)
    path('', include(router.urls)),
]
