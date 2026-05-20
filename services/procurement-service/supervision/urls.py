from __future__ import annotations

from rest_framework.routers import DefaultRouter

from supervision.views import SupervisionViewSet

app_name = "supervision"

router = DefaultRouter()
router.register("supervision", SupervisionViewSet, basename="supervision")

urlpatterns = router.urls
