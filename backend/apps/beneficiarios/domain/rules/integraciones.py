"""
Reglas puras de integración transversal del módulo Beneficiarios.

Centralizan qué tipos de beneficiario son válidos en cada módulo consumidor
(Nómina, Presupuesto, Contabilidad, Contratación) y permiten validar
candidatos antes de crear relaciones cross-app.

Las funciones de este módulo:
- NO acceden a la base de datos (operan sobre valores o instancias ya cargadas).
- NO disparan side-effects.
- Son seguras de llamar desde validadores, serializers, servicios y tests.

Importar las constantes desde `apps.beneficiarios.models.beneficiario`
para evitar hardcodear strings de tipo en otros módulos.
"""

from __future__ import annotations

from apps.beneficiarios.models.beneficiario import (
    TIPOS_CONTRATISTA,
    TIPOS_NOMINA,
    TIPOS_SUPERVISOR,
    EstadoBeneficiario,
    TipoBeneficiario,
    TipoPersona,
)

#: Tipos válidos como responsable / firmante de documentos presupuestales
#: (CDP, rol presupuestal, supervisión de RP). Consistente con la property
#: `Beneficiario.puede_ser_responsable`, que restringe a EMPLEADO.
TIPOS_RESPONSABLE_PRESUPUESTAL = {
    TipoBeneficiario.EMPLEADO,
}

#: Tipos válidos para figurar como tercero de un comprobante / asiento
#: contable de egreso o recaudo. Excluye los tipos puramente operativos
#: (``BENEFICIARIO_TRANSFERENCIA``, ``OTRO``) que no representan un
#: tercero contable identificable.
TIPOS_TERCERO_CONTABLE = {
    TipoBeneficiario.EMPLEADO,
    TipoBeneficiario.PENSIONADO,
    TipoBeneficiario.APRENDIZ,
    TipoBeneficiario.CONTRATISTA,
    TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
    TipoBeneficiario.ESAL,
    TipoBeneficiario.INTERVENTOR,
    TipoBeneficiario.PROVEEDOR,
    TipoBeneficiario.PERSONA_NATURAL_INDEPENDIENTE,
    TipoBeneficiario.ENTIDAD_PUBLICA,
    TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL,
    TipoBeneficiario.ENTIDAD_FINANCIERA,
    TipoBeneficiario.TERCERO,
}


def _coerce_tipo(tipo) -> str | None:
    """Acepta str o TextChoices y devuelve el value como str (o None)."""
    if tipo is None:
        return None
    return getattr(tipo, "value", tipo)


def es_valido_para_nomina(tipo) -> bool:
    """¿Este tipo de beneficiario puede vincularse al módulo Nómina?

    Incluye empleados, pensionados, aprendices y entidades pagadoras
    (EPS/AFP/ARL y entidades financieras para libranzas).
    """
    return _coerce_tipo(tipo) in {t.value for t in TIPOS_NOMINA}


def es_valido_para_contratacion(tipo) -> bool:
    """¿Este tipo puede figurar como CONTRATISTA en el módulo Contratación?"""
    return _coerce_tipo(tipo) in {t.value for t in TIPOS_CONTRATISTA}


def es_valido_como_supervisor(tipo) -> bool:
    """¿Este tipo puede figurar como SUPERVISOR de un contrato?

    Los supervisores deben ser funcionarios internos (EMPLEADO).
    """
    return _coerce_tipo(tipo) in {t.value for t in TIPOS_SUPERVISOR}


def es_responsable_presupuestal(tipo) -> bool:
    """¿Este tipo puede firmar / ser responsable de documentos presupuestales?

    Restringido a EMPLEADO (consistente con
    `Beneficiario.puede_ser_responsable`).
    """
    return _coerce_tipo(tipo) in {t.value for t in TIPOS_RESPONSABLE_PRESUPUESTAL}


def es_valido_tercero_contable(tipo) -> bool:
    """¿Este tipo puede figurar como tercero de un comprobante contable?"""
    return _coerce_tipo(tipo) in {t.value for t in TIPOS_TERCERO_CONTABLE}


def validar_empleado_requiere_clase(beneficiario) -> str | None:
    """Si el beneficiario es EMPLEADO, debe tener `clase_empleado` definido
    y `tipo_persona == NATURAL`. Devuelve mensaje de error o None.
    """
    tipo = _coerce_tipo(beneficiario.tipo_beneficiario)
    if tipo != TipoBeneficiario.EMPLEADO.value:
        return None
    if _coerce_tipo(beneficiario.tipo_persona) != TipoPersona.NATURAL.value:
        return "Un EMPLEADO debe ser persona NATURAL."
    if not getattr(beneficiario, "clase_empleado", None):
        return "Un EMPLEADO debe tener 'clase_empleado' definida."
    return None


def validar_consorcio_requiere_razon_social(beneficiario) -> str | None:
    """Un CONSORCIO/UT debe tener razón social. Devuelve error o None."""
    tipo = _coerce_tipo(beneficiario.tipo_beneficiario)
    if tipo != TipoBeneficiario.CONSORCIO_UNION_TEMPORAL.value:
        return None
    if not (getattr(beneficiario, "razon_social", None) or "").strip():
        return "Un CONSORCIO o UNIÓN TEMPORAL debe tener 'razon_social'."
    return None


def puede_recibir_pago(beneficiario) -> tuple[bool, str | None]:
    """¿El beneficiario está en condiciones de recibir un egreso (OP/PP)?

    Reglas mínimas (transversales a contabilidad/presupuesto):
    - Debe estar ACTIVO.
    - Si tiene banco definido, debe tener número de cuenta y viceversa
      (consistencia de datos bancarios).

    Devuelve (es_pagable, motivo). `motivo` es None cuando es_pagable=True.
    """
    estado = _coerce_tipo(getattr(beneficiario, "estado", None))
    if estado != EstadoBeneficiario.ACTIVO.value:
        return False, "El beneficiario no está ACTIVO."

    banco = getattr(beneficiario, "banco_id", None) or getattr(beneficiario, "banco", None)
    numero_cuenta = (getattr(beneficiario, "numero_cuenta", None) or "").strip()
    if bool(banco) != bool(numero_cuenta):
        return False, (
            "Los datos bancarios están incompletos: se requiere banco y número de cuenta juntos."
        )
    return True, None


__all__ = [
    "TIPOS_RESPONSABLE_PRESUPUESTAL",
    "TIPOS_TERCERO_CONTABLE",
    "es_valido_para_nomina",
    "es_valido_para_contratacion",
    "es_valido_como_supervisor",
    "es_responsable_presupuestal",
    "es_valido_tercero_contable",
    "validar_empleado_requiere_clase",
    "validar_consorcio_requiere_razon_social",
    "puede_recibir_pago",
]
