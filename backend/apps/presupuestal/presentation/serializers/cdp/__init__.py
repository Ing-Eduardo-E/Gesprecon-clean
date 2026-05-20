"""
Serializers del módulo CDP
"""
from .cdp_serializers import (
    CDPSerializer,
    CDPDetalleSerializer,
    CDPDetalleCreateSerializer,
    CrearCDPSerializer,
    ActualizarCDPSerializer,
    AnularCDPSerializer,
    CambiarEstadoCDPSerializer,
)

__all__ = [
    'CDPSerializer',
    'CDPDetalleSerializer',
    'CDPDetalleCreateSerializer',
    'CrearCDPSerializer',
    'ActualizarCDPSerializer',
    'AnularCDPSerializer',
    'CambiarEstadoCDPSerializer',
]
