"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
import os
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from django.http import HttpResponse

urlpatterns = [
    path('admin/', admin.site.urls),
    # API de autenticación
    path('api/auth/', include('apps.autenticacion.urls')),
    # API de gestión de usuarios
    path('api/usuarios/', include('apps.gestion_usuarios.urls')),
    # API de vigencias y comunes
    path('api/', include('apps.comun.api.urls')),
    # API de presupuesto
    path('api/presupuestal/', include('apps.presupuestal.urls')),
    # API de superadmin
    path('api/superadmin/', include('apps.superadmin.urls')),
    # API de beneficiarios
    path('api/beneficiarios/', include('apps.beneficiarios.urls')),
    # API de deudores (terceros para ingresos)
    path('api/deudores/', include('apps.deudores.urls')),
    # API de responsables de documentos presupuestales
    path('api/responsables-documentos/', include('apps.presupuestal.presentation.api.responsables.urls')),
    # API de nómina
    path('api/nomina/', include('apps.nomina.urls')),
    # API de contabilidad
    path('api/contabilidad/', include('apps.contabilidad.urls')),
    # API de gestión comercial
    path('api/comercial/', include('apps.comercial.urls')),
    # API de contratación
    path('api/contratacion/', include('apps.contratacion.presentation.api.urls')),
    # API de configuracion
    path('api/configuracion/', include('apps.configuracion.urls')),
    # API de centros de costos
    path('api/centros-costos/', include('apps.centros_costos.presentation.api.urls')),
    # API de viáticos
    path('api/viaticos/', include('apps.viaticos.presentation.api.urls')),
]

# Servir archivos media en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Servir el frontend React en producción (catch-all para SPA)
def serve_react(request):
    """Sirve el index.html del frontend React para cualquier ruta no-API"""
    # Posibles ubicaciones del index.html
    possible_paths = [
        os.path.join(settings.STATIC_ROOT, 'frontend', 'index.html'),
        os.path.join(settings.BASE_DIR, 'static', 'frontend', 'index.html'),
        os.path.join(settings.BASE_DIR, 'staticfiles', 'frontend', 'index.html'),
    ]
    
    for index_path in possible_paths:
        try:
            if os.path.exists(index_path):
                with open(index_path, 'r', encoding='utf-8') as f:
                    return HttpResponse(f.read(), content_type='text/html')
        except Exception:
            continue
    
    return HttpResponse(
        '<h1>GESPRECON API</h1>'
        '<p>Backend activo. Frontend no encontrado.</p>'
        '<p>API disponible en <a href="/api/">/api/</a></p>'
        '<p>Admin en <a href="/admin/">/admin/</a></p>',
        content_type='text/html'
    )

# Catch-all para rutas del frontend (debe ir al final)
urlpatterns += [
    re_path(r'^(?!api/|admin/|static/|media/).*$', serve_react, name='frontend'),
]
