from __future__ import annotations

from rest_framework.routers import DefaultRouter

from gastos.views import GastoViewSet

app_name = "gastos"

router = DefaultRouter()
router.register("gastos", GastoViewSet, basename="gasto")

urlpatterns = router.urls
