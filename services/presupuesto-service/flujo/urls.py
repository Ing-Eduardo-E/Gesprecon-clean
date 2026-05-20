from __future__ import annotations

from rest_framework.routers import DefaultRouter

from flujo.views import CDPViewSet, OPViewSet, PPViewSet, RPViewSet

app_name = "flujo"

router = DefaultRouter()
router.register("cdp", CDPViewSet, basename="cdp")
router.register("rp", RPViewSet, basename="rp")
router.register("op", OPViewSet, basename="op")
router.register("pp", PPViewSet, basename="pp")

urlpatterns = router.urls
