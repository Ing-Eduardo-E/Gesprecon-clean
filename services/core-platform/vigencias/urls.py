"""URLs de vigencias."""

from rest_framework.routers import DefaultRouter

from .views import VigenciaFiscalViewSet

router = DefaultRouter()
router.register(r"vigencias", VigenciaFiscalViewSet, basename="vigencia")

urlpatterns = router.urls
