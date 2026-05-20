"""
Enumerations for Contratación Domain
"""
from .tipo_contratacion import TipoContratacion
from .modalidad_seleccion import ModalidadSeleccion
from .estado_proceso import EstadoProceso
from .estado_contrato import EstadoContrato
from .estado_estudio import EstadoEstudio
from .tipo_garantia import TipoGarantia
from .estado_documento import EstadoDocumento
from .tipo_documento_sia import TipoDocumentoSIA

__all__ = [
    'TipoContratacion',
    'ModalidadSeleccion',
    'EstadoProceso',
    'EstadoContrato',
    'EstadoEstudio',
    'TipoGarantia',
    'EstadoDocumento',
    'TipoDocumentoSIA',
]
