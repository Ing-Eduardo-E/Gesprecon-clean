"""
Etapas del proceso de contratación
"""
from enum import Enum

class EtapaProceso(str, Enum):
    """Etapas contractuales para SIA OBSERVA"""
    PRECONTRACTUAL = "PRECONTRACTUAL"
    CONTRACTUAL = "CONTRACTUAL"
    EJECUCION = "EJECUCION"
    POSTCONTRACTUAL = "POSTCONTRACTUAL"

    @classmethod
    def get_choices(cls):
        return [(item.value, cls.get_display_name(item.value)) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        names = {
            cls.PRECONTRACTUAL: "Precontractual (Planeación)",
            cls.CONTRACTUAL: "Contractual (Legalización)",
            cls.EJECUCION: "Ejecución",
            cls.POSTCONTRACTUAL: "Postcontractual (Cierre)",
        }
        return names.get(value, value)
