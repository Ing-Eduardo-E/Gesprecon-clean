"""
F4.1 — Use cases de integración Empleado ↔ Beneficiario.

Casos de uso de la capa de aplicación que orquestan validaciones del
dominio, normalización y persistencia para la integración con el módulo
Beneficiarios. **No** introducen migraciones ni tocan el cálculo de
nómina existente: solo proveen helpers reutilizables por el ViewSet, los
tests y, en el futuro, los consumidores de eventos
``beneficiarios.actualizado.v1``.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from apps.nomina.domain.services.normalizacion_empleado import (
    normalizar_cargo,
    normalizar_codigo_empleado,
    normalizar_numero_cuenta,
    normalizar_tipo_cuenta,
)
from apps.nomina.domain.services.validaciones_empleado import (
    validar_beneficiario_para_empleado,
    validar_datos_bancarios,
    validar_estado_empleado,
    validar_fechas_contrato,
    validar_tipo_contrato,
)
from django.db import transaction

# Subconjunto de campos del Beneficiario que el Empleado replica en su
# propia tabla (los nombres/apellidos/identificación son ``@property`` y
# se leen siempre desde Beneficiario).
CAMPOS_REPLICABLES_DESDE_BENEFICIARIO: tuple[str, ...] = (
    "tipo_cuenta",
    "numero_cuenta",
)


@dataclass(frozen=True)
class ResultadoSincronizacion:
    """Resultado de un pull desde Beneficiario hacia Empleado."""
    sincronizado: bool
    campos: tuple[str, ...]
    motivo: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "sincronizado": self.sincronizado,
            "campos": list(self.campos),
            "motivo": self.motivo,
        }


# ---------------------------------------------------------------------------
# Vincular un Beneficiario existente como Empleado
# ---------------------------------------------------------------------------

@transaction.atomic
def vincular_beneficiario_a_empleado(
    *,
    beneficiario,
    empresa,
    codigo: str,
    cargo: str,
    fecha_ingreso,
    salario_base,
    tipo_contrato: str,
    estado: str = "activo",
    extras: Mapping[str, Any] | None = None,
):
    """
    Crea un ``Empleado`` a partir de un ``Beneficiario`` ya existente.

    - Valida la aptitud del Beneficiario (tipo_persona, tipo_beneficiario).
    - Normaliza campos textuales antes de guardar.
    - Valida datos contractuales mínimos.
    - No emite eventos (eso vendrá en F4.9).
    """
    from apps.nomina.infrastructure.models.empleados import Empleado

    validar_beneficiario_para_empleado(beneficiario)
    if beneficiario.empresa_id != empresa.id:
        from django.core.exceptions import ValidationError
        raise ValidationError("El beneficiario pertenece a otra empresa.")

    # Verifica que no exista ya un empleado vinculado a este beneficiario.
    if Empleado.objects.filter(beneficiario=beneficiario).exists():
        from django.core.exceptions import ValidationError
        raise ValidationError(
            "El beneficiario ya tiene un empleado de nómina vinculado."
        )

    codigo_norm = normalizar_codigo_empleado(codigo)
    cargo_norm = normalizar_cargo(cargo)
    if not codigo_norm:
        from django.core.exceptions import ValidationError
        raise ValidationError("El código del empleado es obligatorio.")
    if not cargo_norm:
        from django.core.exceptions import ValidationError
        raise ValidationError("El cargo del empleado es obligatorio.")

    validar_tipo_contrato(tipo_contrato)
    validar_estado_empleado(estado)
    validar_fechas_contrato(fecha_ingreso=fecha_ingreso, fecha_retiro=None)

    payload: dict[str, Any] = {
        "empresa": empresa,
        "beneficiario": beneficiario,
        "codigo": codigo_norm,
        "cargo": cargo_norm,
        "fecha_ingreso": fecha_ingreso,
        "salario_base": salario_base,
        "tipo_contrato": tipo_contrato,
        "estado": estado,
    }
    if extras:
        payload.update(extras)

    # Validación de datos bancarios si vinieron en extras.
    validar_datos_bancarios(
        banco_id=payload.get("banco_id") or getattr(payload.get("banco"), "id", None),
        tipo_cuenta=payload.get("tipo_cuenta"),
        numero_cuenta=payload.get("numero_cuenta"),
    )

    if payload.get("tipo_cuenta"):
        payload["tipo_cuenta"] = normalizar_tipo_cuenta(payload["tipo_cuenta"])
    if payload.get("numero_cuenta"):
        payload["numero_cuenta"] = normalizar_numero_cuenta(payload["numero_cuenta"])

    empleado = Empleado.objects.create(**payload)
    return empleado


# ---------------------------------------------------------------------------
# Pull: sincroniza un Empleado a partir de su Beneficiario.
# ---------------------------------------------------------------------------

def sincronizar_empleado_desde_beneficiario(
    empleado,
    *,
    campos: Iterable[str] | None = None,
) -> ResultadoSincronizacion:
    """
    Aplica al Empleado los valores actuales del Beneficiario vinculado para
    los campos en ``CAMPOS_REPLICABLES_DESDE_BENEFICIARIO``.

    Esta función es el contraparte *consumidora* del evento
    ``beneficiarios.actualizado.v1``. Mientras no exista el consumer real
    (F4.9), también se invoca directamente desde el ViewSet/Beneficiarios.

    Args:
        empleado: instancia ya cargada (con ``beneficiario`` accesible).
        campos: subconjunto opcional a sincronizar. Si es ``None``, se
            consideran todos los replicables.

    Returns:
        ``ResultadoSincronizacion``.
    """
    if empleado is None or getattr(empleado, "beneficiario", None) is None:
        return ResultadoSincronizacion(False, (), "sin_beneficiario")

    beneficiario = empleado.beneficiario
    candidatos = set(CAMPOS_REPLICABLES_DESDE_BENEFICIARIO)
    if campos is not None:
        candidatos &= set(campos)

    if not candidatos:
        return ResultadoSincronizacion(False, (), "nada_que_sincronizar")

    a_actualizar: list[str] = []
    for campo in candidatos:
        nuevo = getattr(beneficiario, campo, None)
        actual = getattr(empleado, campo, None)
        if nuevo != actual:
            setattr(empleado, campo, nuevo)
            a_actualizar.append(campo)

    if not a_actualizar:
        return ResultadoSincronizacion(False, (), "sin_cambios_reales")

    empleado.save(update_fields=a_actualizar + ["updated_at"])
    return ResultadoSincronizacion(True, tuple(sorted(a_actualizar)), "ok")


__all__ = [
    "CAMPOS_REPLICABLES_DESDE_BENEFICIARIO",
    "ResultadoSincronizacion",
    "vincular_beneficiario_a_empleado",
    "sincronizar_empleado_desde_beneficiario",
]
