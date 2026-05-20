"""
Entidad IngresoReconocido - Documento REC-YYYY-NNNN
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from .value_objects.estados_ingresos import NumeroReconocimiento, EstadoReconocimiento


@dataclass
class IngresoReconocidoEntity:
    """
    Entidad de dominio para reconocimiento de ingreso
    Representa el documento REC-YYYY-NNNN que causa el derecho a cobro
    """
    id: Optional[int]
    empresa_id: int
    vigencia: int
    numero_reconocimiento: NumeroReconocimiento
    fecha_reconocimiento: date
    ingreso_proyectado_id: int  # FK a IngresoProyectado
    rubro_ingreso_id: int  # FK a RubroIngreso
    valor_reconocido: Decimal
    valor_recaudado: Decimal  # Suma de recaudos asociados
    saldo_por_recaudar: Decimal
    tercero_id: int  # FK a Tercero (deudor)
    concepto: str
    numero_factura: Optional[str]
    fecha_vencimiento: Optional[date]
    dias_vencidos: int  # Para aging de cartera
    estado: EstadoReconocimiento
    observaciones: Optional[str]
    fecha_anulacion: Optional[date]
    motivo_anulacion: Optional[str]
    created_at: datetime
    updated_at: datetime
    created_by_id: Optional[int]
    updated_by_id: Optional[int]
    
    def __post_init__(self):
        """Validaciones al crear/modificar la entidad"""
        if self.valor_reconocido <= Decimal("0"):
            raise ValueError("El valor reconocido debe ser mayor a 0")
        
        if self.valor_recaudado < Decimal("0"):
            raise ValueError("El valor recaudado no puede ser negativo")
        
        if self.valor_recaudado > self.valor_reconocido:
            raise ValueError(f"El valor recaudado ({self.valor_recaudado}) no puede superar el reconocido ({self.valor_reconocido})")
        
        if not self.concepto or len(self.concepto.strip()) < 10:
            raise ValueError("El concepto debe tener al menos 10 caracteres")
        
        if self.estado == EstadoReconocimiento.ANULADO:
            if not self.fecha_anulacion or not self.motivo_anulacion:
                raise ValueError("Reconocimiento anulado debe tener fecha y motivo de anulación")
    
    def actualizar_saldo(self) -> None:
        """Recalcula saldo por recaudar"""
        self.saldo_por_recaudar = self.valor_reconocido - self.valor_recaudado
    
    def puede_recaudar(self, valor: Decimal) -> bool:
        """Verifica si se puede registrar un recaudo"""
        if self.estado == EstadoReconocimiento.ANULADO:
            return False
        if self.estado == EstadoReconocimiento.RECAUDADO_TOTAL:
            return False
        return self.saldo_por_recaudar >= valor
    
    def registrar_recaudo(self, valor: Decimal) -> None:
        """Actualiza valores al registrar un recaudo"""
        if not self.puede_recaudar(valor):
            raise ValueError(f"No se puede recaudar {valor}. Saldo disponible: {self.saldo_por_recaudar}")
        
        self.valor_recaudado += valor
        self.actualizar_saldo()
        
        if self.saldo_por_recaudar == Decimal("0"):
            self.estado = EstadoReconocimiento.RECAUDADO_TOTAL
        elif self.valor_recaudado > Decimal("0"):
            self.estado = EstadoReconocimiento.RECAUDADO_PARCIAL
    
    def anular_recaudo(self, valor: Decimal) -> None:
        """Revierte un recaudo al anularlo"""
        self.valor_recaudado -= valor
        self.actualizar_saldo()
        
        if self.valor_recaudado == Decimal("0"):
            self.estado = EstadoReconocimiento.RECONOCIDO
        else:
            self.estado = EstadoReconocimiento.RECAUDADO_PARCIAL
    
    def anular(self, motivo: str, fecha_anulacion: date) -> None:
        """Anula el reconocimiento completo"""
        if self.estado == EstadoReconocimiento.ANULADO:
            raise ValueError("El reconocimiento ya está anulado")
        
        if self.valor_recaudado > Decimal("0"):
            raise ValueError("No se puede anular un reconocimiento con recaudos registrados")
        
        self.estado = EstadoReconocimiento.ANULADO
        self.motivo_anulacion = motivo
        self.fecha_anulacion = fecha_anulacion
    
    def calcular_dias_vencidos(self, fecha_actual: date) -> None:
        """Calcula días de mora para aging de cartera"""
        if self.fecha_vencimiento and fecha_actual > self.fecha_vencimiento:
            self.dias_vencidos = (fecha_actual - self.fecha_vencimiento).days
        else:
            self.dias_vencidos = 0
