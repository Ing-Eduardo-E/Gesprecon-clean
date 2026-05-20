"""
URLs para API de Responsables de Documentos Presupuestales
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ResponsableDocumentoViewSet

router = DefaultRouter()
router.register('', ResponsableDocumentoViewSet, basename='responsables-documentos')

urlpatterns = [
    path('', include(router.urls)),
]
