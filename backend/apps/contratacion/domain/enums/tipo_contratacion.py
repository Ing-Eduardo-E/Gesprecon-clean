"""
Tipos de Contratación según legislación colombiana y SIA OBSERVA
"""
from enum import Enum


class TipoContratacion(str, Enum):
    """
    Tipos de contratación pública en Colombia
    """
    OBRA_PUBLICA = "OBRA_PUBLICA"
    CONSULTORIA = "CONSULTORIA"
    PRESTACION_SERVICIOS = "PRESTACION_SERVICIOS"
    COMPRAVENTA = "COMPRAVENTA"
    SUMINISTRO = "SUMINISTRO"
    CONCESION = "CONCESION"
    ENCARGO_FIDUCIARIO = "ENCARGO_FIDUCIARIO"
    FIDUCIA_PUBLICA = "FIDUCIA_PUBLICA"
    ARRENDAMIENTO = "ARRENDAMIENTO"
    INTERVENTORIA = "INTERVENTORIA"
    
    # Nuevos segun SIA OBSERVA
    COMODATO = "COMODATO"
    CONVENIO_INTERADMIN = "CONVENIO_INTERADMIN"
    CONVENIO_COOPERACION = "CONVENIO_COOPERACION"
    CONVENIO_ASOCIACION_ESAL = "CONVENIO_ASOCIACION_ESAL"
    EMPRESTITO = "EMPRESTITO"
    SEGUROS = "SEGUROS"
    APOYO_GESTION = "APOYO_GESTION"
    ORDEN_COMPRA_AMP = "ORDEN_COMPRA_AMP"
    ASOCIACION_PUBLICO_PRIVADA = "ASOCIACION_PUBLICO_PRIVADA"

    @classmethod
    def get_choices(cls):
        return [(item.value, cls.get_display_name(item.value)) for item in cls]

    @classmethod
    def get_display_name(cls, value):
        names = {
            cls.OBRA_PUBLICA: "Obra Pública",
            cls.CONSULTORIA: "Consultoría",
            cls.PRESTACION_SERVICIOS: "Prestación de Servicios",
            cls.COMPRAVENTA: "Compraventa",
            cls.SUMINISTRO: "Suministro",
            cls.CONCESION: "Concesión",
            cls.ENCARGO_FIDUCIARIO: "Encargo Fiduciario",
            cls.FIDUCIA_PUBLICA: "Fiducia Pública",
            cls.ARRENDAMIENTO: "Arrendamiento",
            cls.INTERVENTORIA: "Interventoría",
            cls.COMODATO: "Comodato",
            cls.CONVENIO_INTERADMIN: "Convenio Interadministrativo",
            cls.CONVENIO_COOPERACION: "Convenio de Cooperación",
            cls.CONVENIO_ASOCIACION_ESAL: "Convenio de Asociación ESAL",
            cls.EMPRESTITO: "Empréstito/Deuda Pública",
            cls.SEGUROS: "Seguros",
            cls.APOYO_GESTION: "Apoyo a la Gestión",
            cls.ORDEN_COMPRA_AMP: "Orden de Compra (AMP)",
            cls.ASOCIACION_PUBLICO_PRIVADA: "APP",
        }
        return names.get(value, value)
