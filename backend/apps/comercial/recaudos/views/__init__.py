"""
Views del submódulo Recaudos

Incluye ViewSets para:
- Gestión de acuerdos de pago
- Registro y aplicación de recaudos
- Reportes de cartera
"""

from .acuerdo_pago_viewset import AcuerdoPagoViewSet

__all__ = [
    'AcuerdoPagoViewSet',
]
