"""Estados del Contrato"""
from enum import Enum

class EstadoContrato(str, Enum):
    BORRADOR = "BORRADOR"
    PERFECCIONADO = "PERFECCIONADO"
    EN_EJECUCION = "EN_EJECUCION"
    SUSPENDIDO = "SUSPENDIDO"
    TERMINADO = "TERMINADO"
    LIQUIDADO = "LIQUIDADO"
    ANULADO = "ANULADO"

    @classmethod
    def get_choices(cls):
        return [(item.value, item.value.replace("_", " ").title()) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        return value.replace("_", " ").title()
