"""
Archivo de modelos principal para la app de viáticos.
Importa modelos desde la capa de infraestructura para compatibilidad con Django.
"""
from .infrastructure.models import (
    EscalaViaticos,
    RangoEscalaViaticos,
    ConfiguracionViaticos,
    ComisionServicio,
    DocumentoViatico,
)

__all__ = [
    'EscalaViaticos',
    'RangoEscalaViaticos',
    'ConfiguracionViaticos',
    'ComisionServicio',
    'DocumentoViatico',
]
