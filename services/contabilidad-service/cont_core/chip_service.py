"""Servicios CHIP / BDME / ECIC (F3.5.h).

Generadores deterministas — el mismo input produce el mismo output binario
y el mismo hash SHA-256. Esto permite firmar y comparar reportes entre
re-emisiones.

Cobertura:
- ChipBDMEService: TXT delimitado por tabulaciones, sólo deudores con
  `supera_umbral=True`.
- ChipECICService: JSON con 32 preguntas + puntaje + valoración cualitativa.
- ChipCambiosRelevantesService: JSON con lista de cambios de la vigencia.
- ReporteGeneradoService: orquesta registrar_generacion / registrar_envio /
  registrar_estado, calcula hash y guarda payload + archivo.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
from decimal import Decimal
from typing import Any

from django.core.files.base import ContentFile
from django.utils import timezone

from .models import (
    CambioRelevanteCGN,
    DeudorMorosoBDME,
    EstadoReporte,
    EvaluacionECIC,
    ReporteGenerado,
    TipoReporteCGN,
)

logger = logging.getLogger(__name__)

ZERO = Decimal("0.00")


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _serializa_json(data: dict | list) -> bytes:
    """JSON canónico — sort_keys + sin espacios + UTF-8."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


# ----------------------------------------------------------------------
# BDME — Boletín Deudores Morosos
# ----------------------------------------------------------------------


class ChipBDMEService:
    """Genera archivo BDME (TXT TAB-delimitado)."""

    COLUMNAS = (
        "identificacion",
        "nombre_tercero",
        "valor_mora",
        "dias_vencidos",
        "vigencia",
        "mes",
    )

    @classmethod
    def listar_deudores(cls, *, tenant_id, vigencia: int, mes: int) -> list[DeudorMorosoBDME]:
        return list(
            DeudorMorosoBDME.objects.filter(
                tenant_id=tenant_id,
                vigencia=vigencia,
                mes=mes,
                supera_umbral=True,
            ).order_by("identificacion", "tercero_id")
        )

    @classmethod
    def generar_archivo_bdme(
        cls, *, tenant_id, vigencia: int, mes: int
    ) -> tuple[bytes, str]:
        """Devuelve (contenido_bytes, hash_sha256).

        Formato: encabezado + N filas TAB-delimitadas + LF.
        Determinista — orden por identificacion + tercero_id.
        """
        deudores = cls.listar_deudores(tenant_id=tenant_id, vigencia=vigencia, mes=mes)
        buf = io.StringIO()
        buf.write("\t".join(cls.COLUMNAS) + "\n")
        for d in deudores:
            fila = [
                d.identificacion or "",
                d.nombre_tercero or "",
                f"{d.valor_mora:.2f}",
                str(d.dias_vencidos),
                str(d.vigencia),
                f"{d.mes:02d}",
            ]
            buf.write("\t".join(fila) + "\n")
        contenido = buf.getvalue().encode("utf-8")
        return contenido, _sha256(contenido)


# ----------------------------------------------------------------------
# ECIC — Evaluación Control Interno Contable
# ----------------------------------------------------------------------


class ECICValidationError(Exception):
    """ECIC inválido (faltan respuestas, fuera de rango, etc.)."""


class ChipECICService:
    PREGUNTAS_REQUERIDAS = tuple(f"p{n}" for n in range(1, 33))

    @classmethod
    def validar_respuestas(cls, respuestas: dict) -> None:
        faltantes = [p for p in cls.PREGUNTAS_REQUERIDAS if p not in respuestas]
        if faltantes:
            raise ECICValidationError(
                f"Faltan respuestas obligatorias: {', '.join(faltantes[:5])}"
                + ("..." if len(faltantes) > 5 else "")
            )
        for p, v in respuestas.items():
            if not p.startswith("p"):
                continue
            if v == "" or v is None:
                continue
            try:
                numero = Decimal(str(v))
            except Exception as exc:  # noqa: BLE001
                raise ECICValidationError(
                    f"Respuesta {p} no es numérica: {v!r}"
                ) from exc
            if numero < Decimal("0") or numero > Decimal("5"):
                raise ECICValidationError(
                    f"Respuesta {p} fuera de rango 0-5: {numero}"
                )

    @classmethod
    def _puntaje(cls, respuestas: dict) -> Decimal:
        total = Decimal("0")
        cuenta = 0
        for p in cls.PREGUNTAS_REQUERIDAS:
            v = respuestas.get(p)
            if v in ("", None):
                continue
            total += Decimal(str(v))
            cuenta += 1
        if cuenta == 0:
            return ZERO
        return (total / Decimal(cuenta)).quantize(Decimal("0.01"))

    @classmethod
    def _valoracion(cls, puntaje: Decimal) -> str:
        if puntaje >= Decimal("4.5"):
            return "EFICIENTE"
        if puntaje >= Decimal("3.5"):
            return "ADECUADO"
        if puntaje >= Decimal("2.5"):
            return "DEFICIENTE"
        return "INEFICIENTE"

    @classmethod
    def generar_formulario_ecic(
        cls, *, tenant_id, vigencia: int
    ) -> tuple[dict, str]:
        eval_obj = EvaluacionECIC.objects.filter(
            tenant_id=tenant_id, vigencia=vigencia,
        ).first()
        if eval_obj is None:
            raise ECICValidationError(
                f"No hay evaluación ECIC para vigencia {vigencia}."
            )
        cls.validar_respuestas(eval_obj.respuestas or {})
        puntaje = cls._puntaje(eval_obj.respuestas or {})
        valoracion = cls._valoracion(puntaje)

        if eval_obj.puntaje_total != puntaje or eval_obj.valoracion_cualitativa != valoracion:
            eval_obj.puntaje_total = puntaje
            eval_obj.valoracion_cualitativa = valoracion
            eval_obj.save(update_fields=[
                "puntaje_total", "valoracion_cualitativa", "updated_at",
            ])

        payload = {
            "tenant_id": str(tenant_id),
            "vigencia": vigencia,
            "respuestas": eval_obj.respuestas,
            "puntaje_total": str(puntaje),
            "valoracion_cualitativa": valoracion,
            "observaciones": eval_obj.observaciones,
        }
        return payload, _sha256(_serializa_json(payload))


# ----------------------------------------------------------------------
# Cambios relevantes
# ----------------------------------------------------------------------


class ChipCambiosRelevantesService:
    @classmethod
    def generar_reporte_cambios(
        cls, *, tenant_id, vigencia: int
    ) -> tuple[dict, str]:
        cambios = list(
            CambioRelevanteCGN.objects.filter(
                tenant_id=tenant_id, vigencia=vigencia,
            ).order_by("fecha", "id")
        )
        payload = {
            "tenant_id": str(tenant_id),
            "vigencia": vigencia,
            "cambios": [
                {
                    "id": str(c.id),
                    "fecha": c.fecha.isoformat(),
                    "descripcion": c.descripcion,
                    "justificacion": c.justificacion,
                }
                for c in cambios
            ],
        }
        return payload, _sha256(_serializa_json(payload))


# ----------------------------------------------------------------------
# Orquestación de ReporteGenerado
# ----------------------------------------------------------------------


class ReporteGeneradoService:
    @classmethod
    def registrar_generacion(cls, reporte: ReporteGenerado) -> ReporteGenerado:
        """Genera contenido según `tipo_reporte` y guarda payload + archivo + hash."""
        if reporte.tipo_reporte == TipoReporteCGN.BDME:
            mes = reporte.mes or 12
            contenido, hash_ = ChipBDMEService.generar_archivo_bdme(
                tenant_id=reporte.tenant_id, vigencia=reporte.vigencia, mes=mes,
            )
            reporte.archivo.save(
                f"bdme_{reporte.vigencia}_{mes:02d}.txt",
                ContentFile(contenido),
                save=False,
            )
            reporte.payload = {"bytes": len(contenido)}
        elif reporte.tipo_reporte == TipoReporteCGN.ECIC:
            payload, hash_ = ChipECICService.generar_formulario_ecic(
                tenant_id=reporte.tenant_id, vigencia=reporte.vigencia,
            )
            reporte.payload = payload
        elif reporte.tipo_reporte == TipoReporteCGN.CAMBIOS:
            payload, hash_ = ChipCambiosRelevantesService.generar_reporte_cambios(
                tenant_id=reporte.tenant_id, vigencia=reporte.vigencia,
            )
            reporte.payload = payload
        elif reporte.tipo_reporte == TipoReporteCGN.CHIP_ICPC:
            # Esqueleto — generación detallada llega en F3.5.j (XBRL R414)
            payload = {
                "tenant_id": str(reporte.tenant_id),
                "vigencia": reporte.vigencia,
                "mes": reporte.mes,
                "nota": "CHIP_ICPC esqueleto; XBRL R414 en F3.5.j",
            }
            hash_ = _sha256(_serializa_json(payload))
            reporte.payload = payload
        else:
            raise ValueError(f"Tipo de reporte no soportado: {reporte.tipo_reporte}")

        reporte.hash_contenido = hash_
        reporte.estado = EstadoReporte.GENERADO
        reporte.generado_at = timezone.now()
        reporte.save()
        return reporte

    @classmethod
    def registrar_envio(cls, reporte: ReporteGenerado) -> ReporteGenerado:
        if reporte.estado != EstadoReporte.GENERADO:
            raise ValueError("Sólo se puede enviar un reporte GENERADO.")
        reporte.estado = EstadoReporte.ENVIADO
        reporte.enviado_at = timezone.now()
        reporte.save(update_fields=["estado", "enviado_at", "updated_at"])
        return reporte

    @classmethod
    def registrar_estado(
        cls, reporte: ReporteGenerado, estado: str, respuesta: str = ""
    ) -> ReporteGenerado:
        if estado not in dict(EstadoReporte.choices):
            raise ValueError(f"Estado inválido: {estado}")
        reporte.estado = estado
        if respuesta:
            reporte.respuesta_cgn = respuesta
        reporte.save(update_fields=["estado", "respuesta_cgn", "updated_at"])
        return reporte
