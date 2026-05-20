"""
F3.6.4 — Importación profesional de Beneficiarios desde Excel.

Pipeline:
1. Validar archivo y existencia de hoja ``Beneficiarios``.
2. Leer filas en dicts conservando posición original (``row_number``).
3. Normalizar cada valor (identificación, teléfono, email, texto).
4. Detectar duplicados existentes en la empresa (omitir, no contar como
   error).
5. Validar fila por fila usando el ``BeneficiarioCreateUpdateSerializer``.
6. Si **strict_atomic=True** y aparece cualquier error → rollback completo
   (savepoint Django) y devolver reporte sin haber creado nada.
7. Si **strict_atomic=False** → omitir filas con error y persistir las
   válidas.

Reporte de salida (dict)::

    {
        "total": int,
        "creados": int,
        "omitidos": int,
        "errores": int,
        "rolled_back": bool,
        "detalles": [
            {
                "fila": 7,
                "identificacion": "...",
                "status": "creado"|"omitido"|"error",
                "mensaje": "...",
            },
            ...
        ],
    }
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from typing import Any

import openpyxl
from django.db import transaction

from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.serializers import BeneficiarioCreateUpdateSerializer

from .template import HEADERS

_COLUMNAS_ESPERADAS = set(HEADERS)


class ExcelImportError(Exception):
    """Error de estructura del archivo Excel (no aplica rollback)."""


# ----------------------------------------------------------------------
# Normalización
# ----------------------------------------------------------------------


def _es_vacio(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    if isinstance(v, str) and v.strip() == "":
        return True
    return False


def _texto(v: Any) -> str:
    if _es_vacio(v):
        return ""
    s = str(v).strip()
    if s.lower() in ("nan", "none", "null"):
        return ""
    return s


def _normalizar_identificacion(v: Any) -> str:
    s = _texto(v)
    if not s:
        return ""
    s = s.replace(".", "")
    s = s.replace(" - ", "-").replace(" -", "-").replace("- ", "-")
    s = " ".join(s.split())
    return s.upper()


def _normalizar_telefono(v: Any) -> str:
    s = _texto(v)
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"[^\d\s\+\-\(\)]", "", s)
    return " ".join(s.split()).strip()


# ----------------------------------------------------------------------
# Pipeline
# ----------------------------------------------------------------------


def _leer_filas(file_obj) -> list[dict[str, Any]]:
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    if "Beneficiarios" not in wb.sheetnames:
        wb.close()
        raise ExcelImportError('La hoja "Beneficiarios" no existe en el archivo.')
    ws = wb["Beneficiarios"]
    encabezados: list[str] = []
    for cell in next(ws.iter_rows(min_row=1, max_row=1)):
        encabezados.append(str(cell.value).strip() if cell.value is not None else "")

    if not _COLUMNAS_ESPERADAS.issubset(set(encabezados)):
        faltantes = _COLUMNAS_ESPERADAS - set(encabezados)
        wb.close()
        raise ExcelImportError(f"Encabezados faltantes en la hoja: {', '.join(sorted(faltantes))}")

    filas: list[dict[str, Any]] = []
    for row_cells in ws.iter_rows(min_row=2):
        fila: dict[str, Any] = {}
        for idx, header in enumerate(encabezados):
            if idx < len(row_cells):
                fila[header] = row_cells[idx].value
            else:
                fila[header] = None
        if all(_es_vacio(v) for v in fila.values()):
            continue
        filas.append(fila)
    wb.close()
    return filas


def _payload_desde_fila(fila: dict[str, Any]) -> dict[str, Any]:
    return {
        "tipo_beneficiario": _texto(fila.get("tipo_beneficiario")),
        "tipo_persona": _texto(fila.get("tipo_persona")),
        "tipo_identificacion": _texto(fila.get("tipo_identificacion")),
        "numero_identificacion": _normalizar_identificacion(fila.get("numero_identificacion")),
        "primer_nombre": _texto(fila.get("primer_nombre")),
        "segundo_nombre": _texto(fila.get("segundo_nombre")),
        "primer_apellido": _texto(fila.get("primer_apellido")),
        "segundo_apellido": _texto(fila.get("segundo_apellido")),
        "razon_social": _texto(fila.get("razon_social")),
        "fecha_nacimiento": _texto(fila.get("fecha_nacimiento")) or None,
        "direccion": _texto(fila.get("direccion")),
        "ciudad": _texto(fila.get("ciudad")),
        "departamento": _texto(fila.get("departamento")),
        "telefono": _normalizar_telefono(fila.get("telefono")),
        "email": _texto(fila.get("email")),
        "cargo": _texto(fila.get("cargo")),
        "clase_empleado": _texto(fila.get("clase_empleado")),
        "estado": "ACTIVO",
    }


def importar_beneficiarios_xlsx(
    *,
    file_obj,
    empresa,
    request,
    created_by: str = "",
    strict_atomic: bool = True,
) -> dict[str, Any]:
    """
    Procesa el archivo Excel y devuelve el reporte estructurado.

    Args:
        file_obj: archivo abierto (UploadedFile, BytesIO).
        empresa: ``Empresa`` destino (multi-tenant).
        request: ``Request`` DRF (necesario para el contexto del serializer).
        created_by: nombre/email del usuario que importa.
        strict_atomic: si True, cualquier error revierte toda la importación.

    Raises:
        ExcelImportError: si la estructura del archivo es inválida.
    """
    filas = _leer_filas(file_obj)

    reporte: dict[str, Any] = {
        "total": len(filas),
        "creados": 0,
        "omitidos": 0,
        "errores": 0,
        "rolled_back": False,
        "detalles": [],
    }

    if not filas:
        return reporte

    nids_empresa = set(
        Beneficiario.objects.filter(empresa=empresa).values_list("numero_identificacion", flat=True)
    )

    sid = transaction.savepoint()
    try:
        for index, fila in enumerate(filas):
            row_number = index + 2
            data = _payload_desde_fila(fila)
            nid = data.get("numero_identificacion") or ""

            if not nid:
                reporte["errores"] += 1
                reporte["detalles"].append(
                    {
                        "fila": row_number,
                        "identificacion": "",
                        "status": "error",
                        "mensaje": "numero_identificacion vacío",
                    }
                )
                continue

            if nid in nids_empresa:
                reporte["omitidos"] += 1
                reporte["detalles"].append(
                    {
                        "fila": row_number,
                        "identificacion": nid,
                        "status": "omitido",
                        "mensaje": "Ya existe en la empresa",
                    }
                )
                continue

            serializer = BeneficiarioCreateUpdateSerializer(
                data=data,
                context={"request": request},
            )
            if not serializer.is_valid():
                reporte["errores"] += 1
                reporte["detalles"].append(
                    {
                        "fila": row_number,
                        "identificacion": nid,
                        "status": "error",
                        "mensaje": _format_errors(serializer.errors),
                    }
                )
                continue

            serializer.save(empresa=empresa, created_by=created_by)
            nids_empresa.add(nid)
            reporte["creados"] += 1
            reporte["detalles"].append(
                {
                    "fila": row_number,
                    "identificacion": nid,
                    "status": "creado",
                    "mensaje": "OK",
                }
            )

        if strict_atomic and reporte["errores"] > 0:
            transaction.savepoint_rollback(sid)
            reporte["rolled_back"] = True
            reporte["creados"] = 0
            for det in reporte["detalles"]:
                if det["status"] == "creado":
                    det["status"] = "rolled_back"
                    det["mensaje"] = "Revertido por errores en otras filas"
        else:
            transaction.savepoint_commit(sid)
    except Exception:
        transaction.savepoint_rollback(sid)
        raise

    return reporte


def _format_errors(errors: Iterable | dict) -> str:
    if isinstance(errors, dict):
        partes = []
        for campo, msgs in errors.items():
            if isinstance(msgs, list | tuple):
                partes.append(f"{campo}: {'; '.join(str(m) for m in msgs)}")
            else:
                partes.append(f"{campo}: {msgs}")
        return " | ".join(partes)
    return str(errors)


__all__ = ["ExcelImportError", "importar_beneficiarios_xlsx"]
