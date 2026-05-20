"""
URLs del módulo Vigencias Futuras Presupuestales
Ley 819/2003 Art. 10 - Decreto 111/1996
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.presupuestal.presentation.viewsets.vigencias_futuras import (
    AutorizacionVigenciaFuturaViewSet,
)

router = DefaultRouter()
router.register(r'', AutorizacionVigenciaFuturaViewSet, basename='vigencia-futura')

urlpatterns = [
    path('', include(router.urls)),
]
