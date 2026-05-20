from __future__ import annotations

from rest_framework.routers import DefaultRouter

from clasificadores.views import ClasificadorViewSet

app_name = "clasificadores"

router = DefaultRouter()
router.register("clasificadores", ClasificadorViewSet, basename="clasificador")

urlpatterns = router.urls
