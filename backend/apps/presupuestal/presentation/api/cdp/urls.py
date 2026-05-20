"""
URLs del módulo CDP (Certificado de Disponibilidad Presupuestal)
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.presupuestal.presentation.viewsets.cdp import CDPViewSet

router = DefaultRouter()
router.register(r'', CDPViewSet, basename='cdp')

urlpatterns = [
    path('', include(router.urls)),
]
