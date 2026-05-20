from __future__ import annotations

from rest_framework.routers import DefaultRouter

from procesos.views import ProcesoContratacionViewSet

app_name = "procesos"

router = DefaultRouter()
router.register("procesos", ProcesoContratacionViewSet, basename="proceso")

urlpatterns = router.urls
