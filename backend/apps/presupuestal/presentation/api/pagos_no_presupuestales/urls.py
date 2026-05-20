from rest_framework.routers import DefaultRouter
from apps.presupuestal.presentation.viewsets.pagos_no_presupuestales import (
    DeduccionViewSet,
    OrdenPagoNPViewSet,
)

router = DefaultRouter()
router.register(r'deducciones', DeduccionViewSet, basename='deducciones')
router.register(r'ordenes', OrdenPagoNPViewSet, basename='ordenes-pago-np')

urlpatterns = router.urls
