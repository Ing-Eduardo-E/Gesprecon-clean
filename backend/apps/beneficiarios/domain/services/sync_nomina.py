"""
F3.6.3 Bloque D — Sincronización ligera Beneficiario → Empleado de nómina.

Cuando un Beneficiario tipo EMPLEADO/APRENDIZ tiene vínculo activo con
``nomina.Empleado`` (OneToOne ``empleado_nomina``), los cambios sobre los
datos personales / bancarios del Beneficiario deben replicarse a los
campos del Empleado que mantienen una copia escribible (datos bancarios
de nómina).

Reglas:
- Se opera **solo** si ``beneficiario.empleado_nomina`` existe.
- Se sincronizan únicamente los campos listados en
  ``CAMPOS_SINCRONIZABLES`` que cambien en este PATCH/PUT.
- Campos personales (nombres, apellidos, tipo/numero identificación) viven
  como ``@property`` en Empleado y se leen desde Beneficiario — no hay
  copia que actualizar, pero permitimos que el caller los liste sin
  romper (se filtran silenciosamente).
- Campos contractuales (cargo, salario, tipo_contrato, fechas, EPS, ARL,
  etc.) NO se tocan jamás — pertenecen al dominio nómina.
- ``banco`` se omite porque el Beneficiario referencia un
  ``CatalogoEntidad`` distinto al ``nomina.Banco`` que usa Empleado; el
  mapping requiere conocimiento de catálogos externo a este servicio.
- Save con ``update_fields`` para minimizar la transacción.
"""

from __future__ import annotations

from collections.abc import Iterable

# Subset de campos que SÍ tienen contraparte escribible en Empleado.
# Mantener alineado con apps.nomina.infrastructure.models.empleados.Empleado.
CAMPOS_SINCRONIZABLES = {
    "tipo_cuenta",
    "numero_cuenta",
}

# Campos personales que viven como @property en Empleado (se ignoran
# silenciosamente cuando aparecen en ``campos_cambiados``).
CAMPOS_PERSONALES_PROPERTY = {
    "primer_nombre",
    "segundo_nombre",
    "primer_apellido",
    "segundo_apellido",
    "razon_social",
    "tipo_identificacion",
    "numero_identificacion",
}

# Lista negra absoluta — pertenecen al dominio nómina, no se tocan.
CAMPOS_CONTRACTUALES = {
    "cargo",
    "salario_base",
    "subsidio_transporte",
    "subsidio_alimentacion",
    "auxilio_conectividad",
    "tipo_contrato",
    "tipo_salario",
    "tipo_cotizante_pila",
    "fecha_ingreso",
    "fecha_retiro",
    "estado",
    "centro_costo",
    "centro_costo_id",
    "tipo_asignacion_cc",
    "area",
    "eps",
    "fondo_pension",
    "fondo_cesantias",
    "caja_compensacion",
    "arl",
    "clase_riesgo_arl",
    "es_salario_integral",
    "alto_riesgo_pension",
    "tiene_horas_extras",
    "codigo",
    # banco intencionalmente excluido (catálogo distinto en cada lado)
    "banco",
    "banco_id",
}


def sincronizar_empleado_si_existe(
    beneficiario,
    *,
    campos_cambiados: Iterable[str] | None = None,
) -> dict:
    """
    Replica los campos pertinentes desde el Beneficiario hacia su
    ``empleado_nomina`` (si existe). Idempotente y silenciosa cuando no
    hay vínculo o no hay campos a sincronizar.

    Args:
        beneficiario: instancia ``Beneficiario`` ya guardada.
        campos_cambiados: nombres de campos que cambiaron en este request.
            Si es ``None`` se sincronizan **todos** los campos en
            ``CAMPOS_SINCRONIZABLES`` (modo "full resync").

    Returns:
        dict ``{"sincronizado": bool, "campos": [...], "motivo": "..."}``.
        ``sincronizado`` es ``True`` cuando se ejecutó un ``save()`` real
        sobre el Empleado.
    """
    empleado = _empleado_vinculado(beneficiario)
    if empleado is None:
        return {"sincronizado": False, "campos": [], "motivo": "sin_empleado"}

    if campos_cambiados is None:
        candidatos = set(CAMPOS_SINCRONIZABLES)
    else:
        candidatos = set(campos_cambiados)

    # Descartar campos contractuales que el caller haya colado por error.
    candidatos -= CAMPOS_CONTRACTUALES
    # Descartar campos personales que solo existen como property.
    candidatos -= CAMPOS_PERSONALES_PROPERTY
    # Restringir a los efectivamente sincronizables.
    candidatos &= CAMPOS_SINCRONIZABLES

    if not candidatos:
        return {"sincronizado": False, "campos": [], "motivo": "nada_que_sincronizar"}

    a_actualizar: list[str] = []
    for campo in candidatos:
        nuevo_valor = getattr(beneficiario, campo, None)
        actual = getattr(empleado, campo, None)
        if nuevo_valor != actual:
            setattr(empleado, campo, nuevo_valor)
            a_actualizar.append(campo)

    if not a_actualizar:
        return {"sincronizado": False, "campos": [], "motivo": "sin_cambios_reales"}

    empleado.save(update_fields=a_actualizar + ["updated_at"])
    return {"sincronizado": True, "campos": sorted(a_actualizar), "motivo": "ok"}


def _empleado_vinculado(beneficiario):
    """Devuelve ``Empleado`` vinculado o ``None``. No rompe ante OneToOne vacío."""
    try:
        return getattr(beneficiario, "empleado_nomina", None)
    except Exception:  # pragma: no cover — defensivo ante OneToOne sin valor
        return None


__all__ = [
    "CAMPOS_SINCRONIZABLES",
    "CAMPOS_PERSONALES_PROPERTY",
    "CAMPOS_CONTRACTUALES",
    "sincronizar_empleado_si_existe",
]
