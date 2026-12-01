"""
URL configuration for Calculator Spending project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint for monitoring."""
    return Response({'status': 'ok', 'service': 'Calculator Spending'})


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    """API root with available endpoints."""
    return Response({
        'service': 'Calculator Spending API',
        'version': '1.0.0',
        'endpoints': {
            'trips': '/api/trips/',
            'health': '/health/',
            'admin': '/admin/',
        }
    })


urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/', health_check, name='health-check'),
    path('api/', api_root, name='api-root'),
    path('api/', include('apps.core.urls')),
    path('api/auth/', include('apps.users.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
