from rest_framework.routers import DefaultRouter
from .op_views import ObligacionPresupuestalViewSet
from .cronograma_views import CronogramaPagoOPViewSet

router = DefaultRouter()
# Registrar directamente sin prefijo para que la ruta sea /obligaciones-presupuestales/
router.register(r'', ObligacionPresupuestalViewSet, basename='obligacion-presupuestal')
router.register(r'cronogramas', CronogramaPagoOPViewSet, basename='cronograma-op')

urlpatterns = router.urls
