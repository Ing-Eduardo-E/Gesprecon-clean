"""Estados del Documento Contractual"""
from enum import Enum

class EstadoDocumento(str, Enum):
    BORRADOR = "BORRADOR"
    EN_REVISION = "EN_REVISION"
    APROBADO = "APROBADO"
    FIRMADO = "FIRMADO"
    PUBLICADO = "PUBLICADO"
    ANULADO = "ANULADO"

    @classmethod
    def get_choices(cls):
        return [(item.value, item.value.replace("_", " ").title()) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        return value.replace("_", " ").title()
