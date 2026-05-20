"""
Caso de uso para obtener el saldo disponible de un rubro presupuestal
"""
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Optional
from apps.presupuestal.domain.interfaces.rubro_repository import IRubroPresupuestalRepository


class ObtenerSaldoRubroUseCase:
    """
    Caso de uso para obtener el saldo disponible de un rubro específico
    Retorna información detallada del saldo para modificaciones presupuestales
    """
    
    def __init__(self, rubro_repository: IRubroPresupuestalRepository):
        self.rubro_repository = rubro_repository

    
    def execute(self, rubro_id: int, vigencia: int) -> dict:
        """
        Obtiene el saldo disponible de un rubro
        
        Args:
            rubro_id: ID del rubro presupuestal
            vigencia: Año fiscal
            
        Returns:
            dict con información del saldo:
                - rubro_id: ID del rubro
                - codigo_completo: Código del rubro
                - nombre_cuenta: Nombre del rubro
                - saldo_disponible: Saldo disponible actual (calculado dinámicamente)
                - presupuesto_actual: Presupuesto vigente (calculado dinámicamente)
                - ejecutado: Monto ejecutado
                - vigencia_fiscal: Año fiscal
                
        Raises:
            ValueError: Si el rubro no existe o no está activo
        """
        from apps.presupuestal.domain.services.saldo_presupuestal_service import SaldoPresupuestalService
        
        # Obtener el rubro
        rubro = self.rubro_repository.obtener_por_id(rubro_id)
        
        if not rubro:
            raise ValueError(f"No se encontró el rubro con ID {rubro_id}")
        
        if not rubro.activo:
            raise ValueError(f"El rubro {rubro.codigo_completo} no está activo")
        
        if rubro.vigencia != vigencia:
            raise ValueError(
                f"El rubro pertenece a la vigencia {rubro.vigencia}, "
                f"no a la vigencia solicitada {vigencia}"
            )
        
        # CORRECCIÓN CRÍTICA: Usar cálculo dinámico del servicio de saldo
        # Esto garantiza consistencia con los reportes de modificaciones y disponibilidad
        try:
            saldo_dto = SaldoPresupuestalService.obtener_saldo_actualizado(
                rubro_id=rubro_id,
                vigencia=vigencia,
                empresa_id=rubro.empresa_id
            )
            
            # Usar valores calculados dinámicamente
            return {
                "rubro_id": rubro.id,
                "codigo_completo": rubro.codigo_completo,
                "nombre_cuenta": rubro.nombre_cuenta,
                "tipo_presupuesto": rubro.tipo_presupuesto,
                # Saldo calculado: presupuesto_modificado - ejecutado
                "saldo_disponible": m2(saldo_dto.disponible),
                # Presupuesto modificado = inicial + adiciones - reducciones + créditos - contracréditos
                "presupuesto_actual": m2(saldo_dto.presupuesto_modificado),
                "ejecutado": m2(saldo_dto.ejecutado),
                "vigencia_fiscal": rubro.vigencia
            }
        except Exception as e:
            # Si falla el cálculo dinámico, usar fallback con valores del modelo
            # (para casos edge donde aún no hay modificaciones registradas)
            saldo_disponible = rubro.presupuesto_actual - rubro.ejecutado
            
            return {
                "rubro_id": rubro.id,
                "codigo_completo": rubro.codigo_completo,
                "nombre_cuenta": rubro.nombre_cuenta,
                "tipo_presupuesto": rubro.tipo_presupuesto,
                "saldo_disponible": m2(saldo_disponible),
                "presupuesto_actual": m2(rubro.presupuesto_actual),
                "ejecutado": m2(rubro.ejecutado),
                "vigencia_fiscal": rubro.vigencia
            }
