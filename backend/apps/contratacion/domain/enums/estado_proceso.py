"""
Estados del Proceso de Contratación
"""
from enum import Enum


class EstadoProceso(str, Enum):
    """Estados de un proceso de contratación"""
    BORRADOR = "BORRADOR"
    PUBLICADO = "PUBLICADO"
    EN_EVALUACION = "EN_EVALUACION"
    EVALUADO = "EVALUADO"
    ADJUDICADO = "ADJUDICADO"
    EN_FIRMA = "EN_FIRMA"
    EN_EJECUCION = "EN_EJECUCION"
    EN_SUPERVISION = "EN_SUPERVISION"
    FINALIZADO = "FINALIZADO"
    LIQUIDADO = "LIQUIDADO"
    DESIERTO = "DESIERTO"
    CANCELADO = "CANCELADO"

    @classmethod
    def get_choices(cls):
        return [(item.value, cls.get_display_name(item.value)) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        names = {
            cls.BORRADOR: "Borrador",
            cls.PUBLICADO: "Publicado",
            cls.EN_EVALUACION: "En Evaluación",
            cls.EVALUADO: "Evaluado",
            cls.ADJUDICADO: "Adjudicado",
            cls.EN_FIRMA: "En Firma",
            cls.EN_EJECUCION: "En Ejecución",
            cls.EN_SUPERVISION: "En Supervisión",
            cls.FINALIZADO: "Finalizado",
            cls.LIQUIDADO: "Liquidado",
            cls.DESIERTO: "Desierto",
            cls.CANCELADO: "Cancelado",
        }
        return names.get(value, value)
