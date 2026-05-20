"""Capa de presentación HTTP para el módulo Beneficiarios.

F3.6.2 — expone los componentes reutilizables para la API REST:

    from apps.beneficiarios.presentation.api import (
        BeneficiarioFilter,
        BeneficiariosPagination,
    )
"""

from apps.beneficiarios.presentation.api.filters import BeneficiarioFilter
from apps.beneficiarios.presentation.api.pagination import BeneficiariosPagination

__all__ = [
    "BeneficiarioFilter",
    "BeneficiariosPagination",
]
