from __future__ import annotations

from rest_framework.routers import DefaultRouter

from estudios_previos.views import EstudioPrevioViewSet

app_name = "estudios_previos"

router = DefaultRouter()
router.register("estudios-previos", EstudioPrevioViewSet, basename="estudio-previo")

urlpatterns = router.urls
