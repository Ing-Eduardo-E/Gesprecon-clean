from __future__ import annotations

from rest_framework.routers import DefaultRouter

from liquidacion.views import LiquidacionViewSet

app_name = "liquidacion"

router = DefaultRouter()
router.register("liquidacion", LiquidacionViewSet, basename="liquidacion")

urlpatterns = router.urls
