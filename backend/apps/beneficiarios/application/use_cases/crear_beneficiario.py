"""
Use case: crear beneficiario.

Orquestación ligera. En F3.6.1 no introducimos eventos ni outbox
(eso queda para F3.6.5). Aquí sólo encapsulamos la creación con las
validaciones del dominio y la auditoría mínima.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.beneficiarios.models import Beneficiario


class CrearBeneficiarioUseCase:
    """
    Caso de uso para crear un beneficiario delegando validaciones al dominio.

    Uso:
        uc = CrearBeneficiarioUseCase()
        beneficiario = uc.execute(empresa=emp, datos={...}, created_by='admin')
    """

    @transaction.atomic
    def execute(
        self,
        *,
        empresa: Any,
        datos: dict[str, Any],
        created_by: str = "",
    ) -> Beneficiario:
        """
        Crea un beneficiario.

        Args:
            empresa: instancia ``Empresa`` (tenant).
            datos: diccionario con los campos del beneficiario.
            created_by: identificador del usuario que crea el registro.

        Returns:
            ``Beneficiario`` persistido.

        Raises:
            django.core.exceptions.ValidationError: si las reglas del dominio fallan.
        """
        beneficiario = Beneficiario(
            empresa=empresa,
            created_by=created_by,
            **datos,
        )
        beneficiario.save()  # save() invoca full_clean() → domain.rules
        return beneficiario
