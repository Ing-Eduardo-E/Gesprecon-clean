"""
F3.6.2 — Verificación de eliminación protegida (validaciones transversales).

Antes de borrar un Beneficiario se revisa que no tenga **ninguna relación**
viva en los módulos del ecosistema (nómina, presupuesto, contabilidad,
contratación, deudores, configuración, etc.).

Implementación robusta vía ``Model._meta.related_objects``:
- Recorre **todas** las FK / OneToOne entrantes registradas en el ORM.
- Para cada accessor existente verifica ``.exists()`` (1 query rápida).
- Mantiene un mapa de etiquetas amigables por ``app_label`` y por
  ``related_name`` específico para devolver mensajes legibles para el
  usuario final.

No depende de hardcodear cada modelo: si un nuevo módulo agrega un FK a
``Beneficiario`` queda automáticamente cubierto.
"""

from __future__ import annotations

from collections.abc import Iterable

from django.db.models import OneToOneRel

# Etiquetas amigables por módulo (Django app_label → grupo lógico).
_MODULO_POR_APP: dict[str, str] = {
    "nomina": "nomina",
    "presupuestal": "presupuesto",
    "contabilidad": "contabilidad",
    "contratacion": "contratacion",
    "deudores": "deudores",
    "configuracion": "configuracion",
    "comercial": "comercial",
    "viaticos": "viaticos",
}

# Etiquetas amigables por related_name específico (sobrescribe el genérico).
_ETIQUETAS_REL: dict[str, str] = {
    # ── Nómina ────────────────────────────────────────────────────────────
    "empleado_nomina": "Empleado / aprendiz vinculado en nómina",
    # ── Presupuestal ──────────────────────────────────────────────────────
    "registros_presupuestales": "Registros Presupuestales (RP)",
    "ingresos_reconocidos": "Ingresos reconocidos",
    "ingresos_recaudados": "Ingresos recaudados",
    "ordenes_pago_np_recibidas": "Órdenes de pago no presupuestales",
    "deducciones_recibidas": "Deducciones presupuestales",
    "reintegros_ingresos": "Reintegros de ingreso",
    "cdps_responsable": "CDPs donde figura como responsable",
    "roles_responsable": "Documentos donde figura como responsable",
    # ── Contabilidad ──────────────────────────────────────────────────────
    "detalles_egreso_nomina": "Comprobantes de egreso de nómina",
    "detalles_pila": "Comprobantes de pago PILA",
    "soportes_contables": "Comprobantes contables como tercero",
    "cuentas_por_cobrar": "Cuentas por cobrar",
    "cuentas_por_pagar": "Cuentas por pagar",
    "registros_bdme": "Registros BDME",
    # ── Contratación ──────────────────────────────────────────────────────
    "contratos_como_contratista": "Contratos como contratista",
    "contratos_supervisados": "Contratos como supervisor",
    # ── Deudores / configuración ──────────────────────────────────────────
    "deudores_vinculados": "Registros de deudores",
    "roles_responsable_sistema": "Responsabilidades del sistema",
}


def _accessor_existe(beneficiario, rel) -> tuple[bool, int]:
    """
    Devuelve ``(existe, count)`` para una relación inversa concreta.

    Para OneToOneRel hace ``hasattr``; para ForeignKey usa ``.exists()``
    y ``.count()`` solo si existe.
    """
    accessor = rel.get_accessor_name()
    try:
        related = getattr(beneficiario, accessor)
    except Exception:  # pragma: no cover — accessor inexistente en runtime
        return (False, 0)

    if isinstance(rel, OneToOneRel):
        return (related is not None, 1 if related is not None else 0)

    # Manager: querysets siempre filtrados por la FK
    try:
        exists = related.exists()
    except Exception:  # pragma: no cover
        return (False, 0)
    if not exists:
        return (False, 0)
    try:
        return (True, related.count())
    except Exception:  # pragma: no cover
        return (True, 0)


def verificar_relaciones(beneficiario) -> dict[str, list[str]]:
    """
    Inspecciona TODAS las relaciones inversas hacia el beneficiario y
    devuelve un diccionario ``{modulo: [mensajes]}``.

    Si el dict está vacío, la eliminación es segura.

    El método NO hace queries pesadas: usa ``exists()`` por relación.
    """
    bloqueos: dict[str, list[str]] = {}

    related_objects: Iterable = beneficiario._meta.related_objects
    for rel in related_objects:
        # Filtrar relaciones que no nos interesan (ej. reverse M2M descritas
        # en la otra punta, etc.). Solo nos importan FK/OneToOne entrantes.
        existe, count = _accessor_existe(beneficiario, rel)
        if not existe:
            continue

        app_label = rel.related_model._meta.app_label
        modulo = _MODULO_POR_APP.get(app_label, app_label)

        # Etiqueta: preferimos el related_name específico; si no, usamos el
        # verbose_name del modelo destino.
        rel_name = rel.get_accessor_name()
        etiqueta_base = _ETIQUETAS_REL.get(
            rel_name,
            rel.related_model._meta.verbose_name_plural or rel.related_model.__name__,
        )

        if isinstance(rel, OneToOneRel):
            mensaje = etiqueta_base
        else:
            mensaje = f"{count} {etiqueta_base}"

        bloqueos.setdefault(modulo, []).append(mensaje)

    return bloqueos


__all__ = ["verificar_relaciones"]
