"""
DTOs (Data Transfer Objects) para el módulo de Ingresos
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional


@dataclass
class IngresoProyectadoDTO:
    """DTO para IngresoProyectado"""
    id: Optional[int]
    empresa_id: int
    vigencia: int
    rubro_ingreso_id: int
    rubro_codigo: str
    rubro_nombre: str
    valor_proyectado: Decimal
    valor_reconocido: Decimal
    valor_recaudado: Decimal
    saldo_por_reconocer: Decimal
    saldo_por_recaudar: Decimal
    estado: str
    observaciones: Optional[str]
    created_at: str
    updated_at: str


@dataclass
class ReconocerIngresoDTO:
    """DTO para crear reconocimiento de ingreso"""
    empresa_id: int
    vigencia: int
    ingreso_proyectado_id: int
    rubro_ingreso_id: int
    valor_reconocido: Decimal
    tercero_id: int
    concepto: str
    numero_factura: Optional[str]
    fecha_reconocimiento: date
    fecha_vencimiento: Optional[date]
    observaciones: Optional[str]
    created_by_id: int


@dataclass
class IngresoReconocidoDTO:
    """DTO para IngresoReconocido"""
    id: Optional[int]
    empresa_id: int
    vigencia: int
    numero_reconocimiento: str
    fecha_reconocimiento: date
    ingreso_proyectado_id: int
    rubro_ingreso_id: int
    rubro_codigo: str
    rubro_nombre: str
    valor_reconocido: Decimal
    valor_recaudado: Decimal
    saldo_por_recaudar: Decimal
    tercero_id: int
    tercero_nombre: str
    tercero_documento: str
    concepto: str
    numero_factura: Optional[str]
    fecha_vencimiento: Optional[date]
    dias_vencidos: int
    estado: str
    observaciones: Optional[str]
    fecha_anulacion: Optional[date]
    motivo_anulacion: Optional[str]
    created_at: str
    updated_at: str


@dataclass
class RegistrarRecaudoDTO:
    """DTO para crear recaudo de ingreso"""
    empresa_id: int
    vigencia: int
    ingreso_reconocido_id: int
    rubro_ingreso_id: int
    valor_recaudado: Decimal
    tercero_id: int
    medio_pago: str
    numero_transaccion: Optional[str]
    banco: Optional[str]
    cuenta_bancaria: Optional[str]
    fecha_recaudo: date
    concepto: str
    observaciones: Optional[str]
    created_by_id: int


@dataclass
class IngresoRecaudadoDTO:
    """DTO para IngresoRecaudado"""
    id: Optional[int]
    empresa_id: int
    vigencia: int
    numero_recaudo: str
    fecha_recaudo: date
    ingreso_reconocido_id: int
    numero_reconocimiento: str
    rubro_ingreso_id: int
    rubro_codigo: str
    rubro_nombre: str
    valor_recaudado: Decimal
    tercero_id: int
    tercero_nombre: str
    tercero_documento: str
    medio_pago: str
    numero_transaccion: Optional[str]
    banco: Optional[str]
    cuenta_bancaria: Optional[str]
    concepto: str
    estado: str
    fecha_conciliacion: Optional[date]
    observaciones: Optional[str]
    fecha_anulacion: Optional[date]
    motivo_anulacion: Optional[str]
    created_at: str
    updated_at: str


@dataclass
class AnularReconocimientoDTO:
    """DTO para anular reconocimiento"""
    ingreso_reconocido_id: int
    motivo_anulacion: str
    fecha_anulacion: date
    updated_by_id: int


@dataclass
class AnularRecaudoDTO:
    """DTO para anular recaudo"""
    ingreso_recaudado_id: int
    motivo_anulacion: str
    fecha_anulacion: date
    updated_by_id: int


@dataclass
class CarteraDTO:
    """DTO para consulta de cartera (reconocimientos pendientes de recaudar)"""
    id: int
    numero_reconocimiento: str
    fecha_reconocimiento: date
    fecha_vencimiento: Optional[date]
    dias_vencidos: int
    rubro_codigo: str
    rubro_nombre: str
    tercero_nombre: str
    tercero_documento: str
    valor_reconocido: Decimal
    valor_recaudado: Decimal
    saldo_por_recaudar: Decimal
    estado: str
    rango_aging: str  # "AL_DIA", "1-30", "31-60", "61-90", "MAS_90"


@dataclass
class EstadisticasIngresosDTO:
    """DTO para estadísticas del dashboard"""
    total_proyectado: Decimal
    total_reconocido: Decimal
    total_recaudado: Decimal
    porcentaje_reconocido: float
    porcentaje_recaudado: float
    saldo_por_reconocer: Decimal
    saldo_por_recaudar: Decimal
    cantidad_reconocimientos: int
    cantidad_recaudos: int
    cartera_vencida: Decimal
    cartera_por_vencer: Decimal
