"""
F4.1 — Validaciones de dominio para el Empleado de nómina.

Funciones puras que validan reglas de negocio del Empleado y del vínculo
con su Beneficiario. Cada validación lanza ``django.core.exceptions.ValidationError``
con un mensaje en español. Pensadas para invocarse desde:

- Use cases de la capa application.
- ViewSets / Serializers de la capa presentation.
- Tests unitarios.

NO hacen queries innecesarias: reciben las instancias ya cargadas.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError

# Reglas estáticas reutilizadas por tests y serializers.
TIPOS_CONTRATO_VALIDOS: frozenset[str] = frozenset({
    "termino_indefinido",
    "termino_fijo",
    "obra_labor",
    "prestacion_servicios",
    "aprendizaje",
    "nombramiento",
    "provisional",
    "carrera_administrativa",
    "libre_nombramiento",
    "pasante",
})

ESTADOS_EMPLEADO_VALIDOS: frozenset[str] = frozenset({
    "activo", "inactivo", "licencia", "incapacitado",
    "vacaciones", "suspendido", "retirado",
})

ESTADOS_NO_EDITABLES: frozenset[str] = frozenset({"retirado"})

TIPOS_BENEFICIARIO_VALIDOS_PARA_EMPLEADO: frozenset[str] = frozenset({
    "EMPLEADO", "APRENDIZ",
})


# ---------------------------------------------------------------------------
# Vínculo Beneficiario ↔ Empleado
# ---------------------------------------------------------------------------

def validar_beneficiario_para_empleado(beneficiario) -> None:
    """
    Valida que un Beneficiario sea apto para vincularse como Empleado.

    Reglas:
    - ``tipo_persona`` debe ser ``NATURAL`` (no se aceptan jurídicas).
    - ``tipo_beneficiario`` debe ser ``EMPLEADO`` o ``APRENDIZ``.
    - ``estado`` distinto de ``BLOQUEADO``.
    - Debe tener ``numero_identificacion`` no vacío.
    - Debe tener ``primer_nombre`` y ``primer_apellido`` no vacíos.
    """
    if beneficiario is None:
        raise ValidationError("El beneficiario es obligatorio para crear un empleado.")

    tipo_persona = getattr(beneficiario, "tipo_persona", None)
    if tipo_persona != "NATURAL":
        raise ValidationError(
            f"El beneficiario debe ser persona NATURAL (recibido: {tipo_persona!r})."
        )

    tipo_ben = getattr(beneficiario, "tipo_beneficiario", None)
    if tipo_ben not in TIPOS_BENEFICIARIO_VALIDOS_PARA_EMPLEADO:
        raise ValidationError(
            "El beneficiario debe ser tipo EMPLEADO o APRENDIZ "
            f"(recibido: {tipo_ben!r})."
        )

    if getattr(beneficiario, "estado", None) == "BLOQUEADO":
        raise ValidationError("El beneficiario está BLOQUEADO y no puede vincularse.")

    if not (getattr(beneficiario, "numero_identificacion", "") or "").strip():
        raise ValidationError("El beneficiario debe tener número de identificación.")

    if not (getattr(beneficiario, "primer_nombre", "") or "").strip():
        raise ValidationError("El beneficiario debe tener primer nombre.")

    if not (getattr(beneficiario, "primer_apellido", "") or "").strip():
        raise ValidationError("El beneficiario debe tener primer apellido.")


def validar_identificacion_consistente(empleado, beneficiario) -> None:
    """
    Verifica que el Empleado y el Beneficiario referencien la misma
    identificación (Empleado lee la suya como ``@property`` del Beneficiario,
    pero esta función se invoca con diccionarios candidatos antes de guardar).

    Tolera empleados aún no persistidos accediendo a ``getattr`` con default.
    """
    num_emp = getattr(empleado, "numero_identificacion", None)
    num_ben = getattr(beneficiario, "numero_identificacion", None)
    if num_emp and num_ben and str(num_emp).strip() != str(num_ben).strip():
        raise ValidationError(
            "La identificación del empleado y del beneficiario no coinciden."
        )


# ---------------------------------------------------------------------------
# Datos bancarios
# ---------------------------------------------------------------------------

TIPOS_CUENTA_VALIDOS: frozenset[str] = frozenset({"AHORROS", "CORRIENTE"})


def validar_datos_bancarios(
    *,
    banco_id: int | None,
    tipo_cuenta: str | None,
    numero_cuenta: str | None,
) -> None:
    """
    Valida coherencia entre banco / tipo_cuenta / numero_cuenta.

    Reglas:
    - O los tres están vacíos, o los tres están definidos.
    - ``tipo_cuenta`` debe estar en ``TIPOS_CUENTA_VALIDOS`` cuando se provee.
    - ``numero_cuenta`` debe contener solo dígitos cuando se provee.
    """
    tiene_banco = banco_id not in (None, "", 0)
    tiene_tipo = bool((tipo_cuenta or "").strip())
    tiene_numero = bool((numero_cuenta or "").strip())
    provistos = [tiene_banco, tiene_tipo, tiene_numero]

    if any(provistos) and not all(provistos):
        raise ValidationError(
            "Los datos bancarios son inconsistentes: si se diligencia uno "
            "(banco, tipo de cuenta o número), deben diligenciarse los tres."
        )

    if tiene_tipo:
        canon = (tipo_cuenta or "").strip().upper()
        if canon not in TIPOS_CUENTA_VALIDOS:
            raise ValidationError(
                f"Tipo de cuenta inválido: {tipo_cuenta!r}. "
                f"Valores permitidos: {sorted(TIPOS_CUENTA_VALIDOS)}."
            )

    if tiene_numero and not (numero_cuenta or "").strip().isdigit():
        raise ValidationError(
            "El número de cuenta debe contener únicamente dígitos."
        )


# ---------------------------------------------------------------------------
# Reglas laborales
# ---------------------------------------------------------------------------

def validar_tipo_contrato(tipo_contrato: str | None) -> None:
    if (tipo_contrato or "").strip() not in TIPOS_CONTRATO_VALIDOS:
        raise ValidationError(
            f"Tipo de contrato inválido: {tipo_contrato!r}."
        )


def validar_estado_empleado(estado: str | None) -> None:
    if (estado or "").strip() not in ESTADOS_EMPLEADO_VALIDOS:
        raise ValidationError(f"Estado de empleado inválido: {estado!r}.")


def validar_fechas_contrato(
    *,
    fecha_ingreso: date | None,
    fecha_retiro: date | None,
) -> None:
    if fecha_ingreso is None:
        raise ValidationError("La fecha de ingreso es obligatoria.")
    if fecha_retiro is not None and fecha_retiro < fecha_ingreso:
        raise ValidationError(
            "La fecha de retiro no puede ser anterior a la fecha de ingreso."
        )


def validar_cambio_salario(
    *,
    salario_actual: Decimal | int | float,
    nuevo_salario: Decimal | int | float,
    fecha_efectiva: date,
    fecha_ingreso: date,
    salario_minimo: Decimal | None = None,
) -> None:
    """
    Valida un cambio de salario.

    Reglas:
    - ``nuevo_salario`` > 0.
    - ``nuevo_salario`` distinto del actual.
    - ``fecha_efectiva`` >= ``fecha_ingreso``.
    - Si se entrega ``salario_minimo``, ``nuevo_salario >= salario_minimo``.
    """
    nuevo = Decimal(str(nuevo_salario))
    actual = Decimal(str(salario_actual))
    if nuevo <= 0:
        raise ValidationError("El nuevo salario debe ser mayor a cero.")
    if nuevo == actual:
        raise ValidationError("El nuevo salario es igual al actual; no hay cambio.")
    if fecha_efectiva < fecha_ingreso:
        raise ValidationError(
            "La fecha efectiva del cambio no puede ser anterior al ingreso."
        )
    if salario_minimo is not None and nuevo < Decimal(str(salario_minimo)):
        raise ValidationError(
            "El nuevo salario no puede ser inferior al salario mínimo legal vigente."
        )


def validar_cambio_cargo(
    *,
    cargo_actual: str | None,
    nuevo_cargo: str | None,
    fecha_efectiva: date,
    fecha_ingreso: date,
) -> None:
    if not (nuevo_cargo or "").strip():
        raise ValidationError("El nuevo cargo no puede estar vacío.")
    if (cargo_actual or "").strip() == (nuevo_cargo or "").strip():
        raise ValidationError("El nuevo cargo es igual al actual; no hay cambio.")
    if fecha_efectiva < fecha_ingreso:
        raise ValidationError(
            "La fecha efectiva del cambio no puede ser anterior al ingreso."
        )


def validar_retiro(
    *,
    estado_actual: str | None,
    fecha_ingreso: date | None,
    fecha_retiro: date,
    motivo: str | None = None,
) -> None:
    """
    Valida la operación de retiro de un empleado.
    """
    if estado_actual == "retirado":
        raise ValidationError("El empleado ya está retirado.")
    if fecha_ingreso is None:
        raise ValidationError("No se puede retirar un empleado sin fecha de ingreso.")
    if fecha_retiro < fecha_ingreso:
        raise ValidationError(
            "La fecha de retiro no puede ser anterior a la fecha de ingreso."
        )
    # Motivo opcional pero si se entrega no puede ser blank string vacío.
    if motivo is not None and not motivo.strip():
        raise ValidationError("El motivo del retiro no puede estar vacío.")


def validar_empleado_editable(estado_actual: str | None) -> None:
    """Bloquea cambios sobre empleados en estado RETIRADO."""
    if estado_actual in ESTADOS_NO_EDITABLES:
        raise ValidationError(
            "El empleado está RETIRADO y no acepta cambios laborales."
        )


__all__ = [
    "TIPOS_CONTRATO_VALIDOS",
    "ESTADOS_EMPLEADO_VALIDOS",
    "ESTADOS_NO_EDITABLES",
    "TIPOS_BENEFICIARIO_VALIDOS_PARA_EMPLEADO",
    "TIPOS_CUENTA_VALIDOS",
    "validar_beneficiario_para_empleado",
    "validar_identificacion_consistente",
    "validar_datos_bancarios",
    "validar_tipo_contrato",
    "validar_estado_empleado",
    "validar_fechas_contrato",
    "validar_cambio_salario",
    "validar_cambio_cargo",
    "validar_retiro",
    "validar_empleado_editable",
]
