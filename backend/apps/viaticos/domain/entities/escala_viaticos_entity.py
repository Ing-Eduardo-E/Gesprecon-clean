"""
Entidad de dominio: Escala de Viáticos.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import date
from typing import Optional


@dataclass
class RangoEscalaEntity:
    id: Optional[int] = None
    numero: int = 0
    salario_desde: Decimal = Decimal('0')
    salario_hasta: Optional[Decimal] = None
    valor_diario_dentro_depto: Decimal = Decimal('0')
    valor_diario_fuera_depto: Decimal = Decimal('0')


@dataclass
class EscalaViaticosEntity:
    id: Optional[int] = None
    empresa_id: Optional[int] = None
    vigencia_id: Optional[int] = None
    numero_resolucion: str = ''
    fecha_resolucion: Optional[date] = None
    activa: bool = True
    rangos: list[RangoEscalaEntity] = field(default_factory=list)

    def obtener_valor_diario(self, salario_base: Decimal, tipo_destino: str) -> Decimal:
        """Busca en la escala el rango que contiene el salario."""
        for rango in sorted(self.rangos, key=lambda r: r.numero):
            if rango.salario_desde <= salario_base:
                if rango.salario_hasta is None or salario_base <= rango.salario_hasta:
                    if tipo_destino == 'DENTRO_DEPTO':
                        return rango.valor_diario_dentro_depto
                    else:
                        return rango.valor_diario_fuera_depto
        raise ValueError(f"No se encontró rango de escala para salario {salario_base}")
