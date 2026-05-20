from __future__ import annotations

from rest_framework.routers import DefaultRouter

from contratos.views import ContratoViewSet

app_name = "contratos"

router = DefaultRouter()
router.register("contratos", ContratoViewSet, basename="contrato")

urlpatterns = router.urls
