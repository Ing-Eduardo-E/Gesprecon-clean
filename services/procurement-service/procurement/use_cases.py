"""Casos de uso del dominio contractual."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from django.db import transaction
from rest_framework.exceptions import ValidationError

from contratos.models import Contrato, EstadoContrato
from estudios_previos.models import EstudioPrevio
from garantias.models import EstadoGarantia, Garantia
from liquidacion.models import Liquidacion
from modificaciones_contrato.models import ModificacionContrato
from proc_outbox.publish import enqueue_event
from procesos.models import EstadoProceso, ProcesoContratacion
from procurement.models import DocumentoContractual
from procurement.validators import (
    validar_modalidad,
    validar_modificacion_contrato,
    validar_porcentaje_garantia,
    validar_secciones_estudio_previo,
)
from supervision.models import Supervision


def _enqueue(event_type: str, data: dict[str, Any], *, tenant_id: uuid.UUID) -> None:
    enqueue_event(event_type, data, tenant_id=tenant_id)


@transaction.atomic
def crear_proceso(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    objeto: str, modalidad: str, valor_estimado: Decimal | str = "0",
    cdp_id: uuid.UUID | None = None,
) -> ProcesoContratacion:
    validar_modalidad(modalidad)
    proceso = ProcesoContratacion.objects.create(
        tenant_id=tenant_id, cdp_id=cdp_id,
        objeto=objeto, modalidad=modalidad,
        valor_estimado=Decimal(str(valor_estimado)),
        estado=EstadoProceso.BORRADOR,
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "contratacion.proceso.creado.v1",
        {
            "proceso_id": str(proceso.id),
            "objeto": proceso.objeto,
            "modalidad": proceso.modalidad,
            "valor_estimado": str(proceso.valor_estimado),
            "cdp_id": str(cdp_id) if cdp_id else None,
        },
        tenant_id=tenant_id,
    )
    return proceso


@transaction.atomic
def crear_proceso_desde_cdp(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    cdp_id: uuid.UUID, objeto: str, modalidad: str,
    valor_estimado: Decimal | str,
) -> ProcesoContratacion:
    """Spec: crear proceso amarrado a un CDP existente en presupuesto-service.

    La validación remota del CDP queda fuera del use case puro (vista o
    decorador inyectan ``validar_cdp`` para no acoplar a HTTP aquí).
    """
    return crear_proceso(
        tenant_id=tenant_id, user_id=user_id,
        cdp_id=cdp_id, objeto=objeto, modalidad=modalidad,
        valor_estimado=valor_estimado,
    )


@transaction.atomic
def crear_contrato_desde_rp(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    proceso_id: uuid.UUID, rp_id: uuid.UUID,
    contratista_id: uuid.UUID, supervisor_id: uuid.UUID | None,
    valor: Decimal | str, fecha_inicio, fecha_fin,
) -> Contrato:
    proceso = ProcesoContratacion.objects.get(id=proceso_id, tenant_id=tenant_id)
    if proceso.estado in (EstadoProceso.ANULADO, EstadoProceso.CERRADO):
        raise ValidationError({"proceso": f"Estado {proceso.estado} no admite contratos."})

    contrato = Contrato.objects.create(
        tenant_id=tenant_id, proceso=proceso, rp_id=rp_id,
        contratista_id=contratista_id, supervisor_id=supervisor_id,
        valor=Decimal(str(valor)), fecha_inicio=fecha_inicio, fecha_fin=fecha_fin,
        estado=EstadoContrato.PERFECCIONADO,
        created_by=user_id, updated_by=user_id,
    )
    if proceso.estado == EstadoProceso.BORRADOR:
        proceso.estado = EstadoProceso.ADJUDICADO
        proceso.save(update_fields=["estado", "updated_at"])

    _enqueue(
        "contratacion.contrato.creado.v1",
        {
            "contrato_id": str(contrato.id),
            "proceso_id": str(proceso.id),
            "rp_id": str(rp_id),
            "contratista_id": str(contratista_id),
            "valor": str(contrato.valor),
        },
        tenant_id=tenant_id,
    )
    return contrato


@transaction.atomic
def clonar_proceso(*, proceso: ProcesoContratacion,
                    user_id: uuid.UUID | None) -> ProcesoContratacion:
    clone = ProcesoContratacion.objects.create(
        tenant_id=proceso.tenant_id, cdp_id=None,
        objeto=f"(Copia) {proceso.objeto}",
        modalidad=proceso.modalidad,
        valor_estimado=proceso.valor_estimado,
        estado=EstadoProceso.BORRADOR,
        created_by=user_id, updated_by=user_id,
    )

    last = (proceso.estudios_previos.order_by("-version").first())
    if last is not None:
        EstudioPrevio.objects.create(
            tenant_id=clone.tenant_id, proceso=clone,
            version=1, secciones=dict(last.secciones or {}),
            created_by=user_id, updated_by=user_id,
        )

    _enqueue(
        "contratacion.proceso.creado.v1",
        {
            "proceso_id": str(clone.id),
            "objeto": clone.objeto, "modalidad": clone.modalidad,
            "valor_estimado": str(clone.valor_estimado),
            "cdp_id": None,
            "clonado_de": str(proceso.id),
        },
        tenant_id=clone.tenant_id,
    )
    return clone


@transaction.atomic
def crear_estudio_previo(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    proceso: ProcesoContratacion, secciones: dict[str, str],
) -> EstudioPrevio:
    validar_secciones_estudio_previo(secciones)
    next_version = (
        proceso.estudios_previos.order_by("-version").values_list("version", flat=True)
        .first() or 0
    ) + 1
    estudio = EstudioPrevio.objects.create(
        tenant_id=tenant_id, proceso=proceso,
        version=next_version, secciones=secciones,
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "contratacion.documento.creado.v1",
        {
            "tipo": "ESTUDIO_PREVIO",
            "proceso_id": str(proceso.id),
            "estudio_id": str(estudio.id),
            "version": estudio.version,
            "sha256": estudio.sha256,
        },
        tenant_id=tenant_id,
    )
    return estudio


# ──────────────────────────────────────────────────────────────────────
# Fase B — Casos de uso adicionales
# ──────────────────────────────────────────────────────────────────────

@transaction.atomic
def publicar_proceso(
    *, proceso: ProcesoContratacion, user_id: uuid.UUID | None,
) -> ProcesoContratacion:
    """Pasa el proceso de BORRADOR/EN_ESTUDIO → PUBLICADO."""
    if proceso.estado not in (EstadoProceso.BORRADOR, EstadoProceso.EN_ESTUDIO):
        raise ValidationError({
            "estado": f"No se puede publicar desde estado {proceso.estado}.",
        })
    proceso.estado = EstadoProceso.PUBLICADO
    proceso.updated_by = user_id
    proceso.save(update_fields=["estado", "updated_by", "updated_at"])
    _enqueue(
        "contratacion.proceso.actualizado.v1",
        {
            "proceso_id": str(proceso.id),
            "changed_fields": ["estado"],
            "estado": proceso.estado,
        },
        tenant_id=proceso.tenant_id,
    )
    return proceso


@transaction.atomic
def anular_proceso(
    *, proceso: ProcesoContratacion, user_id: uuid.UUID | None,
    motivo: str = "",
) -> ProcesoContratacion:
    """Anula un proceso. No permitido si tiene contratos perfeccionados."""
    if proceso.estado == EstadoProceso.ANULADO:
        raise ValidationError({"estado": "Proceso ya está anulado."})
    if proceso.contratos.exclude(estado=EstadoContrato.ANULADO).exists():
        raise ValidationError({
            "proceso": "No se puede anular: existen contratos activos.",
        })
    proceso.estado = EstadoProceso.ANULADO
    proceso.updated_by = user_id
    proceso.save(update_fields=["estado", "updated_by", "updated_at"])
    _enqueue(
        "contratacion.proceso.actualizado.v1",
        {
            "proceso_id": str(proceso.id),
            "changed_fields": ["estado"],
            "estado": proceso.estado,
            "motivo": motivo,
        },
        tenant_id=proceso.tenant_id,
    )
    return proceso


@transaction.atomic
def actualizar_estudio_previo(
    *, estudio: EstudioPrevio, user_id: uuid.UUID | None,
    secciones: dict[str, str],
) -> EstudioPrevio:
    """Crea una NUEVA versión de un estudio previo (los anteriores se preservan)."""
    return crear_estudio_previo(
        tenant_id=estudio.tenant_id, user_id=user_id,
        proceso=estudio.proceso, secciones=secciones,
    )


@transaction.atomic
def crear_garantia(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    contrato: Contrato, tipo: str, aseguradora: str, numero_poliza: str,
    fecha_inicio, fecha_fin, valor_asegurado: Decimal | str,
) -> Garantia:
    """Crea póliza de garantía. Valida cobertura mínima vs valor de contrato."""
    valor_dec = Decimal(str(valor_asegurado))
    validar_porcentaje_garantia(
        tipo_garantia=tipo,
        valor_asegurado=valor_dec,
        valor_contrato=contrato.valor,
    )
    if fecha_fin < fecha_inicio:
        raise ValidationError({"fecha_fin": "Debe ser posterior a fecha_inicio."})

    garantia = Garantia.objects.create(
        tenant_id=tenant_id, contrato=contrato,
        tipo=tipo, aseguradora=aseguradora, numero_poliza=numero_poliza,
        fecha_inicio=fecha_inicio, fecha_fin=fecha_fin,
        valor_asegurado=valor_dec,
        estado=EstadoGarantia.VIGENTE,
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "contratacion.documento.creado.v1",
        {
            "tipo": "GARANTIA",
            "contrato_id": str(contrato.id),
            "documento_id": str(garantia.id),
            "version": 1,
        },
        tenant_id=tenant_id,
    )
    return garantia


@transaction.atomic
def aprobar_garantia(
    *, garantia: Garantia, user_id: uuid.UUID | None,
) -> Garantia:
    """Marca la garantía como vigente y aprobada (idempotente)."""
    if garantia.estado in (EstadoGarantia.EJECUTADA, EstadoGarantia.ANULADA):
        raise ValidationError({
            "estado": f"No se puede aprobar garantía en estado {garantia.estado}.",
        })
    garantia.estado = EstadoGarantia.VIGENTE
    garantia.updated_by = user_id
    garantia.save(update_fields=["estado", "updated_by", "updated_at"])
    _enqueue(
        "contratacion.contrato.actualizado.v1",
        {
            "contrato_id": str(garantia.contrato_id),
            "changed_fields": ["garantia_aprobada"],
            "garantia_id": str(garantia.id),
        },
        tenant_id=garantia.tenant_id,
    )
    return garantia


@transaction.atomic
def crear_modificacion(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    contrato: Contrato, tipo: str, valor: Decimal | str, dias: int,
    descripcion: str, fecha,
) -> ModificacionContrato:
    """Crea otrosí/adición/prórroga validando reglas Ley 80 art. 40 par."""
    valor_dec = Decimal(str(valor))
    validar_modificacion_contrato(
        tipo=tipo, valor_modificacion=valor_dec,
        valor_contrato_original=contrato.valor,
        dias_modificacion=dias,
    )

    mod = ModificacionContrato.objects.create(
        tenant_id=tenant_id, contrato=contrato,
        tipo=tipo, valor=valor_dec, dias=dias,
        descripcion=descripcion, fecha=fecha,
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "contratacion.modificacion.creada.v1",
        {
            "modificacion_id": str(mod.id),
            "contrato_id": str(contrato.id),
            "tipo": mod.tipo,
            "valor": str(mod.valor),
            "dias": mod.dias,
            "fecha": mod.fecha.isoformat(),
        },
        tenant_id=tenant_id,
    )
    return mod


@transaction.atomic
def aprobar_modificacion(
    *, mod: ModificacionContrato, user_id: uuid.UUID | None,
) -> ModificacionContrato:
    """Aplica la modificación al contrato (suma valor o días)."""
    contrato = mod.contrato
    cambios: list[str] = []
    if mod.valor:
        contrato.valor = (contrato.valor + mod.valor).quantize(Decimal("0.01"))
        cambios.append("valor")
    if mod.dias and contrato.fecha_fin is not None:
        from datetime import timedelta
        contrato.fecha_fin = contrato.fecha_fin + timedelta(days=mod.dias)
        cambios.append("fecha_fin")

    contrato.updated_by = user_id
    if cambios:
        contrato.save(update_fields=[*cambios, "updated_by", "updated_at"])

    _enqueue(
        "contratacion.contrato.actualizado.v1",
        {
            "contrato_id": str(contrato.id),
            "changed_fields": cambios or ["modificacion_aprobada"],
            "modificacion_id": str(mod.id),
        },
        tenant_id=contrato.tenant_id,
    )
    return mod


@transaction.atomic
def crear_supervision(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    contrato: Contrato, supervisor_id: uuid.UUID,
) -> Supervision:
    """Asigna supervisor a un contrato. Lanza evento contrato.actualizado."""
    supervision = Supervision.objects.create(
        tenant_id=tenant_id, contrato=contrato,
        supervisor_id=supervisor_id, informes=[],
        created_by=user_id, updated_by=user_id,
    )
    if contrato.supervisor_id != supervisor_id:
        contrato.supervisor_id = supervisor_id
        contrato.updated_by = user_id
        contrato.save(update_fields=["supervisor_id", "updated_by", "updated_at"])

    _enqueue(
        "contratacion.contrato.actualizado.v1",
        {
            "contrato_id": str(contrato.id),
            "changed_fields": ["supervisor_id"],
            "supervisor_id": str(supervisor_id),
        },
        tenant_id=tenant_id,
    )
    return supervision


@transaction.atomic
def registrar_seguimiento(
    *, supervision: Supervision, user_id: uuid.UUID | None,
    informe: dict[str, Any],
) -> Supervision:
    """Anexa un informe al array `supervision.informes`."""
    if not isinstance(informe, dict) or not informe:
        raise ValidationError({"informe": "Debe ser un objeto no vacío."})

    actuales = list(supervision.informes or [])
    actuales.append(informe)
    supervision.informes = actuales
    supervision.updated_by = user_id
    supervision.save(update_fields=["informes", "updated_by", "updated_at"])

    _enqueue(
        "contratacion.documento.creado.v1",
        {
            "tipo": "INFORME_SUPERVISION",
            "contrato_id": str(supervision.contrato_id),
            "documento_id": str(supervision.id),
            "version": len(actuales),
        },
        tenant_id=supervision.tenant_id,
    )
    return supervision


@transaction.atomic
def iniciar_liquidacion(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    contrato: Contrato, acta: dict[str, Any], fecha,
) -> Liquidacion:
    """Crea liquidación validando estado del contrato."""
    from procurement.validators import validar_liquidacion
    validar_liquidacion(estado_contrato=contrato.estado)

    if hasattr(contrato, "liquidacion"):
        raise ValidationError({"contrato": "Contrato ya tiene liquidación."})

    liq = Liquidacion.objects.create(
        tenant_id=tenant_id, contrato=contrato,
        acta=acta, fecha=fecha,
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "contratacion.liquidacion.creada.v1",
        {
            "liquidacion_id": str(liq.id),
            "contrato_id": str(contrato.id),
            "fecha": liq.fecha.isoformat(),
        },
        tenant_id=tenant_id,
    )
    return liq


@transaction.atomic
def cerrar_liquidacion(
    *, liquidacion: Liquidacion, user_id: uuid.UUID | None,
) -> Liquidacion:
    """Cierra la liquidación: contrato → LIQUIDADO."""
    contrato = liquidacion.contrato
    if contrato.estado == EstadoContrato.LIQUIDADO:
        return liquidacion

    contrato.estado = EstadoContrato.LIQUIDADO
    contrato.updated_by = user_id
    contrato.save(update_fields=["estado", "updated_by", "updated_at"])

    _enqueue(
        "contratacion.contrato.actualizado.v1",
        {
            "contrato_id": str(contrato.id),
            "changed_fields": ["estado"],
            "estado": contrato.estado,
            "liquidacion_id": str(liquidacion.id),
        },
        tenant_id=contrato.tenant_id,
    )
    return liquidacion


@transaction.atomic
def registrar_documento(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    contrato: Contrato, tipo_documento: str, contenido_bytes: bytes,
    archivo_url: str = "", metadata: dict[str, Any] | None = None,
) -> DocumentoContractual:
    """Registra un documento contractual con hash SHA-256 y versionado."""
    import hashlib

    sha256 = hashlib.sha256(contenido_bytes).hexdigest()
    ultima = (
        DocumentoContractual.objects
        .filter(contrato=contrato, tipo_documento=tipo_documento)
        .order_by("-version")
        .values_list("version", flat=True)
        .first()
    )
    version = (ultima or 0) + 1

    doc = DocumentoContractual.objects.create(
        tenant_id=tenant_id, contrato=contrato,
        tipo_documento=tipo_documento, version=version, sha256=sha256,
        archivo_url=archivo_url, metadata=metadata or {},
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "contratacion.documento.creado.v1",
        {
            "tipo": tipo_documento,
            "contrato_id": str(contrato.id),
            "documento_id": str(doc.id),
            "version": doc.version,
            "sha256": doc.sha256,
        },
        tenant_id=tenant_id,
    )
    return doc


@transaction.atomic
def generar_documento(
    *, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    contrato: Contrato, tipo_documento: str,
    template_source: str, contexto: dict[str, Any],
    formato: str = "PDF",
) -> DocumentoContractual:
    """Renderiza un documento (Jinja2 → PDF/Word) y lo registra."""
    from procurement.rendering import (
        PDFGeneratorService,
        TemplateRendererService,
        WordGeneratorService,
    )

    if formato not in ("PDF", "DOCX"):
        raise ValidationError({"formato": "Solo PDF o DOCX."})

    html = TemplateRendererService().render(
        template_source=template_source, context=contexto,
    )
    if formato == "PDF":
        contenido = PDFGeneratorService().render_pdf(html=html)
    else:
        contenido = WordGeneratorService().render_docx(html=html)

    return registrar_documento(
        tenant_id=tenant_id, user_id=user_id,
        contrato=contrato, tipo_documento=tipo_documento,
        contenido_bytes=contenido,
        metadata={"formato": formato, "renderer": "jinja2"},
    )
