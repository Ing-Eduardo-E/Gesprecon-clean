from __future__ import annotations

from rest_framework.routers import DefaultRouter

from rubros.views import RubroViewSet

app_name = "rubros"

router = DefaultRouter()
router.register("rubros", RubroViewSet, basename="rubro")

urlpatterns = router.urls
