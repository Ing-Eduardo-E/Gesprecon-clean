from __future__ import annotations

from rest_framework.routers import DefaultRouter

from modificaciones.views import ModificacionViewSet

app_name = "modificaciones"

router = DefaultRouter()
router.register("modificaciones", ModificacionViewSet, basename="modificacion")

urlpatterns = router.urls
