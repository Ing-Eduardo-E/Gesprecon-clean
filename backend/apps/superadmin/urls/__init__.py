"""
URLs del módulo SuperAdmin
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from ..views.empresa_views import SuperAdminEmpresaViewSet
from ..views.admin_empresa_views import AdminEmpresaViewSet

# Router para ViewSets
router = DefaultRouter()
router.register(r'empresas', SuperAdminEmpresaViewSet, basename='superadmin-empresas')
router.register(r'administradores', AdminEmpresaViewSet, basename='superadmin-administradores')

app_name = 'superadmin'

urlpatterns = [
    # URLs de ViewSets
    path('', include(router.urls)),
    
    # URLs adicionales específicas (futuras)
    # path('dashboard/', include('apps.superadmin.urls.dashboard_urls')),
    # path('usuarios/', include('apps.superadmin.urls.usuario_urls')),
    # path('reportes/', include('apps.superadmin.urls.reportes_urls')),
]