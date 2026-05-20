"""
Servicios de Dominio del Módulo Presupuestal
=============================================

Este paquete contiene servicios de dominio reutilizables para:
- Cálculo de saldos presupuestales
- Validaciones de disponibilidad
- Agregación de modificaciones

Uso:
    from apps.presupuestal.domain.services import SaldoPresupuestalService
    
    # Obtener saldo actualizado de un rubro
    saldo = SaldoPresupuestalService.obtener_saldo_actualizado(rubro_id=123, vigencia=2025)
    
    # Verificar disponibilidad antes de emitir un CDP
    disponible, saldo_actual, mensaje = SaldoPresupuestalService.verificar_disponibilidad(
        rubro_id=123,
        monto_requerido=1000000,
        vigencia=2025
    )
"""
from .saldo_presupuestal_service import (
    SaldoPresupuestalService,
    SaldoPresupuestalDTO,
    ResumenModificacionesRubro
)
from .modificacion_agregados_service import ModificacionAgregadosService
from . import saldos_rubro_service
from . import modificaciones_rubro_service

__all__ = [
    'SaldoPresupuestalService',
    'SaldoPresupuestalDTO',
    'ResumenModificacionesRubro',
    'ModificacionAgregadosService',
    'saldos_rubro_service',
    'modificaciones_rubro_service',
]
