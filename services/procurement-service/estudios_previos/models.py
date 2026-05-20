"""EstudioPrevio — 20 secciones Decreto 1082/2015 art. 2.2.1.1.2.1.1.

Cada estudio se versiona; ``sha256`` se calcula sobre ``secciones`` para
detectar manipulaciones. Lista canónica de secciones en ``SECCIONES_CANONICAS``.
"""

from __future__ import annotations

import hashlib
import json

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from procesos.models import ProcesoContratacion


SECCIONES_CANONICAS: tuple[str, ...] = (
    "descripcion_necesidad",
    "objeto",
    "modalidad_seleccion",
    "valor_estimado",
    "justificacion_valor",
    "plazo_ejecucion",
    "lugar_ejecucion",
    "analisis_riesgos",
    "garantias",
    "obligaciones_contratista",
    "obligaciones_contratante",
    "perfil_contratista",
    "criterios_evaluacion",
    "supervision",
    "forma_pago",
    "indicadores_ejecucion",
    "anexos_tecnicos",
    "regimen_aplicable",
    "marco_normativo",
    "consideraciones_ambientales",
)


def _hash_secciones(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class EstudioPrevio(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    proceso = models.ForeignKey(
        ProcesoContratacion, on_delete=models.CASCADE, related_name="estudios_previos",
    )
    version = models.PositiveIntegerField(default=1)
    secciones = models.JSONField(default=dict)
    sha256 = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "estudio_previo"
        ordering = ("tenant_id", "proceso_id", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("proceso", "version"), name="uniq_estudio_proceso_version",
            ),
        ]

    def save(self, *args, **kwargs):
        self.sha256 = _hash_secciones(self.secciones or {})
        super().save(*args, **kwargs)
