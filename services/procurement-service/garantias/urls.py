from __future__ import annotations

from rest_framework.routers import DefaultRouter

from garantias.views import GarantiaViewSet

app_name = "garantias"

router = DefaultRouter()
router.register("garantias", GarantiaViewSet, basename="garantia")

urlpatterns = router.urls
