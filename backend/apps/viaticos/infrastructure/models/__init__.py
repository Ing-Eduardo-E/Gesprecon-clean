"""
Modelos Django del módulo de Viáticos
"""
from .escala_viaticos import EscalaViaticos, RangoEscalaViaticos
from .configuracion_viaticos import ConfiguracionViaticos
from .comision_servicio import ComisionServicio
from .documento_viatico import DocumentoViatico

__all__ = [
    'EscalaViaticos',
    'RangoEscalaViaticos',
    'ConfiguracionViaticos',
    'ComisionServicio',
    'DocumentoViatico',
]
