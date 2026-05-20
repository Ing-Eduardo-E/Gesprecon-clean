from __future__ import annotations

from rest_framework.routers import DefaultRouter

from modificaciones_contrato.views import ModificacionContratoViewSet

app_name = "modificaciones_contrato"

router = DefaultRouter()
router.register("modificaciones", ModificacionContratoViewSet, basename="modificacion-contrato")

urlpatterns = router.urls
