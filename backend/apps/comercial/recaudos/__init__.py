"""
Submódulo de Recaudos - Módulo Comercial

Este submódulo gestiona todo lo relacionado con recaudos, mora,
acuerdos de pago y aplicación inteligente de pagos (FIFO).

Responsabilidades:
- Cálculo automático de intereses de mora
- Gestión de cartera vencida
- Acuerdos de pago según normativa CRA
- Aplicación FIFO de pagos parciales
- Reportes de cartera

Normativa aplicable:
- Ley 142 de 1994 (Artículo 140)
- Resolución CRA 750/2016
- Código Civil Arts. 1653-1654
"""

from .models import AcuerdoPago, CuotaAcuerdoPago, PagoAcuerdo, EstadoAcuerdo
from .services import CarteraService

__all__ = [
    # Models
    'AcuerdoPago',
    'CuotaAcuerdoPago',
    'PagoAcuerdo',
    'EstadoAcuerdo',

    # Services
    'CarteraService',
]
