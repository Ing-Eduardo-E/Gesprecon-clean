"""Documentos contractuales, plantillas Jinja2, normativa, checklist."""

from __future__ import annotations

import hashlib

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel
from contratos.models import Contrato
from procesos.models import ProcesoContratacion


def hash_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


class DocumentoContractual(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    contrato = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name="documentos",
    )
    tipo_documento = models.CharField(max_length=80)
    version = models.PositiveIntegerField(default=1)
    sha256 = models.CharField(max_length=64, blank=True, default="")
    archivo_url = models.URLField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "documento_contractual"
        ordering = ("tenant_id", "contrato_id", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("contrato", "tipo_documento", "version"),
                name="uniq_doc_tipo_version",
            ),
        ]


class PlantillaProceso(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    nombre = models.CharField(max_length=200)
    tipo = models.CharField(max_length=80)        # ej. ESTUDIO_PREVIO, CONTRATO, ACTA
    contenido_jinja2 = models.TextField()

    class Meta:
        db_table = "plantilla_proceso"
        ordering = ("tenant_id", "tipo", "nombre")
        constraints = [
            models.UniqueConstraint(
                fields=("tenant_id", "tipo", "nombre"),
                name="uniq_plantilla_tenant_tipo_nombre",
            ),
        ]


class NormativaContractual(UUIDPKModel, TimestampedModel):
    """Normativa global — no es por tenant; catálogo nacional."""

    codigo = models.CharField(max_length=60, unique=True)
    descripcion = models.CharField(max_length=300)
    articulo = models.CharField(max_length=120, blank=True, default="")
    fuente = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = "normativa_contractual"
        ordering = ("codigo",)


class ChecklistProcesoContratacion(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    proceso = models.ForeignKey(
        ProcesoContratacion, on_delete=models.CASCADE, related_name="checklists",
    )
    items = models.JSONField(default=list)

    class Meta:
        db_table = "checklist_proceso"
