"""
Modalidades de Selección según legislación colombiana y SIA OBSERVA
Ley 1150 de 2007, Decreto 1082 de 2015
"""
from enum import Enum


class ModalidadSeleccion(str, Enum):
    """
    Modalidades de selección de contratistas alineadas con la matriz de SIA
    OBSERVA. El régimen especial se divide en público/privado porque SIA los
    exige como modalidades separadas.
    """
    LICITACION_PUBLICA = "LICITACION_PUBLICA"
    SELECCION_ABREVIADA = "SELECCION_ABREVIADA"
    CONCURSO_MERITOS = "CONCURSO_MERITOS"
    CONTRATACION_DIRECTA = "CONTRATACION_DIRECTA"
    MINIMA_CUANTIA = "MINIMA_CUANTIA"
    ESAL = "ESAL"
    ACUERDO_MARCO_PRECIOS = "ACUERDO_MARCO_PRECIOS"
    APP = "APP"
    REGIMEN_ESPECIAL_PUBLICO = "REGIMEN_ESPECIAL_PUBLICO"
    REGIMEN_ESPECIAL_PRIVADO = "REGIMEN_ESPECIAL_PRIVADO"

    @classmethod
    def get_choices(cls):
        """Retorna tuplas para usar en Django choices"""
        return [(item.value, cls.get_display_name(item.value)) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        """Retorna el nombre para mostrar"""
        names = {
            cls.LICITACION_PUBLICA: "Licitación Pública",
            cls.SELECCION_ABREVIADA: "Selección Abreviada",
            cls.CONCURSO_MERITOS: "Concurso de Méritos",
            cls.MINIMA_CUANTIA: "Mínima Cuantía",
            cls.CONTRATACION_DIRECTA: "Contratación Directa",
            cls.ESAL: "ESAL Art. 355",
            cls.ACUERDO_MARCO_PRECIOS: "Acuerdo Marco de Precios",
            cls.APP: "APP",
            cls.REGIMEN_ESPECIAL_PUBLICO: "Régimen Especial - Derecho Público",
            cls.REGIMEN_ESPECIAL_PRIVADO: "Régimen Especial - Derecho Privado",
        }
        return names.get(value, value)
