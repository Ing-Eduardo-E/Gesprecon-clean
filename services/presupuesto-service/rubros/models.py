"""RubroPresupuestal — clasificación presupuestal jerárquica.

`tipo` distingue ingreso/gasto. `nivel` permite árbol n-ario; `parent` apunta
al nodo padre. Multi-tenant por `tenant_id` (no FK).
"""

from __future__ import annotations

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel


class TipoRubro(models.TextChoices):
    INGRESO = "INGRESO", "Ingreso"
    GASTO = "GASTO", "Gasto"


class RubroPresupuestal(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    codigo = models.CharField(max_length=50)
    nombre = models.CharField(max_length=300)
    tipo = models.CharField(max_length=10, choices=TipoRubro.choices)
    nivel = models.PositiveSmallIntegerField(default=1)
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True,
        related_name="children",
    )

    class Meta:
        db_table = "rubro_presupuestal"
        ordering = ("tenant_id", "codigo")
        constraints = [
            models.UniqueConstraint(
                fields=("tenant_id", "codigo"),
                name="uniq_rubro_tenant_codigo",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "tipo"]),
        ]

    def __str__(self) -> str:
        return f"{self.codigo} {self.nombre}"
