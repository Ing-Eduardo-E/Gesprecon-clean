"""
Value Object: Vigencia - Sistema Presupuestal Colombiano
Basado en Decreto 111 de 1996
"""
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional, List
from enum import Enum


class EstadoVigencia(Enum):
    ABIERTA = 'ABIERTA'
    CERRADA = 'CERRADA'
    FUTURA = 'FUTURA'


class TipoPeriodo(Enum):
    TRIMESTRAL = 'TRIMESTRAL'
    SEMESTRAL = 'SEMESTRAL'


@dataclass(frozen=True)
class Vigencia:
    anio: int
    estado: EstadoVigencia
    empresa_id: int
    tipo_periodo: TipoPeriodo = TipoPeriodo.TRIMESTRAL
    ANIO_BASE: int = field(default=2025, init=False, repr=False)
    fecha_apertura: Optional[datetime] = None
    fecha_cierre: Optional[datetime] = None
    tiene_reservas: bool = False
    tiene_cuentas_pagar: bool = False
    notas_cierre: Optional[str] = None
    
    def __post_init__(self):
        if self.anio < self.ANIO_BASE:
            raise ValueError(f'No se permiten vigencias anteriores a {self.ANIO_BASE}')
        if not (self.ANIO_BASE <= self.anio <= 2100):
            raise ValueError(f'Año de vigencia inválido: {self.anio}')
        if self.estado == EstadoVigencia.CERRADA and not self.fecha_cierre:
            raise ValueError('Vigencia cerrada debe tener fecha de cierre')
    
    @property
    def esta_abierta(self) -> bool:
        return self.estado == EstadoVigencia.ABIERTA
    
    @property
    def esta_cerrada(self) -> bool:
        return self.estado == EstadoVigencia.CERRADA
    
    @property
    def es_futura(self) -> bool:
        return self.estado == EstadoVigencia.FUTURA
    
    @property
    def es_editable(self) -> bool:
        return self.estado == EstadoVigencia.ABIERTA
    
    @property
    def tiene_rezago(self) -> bool:
        return self.tiene_reservas or self.tiene_cuentas_pagar
    
    @property
    def fecha_inicio_vigencia(self) -> date:
        return date(self.anio, 1, 1)
    
    @property
    def fecha_fin_vigencia(self) -> date:
        return date(self.anio, 12, 31)
    
    @property
    def periodos(self) -> List[tuple]:
        if self.tipo_periodo == TipoPeriodo.TRIMESTRAL:
            return [(1, 1, 3), (2, 4, 6), (3, 7, 9), (4, 10, 12)]
        return [(1, 1, 6), (2, 7, 12)]
    
    def puede_crear_vigencia_futura(self, anio_futuro: int, mes_actual: int) -> bool:
        if not self.esta_abierta:
            return False
        if anio_futuro != self.anio + 1:
            return False
        if mes_actual < 11:
            return False
        return True
    
    def cerrar(self, fecha_cierre: datetime, tiene_reservas: bool = False,
               tiene_cuentas_pagar: bool = False, notas_cierre: Optional[str] = None) -> 'Vigencia':
        if self.esta_cerrada:
            raise ValueError(f'Vigencia {self.anio} ya está cerrada')
        if fecha_cierre.year != self.anio or fecha_cierre.month != 12 or fecha_cierre.day != 31:
            raise ValueError('Fecha de cierre debe ser 31/12 del año de la vigencia')
        return Vigencia(
            anio=self.anio, estado=EstadoVigencia.CERRADA, empresa_id=self.empresa_id,
            tipo_periodo=self.tipo_periodo, fecha_apertura=self.fecha_apertura,
            fecha_cierre=fecha_cierre, tiene_reservas=tiene_reservas,
            tiene_cuentas_pagar=tiene_cuentas_pagar, notas_cierre=notas_cierre
        )
    
    def activar(self, fecha_apertura: datetime) -> 'Vigencia':
        if not self.es_futura:
            raise ValueError('Solo se pueden activar vigencias futuras')
        if fecha_apertura.year != self.anio or fecha_apertura.month != 1 or fecha_apertura.day != 1:
            raise ValueError('Fecha de apertura debe ser 01/01 del año de la vigencia')
        return Vigencia(
            anio=self.anio, estado=EstadoVigencia.ABIERTA, empresa_id=self.empresa_id,
            tipo_periodo=self.tipo_periodo, fecha_apertura=fecha_apertura
        )
    
    def __str__(self) -> str:
        estado_str = self.estado.value
        if self.tiene_rezago:
            rezago = []
            if self.tiene_reservas:
                rezago.append('RP')
            if self.tiene_cuentas_pagar:
                rezago.append('CPP')
            estado_str += f' (Rezago: {", ".join(rezago)})'
        return f'Vigencia {self.anio} - {estado_str}'

