"""
Entidad IngresoProyectado - Presupuesto de ingresos proyectado
"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional
from .value_objects.estados_ingresos import EstadoProyeccion


@dataclass
class IngresoProyectadoEntity:
    """
    Entidad de dominio para presupuesto de ingresos proyectado
    Representa el presupuesto inicial de ingresos por rubro
    """
    id: Optional[int]
    empresa_id: int
    vigencia: int
    rubro_ingreso_id: int  # FK a RubroIngreso
    valor_proyectado: Decimal
    valor_reconocido: Decimal  # Suma de reconocimientos activos
    valor_recaudado: Decimal   # Suma de recaudos activos
    saldo_por_reconocer: Decimal
    saldo_por_recaudar: Decimal
    estado: EstadoProyeccion
    observaciones: Optional[str]
    created_at: datetime
    updated_at: datetime
    created_by_id: Optional[int]
    updated_by_id: Optional[int]
    
    def __post_init__(self):
        """Validaciones al crear/modificar la entidad"""
        if self.valor_proyectado < Decimal("0"):
            raise ValueError("El valor proyectado no puede ser negativo")
        
        if self.valor_reconocido < Decimal("0"):
            raise ValueError("El valor reconocido no puede ser negativo")
        
        if self.valor_recaudado < Decimal("0"):
            raise ValueError("El valor recaudado no puede ser negativo")
        
        if self.valor_reconocido > self.valor_proyectado:
            raise ValueError(f"El valor reconocido ({self.valor_reconocido}) no puede superar el proyectado ({self.valor_proyectado})")
        
        if self.valor_recaudado > self.valor_reconocido:
            raise ValueError(f"El valor recaudado ({self.valor_recaudado}) no puede superar el reconocido ({self.valor_reconocido})")
    
    def actualizar_saldos(self) -> None:
        """Recalcula saldos por reconocer y recaudar"""
        self.saldo_por_reconocer = self.valor_proyectado - self.valor_reconocido
        self.saldo_por_recaudar = self.valor_reconocido - self.valor_recaudado
    
    def puede_reconocer(self, valor: Decimal) -> bool:
        """Verifica si hay disponibilidad para reconocer un valor"""
        return (self.estado == EstadoProyeccion.PROYECTADO and 
                self.saldo_por_reconocer >= valor)
    
    def ajustar_proyeccion(self, nuevo_valor: Decimal, observacion: str) -> None:
        """Ajusta el valor proyectado (modificación presupuestal)"""
        if self.estado == EstadoProyeccion.CERRADO:
            raise ValueError("No se puede ajustar una proyección cerrada")
        
        self.valor_proyectado = nuevo_valor
        self.estado = EstadoProyeccion.AJUSTADO
        self.observaciones = observacion
        self.actualizar_saldos()
    
    def cerrar(self) -> None:
        """Cierra la proyección (fin de vigencia)"""
        self.estado = EstadoProyeccion.CERRADO
