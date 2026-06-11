from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('medical.urls')),     # Web templates & core clinical URLs mapped to root
    path('accounts/', include('accounts.urls')), # Registration/Profile Web interfaces
    
    # API endpoints
    path('api/auth/', include('accounts.api_urls')),
    path('api/medical/', include('medical.api_urls')),
]

import os

if settings.DEBUG or os.getenv('VERCEL') == '1':
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
