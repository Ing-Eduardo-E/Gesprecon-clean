"""URLs de tenants."""

from rest_framework.routers import DefaultRouter

from .views import EmpresaDomainViewSet, EmpresaViewSet

router = DefaultRouter()
router.register(r"empresas", EmpresaViewSet, basename="empresa")
router.register(r"empresas-dominios", EmpresaDomainViewSet, basename="empresa-domain")

urlpatterns = router.urls
