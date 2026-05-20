"""
URLs del módulo presupuestal

NOTA 2025-11-27: Implementación del módulo CDP (Disponibilidades Presupuestales)
NOTA 2025-11-27: Implementación del módulo RP (Registros Presupuestales)
"""
from django.urls import path, include

app_name = 'presupuestal'

from apps.presupuestal.presentation.api.rp.views import CronogramaPagoViewSet
from apps.presupuestal.presentation.api.dashboard_views import (
    ejecucion_mensual,
    resumen_presupuestal,
    ejecucion_por_tipo_gasto,
    top_rubros_ejecucion,
    alertas_presupuestales,
)
from rest_framework.routers import DefaultRouter

router_cuotas = DefaultRouter()
router_cuotas.register(r'', CronogramaPagoViewSet, basename='rp-cuotas')

urlpatterns = [
    path('catalogos/', include('apps.presupuestal.presentation.api.catalogos.urls')),
    path('superadmin/', include('apps.presupuestal.presentation.api.superadmin.urls')),
    path('rubros/', include('apps.presupuestal.presentation.api.rubros.urls')),
    path('aprobaciones-presupuestales/', include('apps.presupuestal.presentation.api.aprobaciones.urls')),
    path('modificaciones/', include('apps.presupuestal.presentation.api.modificaciones.urls')),
    # CDP (Disponibilidades Presupuestales) - Implementado 2025-11-27
    path('disponibilidades/', include('apps.presupuestal.presentation.api.cdp.urls')),
    # RP (Registros Presupuestales) - Implementado 2025-11-27
    path('registros-presupuestales/', include('apps.presupuestal.presentation.api.rp.urls')),
    # OP (Obligaciones Presupuestales) - Implementado 2025-12-18
    path('obligaciones-presupuestales/', include('apps.presupuestal.presentation.api.op.urls')),
    # Pagos (Pagos Presupuestales) - Implementado 2025-12-18
    path('pagos-presupuestales/', include('apps.presupuestal.presentation.api.pagos.urls')),
    # Pagos No Presupuestales (Deducciones/Retenciones)
    path('pagos-no-presupuestales/', include('apps.presupuestal.presentation.api.pagos_no_presupuestales.urls')),
    
    # Cronograma de Pagos (RP-Cuotas)
    path('rp-cuotas/', include(([
        path('', include(router_cuotas.urls)),
    ], 'rp-cuotas'))),
    # Reportes presupuestales (modificaciones, saldos, disponibilidad)
    path('reportes/', include('apps.presupuestal.presentation.api.reportes.urls')),
    # Módulo de Ingresos Presupuestales
    path('ingresos/', include('apps.presupuestal.presentation.api.ingresos.urls')),
    # Reservas Presupuestales y Cuentas por Pagar - Art. 89 D.111/96
    path('reservas/', include('apps.presupuestal.presentation.api.reservas.urls')),
    # Vigencias Futuras Presupuestales - Ley 819/2003 Art. 10
    path('vigencias-futuras/', include('apps.presupuestal.presentation.api.vigencias_futuras.urls')),
    # Cierre de Vigencia Fiscal - Arts. 78 y 89 D.111/96
    path('cierre-vigencia/', include('apps.presupuestal.presentation.api.cierre_vigencia.urls')),
    # EICE (Empresas Industriales y Comerciales del Estado)
    path('eice/', include('apps.presupuestal.presentation.api.eice.urls')),
    # Dashboard presupuestal
    path('dashboard/ejecucion-mensual/', ejecucion_mensual, name='ejecucion-mensual'),
    path('dashboard/resumen/', resumen_presupuestal, name='dashboard-resumen'),
    path('dashboard/ejecucion-tipo-gasto/', ejecucion_por_tipo_gasto, name='dashboard-tipo-gasto'),
    path('dashboard/top-rubros/', top_rubros_ejecucion, name='dashboard-top-rubros'),
    path('dashboard/alertas/', alertas_presupuestales, name='dashboard-alertas'),
]
