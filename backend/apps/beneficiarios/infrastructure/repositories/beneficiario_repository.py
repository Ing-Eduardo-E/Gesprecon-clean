"""
Repositorio de acceso al ORM para Beneficiario.

Aísla el acceso a la base de datos del resto de la aplicación.
Todos los métodos exigen ``tenant_id`` (== empresa_id) para evitar
fugas entre tenants.
"""

from __future__ import annotations

from collections.abc import Iterable

from django.db.models import QuerySet

from apps.beneficiarios.models import Beneficiario


class BeneficiarioRepository:
    """Repositorio CRUD básico para ``Beneficiario``."""

    def listar(self, *, tenant_id: int) -> QuerySet[Beneficiario]:
        return Beneficiario.objects.filter(empresa_id=tenant_id)

    def obtener(self, *, tenant_id: int, pk: int) -> Beneficiario | None:
        return Beneficiario.objects.filter(empresa_id=tenant_id, pk=pk).first()

    def obtener_por_identificacion(
        self, *, tenant_id: int, numero_identificacion: str
    ) -> Beneficiario | None:
        return Beneficiario.objects.filter(
            empresa_id=tenant_id,
            numero_identificacion=numero_identificacion,
        ).first()

    def existe_identificacion(self, *, tenant_id: int, numero_identificacion: str) -> bool:
        return Beneficiario.objects.filter(
            empresa_id=tenant_id,
            numero_identificacion=numero_identificacion,
        ).exists()

    def activos(self, *, tenant_id: int) -> QuerySet[Beneficiario]:
        return self.listar(tenant_id=tenant_id).filter(estado="ACTIVO")

    def por_tipos(self, *, tenant_id: int, tipos: Iterable[str]) -> QuerySet[Beneficiario]:
        return self.listar(tenant_id=tenant_id).filter(tipo_beneficiario__in=list(tipos))
