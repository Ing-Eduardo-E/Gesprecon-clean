"""URLs de catálogos."""

from rest_framework.routers import DefaultRouter

from .views import CatalogoEntidadViewSet

router = DefaultRouter()
router.register(r"catalogos-entidades", CatalogoEntidadViewSet, basename="catalogo-entidad")

urlpatterns = router.urls
