from __future__ import annotations

from rest_framework.routers import DefaultRouter

from ingresos.views import IngresoViewSet

app_name = "ingresos"

router = DefaultRouter()
router.register("ingresos", IngresoViewSet, basename="ingreso")

urlpatterns = router.urls
