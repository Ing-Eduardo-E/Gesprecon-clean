"""
URLs para el módulo de Beneficiarios
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.beneficiarios.views import BeneficiarioViewSet

app_name = "beneficiarios"

router = DefaultRouter()
router.register(r"beneficiarios", BeneficiarioViewSet, basename="beneficiario")

urlpatterns = [
    path("", include(router.urls)),
]
