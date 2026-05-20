"""Tipos de Garantía"""
from enum import Enum

class TipoGarantia(str, Enum):
    CUMPLIMIENTO = "CUMPLIMIENTO"
    PAGO_SALARIOS = "PAGO_SALARIOS"
    PAGO_PRESTACIONES = "PAGO_PRESTACIONES"
    CALIDAD_SERVICIO = "CALIDAD_SERVICIO"
    CALIDAD_BIENES = "CALIDAD_BIENES"
    ESTABILIDAD_OBRA = "ESTABILIDAD_OBRA"
    MANEJO_ANTICIPO = "MANEJO_ANTICIPO"
    RESPONSABILIDAD_CIVIL = "RESPONSABILIDAD_CIVIL"

    @classmethod
    def get_choices(cls):
        return [(item.value, item.value.replace("_", " ").title()) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        return value.replace("_", " ").title()
