"""Estados del Estudio Previo"""
from enum import Enum

class EstadoEstudio(str, Enum):
    BORRADOR = "BORRADOR"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"
    EN_REVISION = "EN_REVISION"

    @classmethod
    def get_choices(cls):
        return [(item.value, item.value.replace("_", " ").title()) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        return value.replace("_", " ").title()
