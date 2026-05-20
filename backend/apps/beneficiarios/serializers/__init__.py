"""
Serializers del módulo de Beneficiarios
"""

from .beneficiario_serializers import (
    BeneficiarioCreateUpdateSerializer,
    BeneficiarioDetailSerializer,
    BeneficiarioListSerializer,
)

__all__ = [
    "BeneficiarioListSerializer",
    "BeneficiarioDetailSerializer",
    "BeneficiarioCreateUpdateSerializer",
]
