from rest_framework.routers import DefaultRouter
from .pago_views import PagoPresupuestalViewSet
from .pac_views import ProgramaAnualCajaViewSet

router = DefaultRouter()
router.register(r'pacs', ProgramaAnualCajaViewSet, basename='pac')
router.register(r'', PagoPresupuestalViewSet, basename='pago-presupuestal')

urlpatterns = router.urls
