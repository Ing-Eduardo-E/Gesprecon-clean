"""
Entidad de dominio: Comisión de Servicio.
"""
from dataclasses import dataclass
from decimal import Decimal
from datetime import date, datetime
from typing import Optional


@dataclass
class ComisionServicioEntity:
    id: Optional[int] = None
    empresa_id: Optional[int] = None
    vigencia_id: Optional[int] = None
    numero: str = ''
    empleado_id: Optional[int] = None
    cargo_empleado: str = ''
    salario_base_empleado: Decimal = Decimal('0')
    tipo_destino: str = ''
    municipio_destino: str = ''
    departamento_destino: str = ''
    objeto_comision: str = ''
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    dias_comision: int = 0
    pernocta: bool = True
    valor_diario_viatico: Decimal = Decimal('0')
    factor_pernoctacion: Decimal = Decimal('1.00')
    subtotal_viaticos: Decimal = Decimal('0')
    incluye_transporte: bool = False
    tipo_transporte: str = ''
    valor_transporte: Decimal = Decimal('0')
    valor_total: Decimal = Decimal('0')
    estado: str = 'BORRADOR'

    def calcular_totales(self):
        """Calcula subtotal y total a partir de los valores base."""
        self.subtotal_viaticos = (
            self.valor_diario_viatico * self.factor_pernoctacion * self.dias_comision
        )
        self.valor_total = self.subtotal_viaticos + self.valor_transporte

    def calcular_dias(self):
        """Calcula días de comisión a partir de fechas."""
        if self.fecha_inicio and self.fecha_fin:
            delta = self.fecha_fin - self.fecha_inicio
            self.dias_comision = delta.days + 1  # Incluye ambos extremos
