"""
Entidad IngresoRecaudado - Documento RCA-YYYY-NNNN
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from .value_objects.estados_ingresos import NumeroRecaudo, EstadoRecaudo, MedioPago


@dataclass
class IngresoRecaudadoEntity:
    """
    Entidad de dominio para recaudo de ingreso
    Representa el documento RCA-YYYY-NNNN que registra el ingreso efectivo de dinero
    """
    id: Optional[int]
    empresa_id: int
    vigencia: int
    numero_recaudo: NumeroRecaudo
    fecha_recaudo: date
    ingreso_reconocido_id: int  # FK a IngresoReconocido
    rubro_ingreso_id: int  # FK a RubroIngreso
    valor_recaudado: Decimal
    tercero_id: int  # FK a Tercero (pagador)
    medio_pago: MedioPago
    numero_transaccion: Optional[str]  # Número de cheque, transferencia, etc.
    banco: Optional[str]
    cuenta_bancaria: Optional[str]
    concepto: str
    estado: EstadoRecaudo
    fecha_conciliacion: Optional[date]
    observaciones: Optional[str]
    fecha_anulacion: Optional[date]
    motivo_anulacion: Optional[str]
    created_at: datetime
    updated_at: datetime
    created_by_id: Optional[int]
    updated_by_id: Optional[int]
    
    def __post_init__(self):
        """Validaciones al crear/modificar la entidad"""
        if self.valor_recaudado <= Decimal("0"):
            raise ValueError("El valor recaudado debe ser mayor a 0")
        
        if not self.concepto or len(self.concepto.strip()) < 10:
            raise ValueError("El concepto debe tener al menos 10 caracteres")
        
        if self.medio_pago in [MedioPago.TRANSFERENCIA, MedioPago.CHEQUE, MedioPago.PSE]:
            if not self.numero_transaccion:
                raise ValueError(f"Medio de pago {self.medio_pago.value} requiere número de transacción")
        
        if self.estado == EstadoRecaudo.ANULADO:
            if not self.fecha_anulacion or not self.motivo_anulacion:
                raise ValueError("Recaudo anulado debe tener fecha y motivo de anulación")
        
        if self.estado == EstadoRecaudo.CONCILIADO:
            if not self.fecha_conciliacion:
                raise ValueError("Recaudo conciliado debe tener fecha de conciliación")
    
    def conciliar(self, fecha: date) -> None:
        """Marca el recaudo como conciliado con el banco"""
        if self.estado == EstadoRecaudo.ANULADO:
            raise ValueError("No se puede conciliar un recaudo anulado")
        
        if self.estado == EstadoRecaudo.CONCILIADO:
            raise ValueError("El recaudo ya está conciliado")
        
        self.estado = EstadoRecaudo.CONCILIADO
        self.fecha_conciliacion = fecha
    
    def anular(self, motivo: str, fecha_anulacion: date) -> None:
        """Anula el recaudo"""
        if self.estado == EstadoRecaudo.ANULADO:
            raise ValueError("El recaudo ya está anulado")
        
        self.estado = EstadoRecaudo.ANULADO
        self.motivo_anulacion = motivo
        self.fecha_anulacion = fecha_anulacion
    
    def validar_medio_pago(self) -> None:
        """Valida que el medio de pago tenga los datos requeridos"""
        if self.medio_pago == MedioPago.CHEQUE:
            if not self.numero_transaccion or not self.banco:
                raise ValueError("Recaudo por cheque requiere número y banco")
        
        elif self.medio_pago == MedioPago.TRANSFERENCIA:
            if not self.numero_transaccion or not self.banco or not self.cuenta_bancaria:
                raise ValueError("Recaudo por transferencia requiere número, banco y cuenta")
        
        elif self.medio_pago == MedioPago.PSE:
            if not self.numero_transaccion:
                raise ValueError("Recaudo por PSE requiere número de transacción")
