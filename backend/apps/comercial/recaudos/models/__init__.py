"""
Modelos del submódulo Recaudos

Incluye modelos para:
- Acuerdos de pago
- Cuotas de acuerdos
- Pagos aplicados a acuerdos
"""

from .acuerdo_pago import AcuerdoPago, CuotaAcuerdoPago, PagoAcuerdo, EstadoAcuerdo

__all__ = [
    'AcuerdoPago',
    'CuotaAcuerdoPago',
    'PagoAcuerdo',
    'EstadoAcuerdo',
]
