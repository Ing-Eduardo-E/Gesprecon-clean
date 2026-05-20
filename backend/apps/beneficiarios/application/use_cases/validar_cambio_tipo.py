"""
F3.6.3 Bloque C — Validación del cambio de ``tipo_beneficiario``.

Antes de aceptar un PATCH/PUT que cambie ``tipo_beneficiario`` se verifica
que el beneficiario no tenga vínculos activos cuyos módulos exijan un tipo
incompatible con el nuevo valor:

- Si tiene ``empleado_nomina``               → nuevo tipo ∈ TIPOS_NOMINA
- Si actúa como contratista / interventor    → nuevo tipo ∈ TIPOS_CONTRATISTA
- Si actúa como supervisor                   → nuevo tipo ∈ TIPOS_SUPERVISOR
- Si es responsable presupuestal             → nuevo tipo ∈ TIPOS_RESPONSABLE_PRESUPUESTAL
- Si figura como tercero contable            → nuevo tipo ∈ TIPOS_TERCERO_CONTABLE

Reutiliza ``verificar_relaciones`` para detectar qué accessors están
poblados; mapea cada accessor a su dominio funcional y aplica el conjunto
de tipos requeridos.
"""

from __future__ import annotations

from apps.beneficiarios.domain.rules.integraciones import (
    TIPOS_RESPONSABLE_PRESUPUESTAL,
    TIPOS_TERCERO_CONTABLE,
    _coerce_tipo,
)
from apps.beneficiarios.models.beneficiario import (
    TIPOS_CONTRATISTA,
    TIPOS_NOMINA,
    TIPOS_SUPERVISOR,
)

# Accessor (related_name resuelto) → (dominio, conjunto de tipos requeridos)
# Mantener alineado con ``verificar_eliminacion._ETIQUETAS_REL``.
_ACCESSOR_A_DOMINIO: dict[str, tuple[str, set]] = {
    # ── Nómina ────────────────────────────────────────────────────────────
    "empleado_nomina": ("nomina", TIPOS_NOMINA),
    # ── Contratación ──────────────────────────────────────────────────────
    "contratos_como_contratista": ("contratacion", TIPOS_CONTRATISTA),
    "contratos_supervisados": ("contratacion", TIPOS_SUPERVISOR),
    # ── Presupuesto (responsable / firmante) ──────────────────────────────
    "cdps_responsable": ("presupuesto", TIPOS_RESPONSABLE_PRESUPUESTAL),
    "roles_responsable": ("presupuesto", TIPOS_RESPONSABLE_PRESUPUESTAL),
    "roles_responsable_sistema": ("presupuesto", TIPOS_RESPONSABLE_PRESUPUESTAL),
    # ── Presupuesto (tercero / pagado) ────────────────────────────────────
    "registros_presupuestales": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "ingresos_reconocidos": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "ingresos_recaudados": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "ordenes_pago_np_recibidas": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "deducciones_recibidas": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "reintegros_ingresos": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    # ── Contabilidad ──────────────────────────────────────────────────────
    "detalles_egreso_nomina": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "detalles_pila": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "soportes_contables": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "cuentas_por_cobrar": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "cuentas_por_pagar": ("contabilidad", TIPOS_TERCERO_CONTABLE),
    "registros_bdme": ("contabilidad", TIPOS_TERCERO_CONTABLE),
}


def _set_values(tipos_set) -> set[str]:
    return {getattr(t, "value", t) for t in tipos_set}


def _accesors_poblados(beneficiario) -> list[str]:
    """
    Devuelve la lista de ``related_name`` con datos vivos.

    Inspecciona las relaciones inversas del modelo directamente (similar a
    ``verificar_relaciones``) pero retornando los nombres de accessor para
    poder mapearlos a dominio funcional.
    """
    from django.db.models import OneToOneRel  # local: evita ciclos a la carga

    poblados: list[str] = []
    for rel in beneficiario._meta.related_objects:
        accessor = rel.get_accessor_name()
        try:
            related = getattr(beneficiario, accessor)
        except Exception:  # noqa: S112,BLE001
            continue
        if isinstance(rel, OneToOneRel):
            if related is not None:
                poblados.append(accessor)
            continue
        try:
            if related.exists():
                poblados.append(accessor)
        except Exception:  # noqa: S112,BLE001
            continue
    return poblados


def validar_cambio_tipo(beneficiario, nuevo_tipo) -> dict | None:
    """
    Verifica que ``nuevo_tipo`` sea compatible con los vínculos activos
    del beneficiario en otros módulos.

    Retorna ``None`` si el cambio es seguro; de lo contrario un dict con
    el formato::

        {
            "error": "No se puede cambiar tipo_beneficiario ...",
            "detalle": "Existen vínculos activos que exigen ...",
            "bloqueos": {
                "nomina": ["empleado_nomina"],
                "contratacion": ["contratos_como_contratista"],
                ...
            },
            "tipos_requeridos": {
                "nomina": ["EMPLEADO", "PENSIONADO", ...],
                ...
            },
        }
    """
    tipo_actual = _coerce_tipo(beneficiario.tipo_beneficiario)
    nuevo = _coerce_tipo(nuevo_tipo)
    if nuevo is None or nuevo == tipo_actual:
        return None

    bloqueos: dict[str, list[str]] = {}
    tipos_requeridos: dict[str, set[str]] = {}

    for accessor in _accesors_poblados(beneficiario):
        mapping = _ACCESSOR_A_DOMINIO.get(accessor)
        if mapping is None:
            continue
        dominio, tipos_validos = mapping
        valores_validos = _set_values(tipos_validos)
        if nuevo in valores_validos:
            continue
        bloqueos.setdefault(dominio, []).append(accessor)
        tipos_requeridos.setdefault(dominio, set()).update(valores_validos)

    if not bloqueos:
        return None

    return {
        "error": (
            "No se puede cambiar tipo_beneficiario: existen vínculos "
            "activos en otros módulos que exigen un tipo compatible."
        ),
        "detalle": (
            "Anule o reasigne los registros bloqueantes antes de cambiar el tipo del beneficiario."
        ),
        "bloqueos": bloqueos,
        "tipos_requeridos": {
            dominio: sorted(valores) for dominio, valores in tipos_requeridos.items()
        },
    }


__all__ = ["validar_cambio_tipo"]
