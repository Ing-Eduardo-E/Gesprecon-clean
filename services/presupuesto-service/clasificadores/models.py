"""ClasificadorPresupuestal — dimensiones complementarias (CUIPO, BPIN, etc.)."""

from __future__ import annotations

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel


class ClasificadorPresupuestal(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    codigo = models.CharField(max_length=50)
    nombre = models.CharField(max_length=300)
    descripcion = models.TextField(blank=True, default="")
    nivel = models.PositiveSmallIntegerField(default=1)
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True,
        related_name="children",
    )

    class Meta:
        db_table = "clasificador_presupuestal"
        ordering = ("tenant_id", "codigo")
        constraints = [
            models.UniqueConstraint(
                fields=("tenant_id", "codigo"),
                name="uniq_clasificador_tenant_codigo",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.codigo} {self.nombre}"
