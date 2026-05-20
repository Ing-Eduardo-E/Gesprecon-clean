"""
Módulo de modelos para Pagos No Presupuestales

Incluye:
- DeduccionPresupuestal: Retenciones y deducciones causadas en pagos presupuestales
- OrdenPagoNoPresupuestal: Órdenes de pago para transferir deducciones acumuladas
"""

from apps.presupuestal.infrastructure.models.pagos_no_presupuestales.deduccion_model import (
    DeduccionPresupuestal,
)

from apps.presupuestal.infrastructure.models.pagos_no_presupuestales.orden_pago_no_presupuestal_model import (
    OrdenPagoNoPresupuestal,
)

__all__ = [
    'DeduccionPresupuestal',
    'OrdenPagoNoPresupuestal',
]
