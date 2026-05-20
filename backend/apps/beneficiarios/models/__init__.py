"""
Modelos del módulo de Beneficiarios
"""

from .beneficiario import (
    TIPOS_CONTRATISTA,
    TIPOS_ENTIDAD_SS,
    TIPOS_NOMINA,
    TIPOS_SUPERVISOR,
    Beneficiario,
    ClaseEmpleado,
    EstadoBeneficiario,
    TipoBeneficiario,
    TipoIdentificacion,
    TipoPersona,
)

__all__ = [
    "Beneficiario",
    "TipoBeneficiario",
    "ClaseEmpleado",
    "TipoIdentificacion",
    "TipoPersona",
    "EstadoBeneficiario",
    # Grupos de tipos para validación por módulo
    "TIPOS_CONTRATISTA",
    "TIPOS_SUPERVISOR",
    "TIPOS_NOMINA",
    "TIPOS_ENTIDAD_SS",
]
