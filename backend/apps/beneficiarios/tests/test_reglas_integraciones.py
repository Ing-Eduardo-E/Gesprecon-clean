"""Tests unitarios puros de reglas de integración transversal.

No tocan BD: usan SimpleNamespace para simular instancias de Beneficiario.
"""

from types import SimpleNamespace

import pytest

from apps.beneficiarios.domain.rules import (
    TIPOS_RESPONSABLE_PRESUPUESTAL,
    es_responsable_presupuestal,
    es_valido_como_supervisor,
    es_valido_para_contratacion,
    es_valido_para_nomina,
    puede_recibir_pago,
    validar_consorcio_requiere_razon_social,
    validar_empleado_requiere_clase,
)
from apps.beneficiarios.models.beneficiario import (
    EstadoBeneficiario,
    TipoBeneficiario,
    TipoPersona,
)

# -----------------------------------------------------------------------------
# es_valido_para_nomina
# -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tipo",
    [
        TipoBeneficiario.EMPLEADO,
        TipoBeneficiario.PENSIONADO,
        TipoBeneficiario.APRENDIZ,
        TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL,
        TipoBeneficiario.ENTIDAD_FINANCIERA,
    ],
)
def test_es_valido_para_nomina_tipos_validos(tipo):
    assert es_valido_para_nomina(tipo) is True
    assert es_valido_para_nomina(tipo.value) is True  # acepta str también


@pytest.mark.parametrize(
    "tipo",
    [
        TipoBeneficiario.CONTRATISTA,
        TipoBeneficiario.PROVEEDOR,
        TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
        TipoBeneficiario.TERCERO,
        TipoBeneficiario.OTRO,
    ],
)
def test_es_valido_para_nomina_tipos_invalidos(tipo):
    assert es_valido_para_nomina(tipo) is False


def test_es_valido_para_nomina_none():
    assert es_valido_para_nomina(None) is False


# -----------------------------------------------------------------------------
# es_valido_para_contratacion
# -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tipo",
    [
        TipoBeneficiario.CONTRATISTA,
        TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
        TipoBeneficiario.ESAL,
        TipoBeneficiario.INTERVENTOR,
        TipoBeneficiario.PROVEEDOR,
        TipoBeneficiario.PERSONA_NATURAL_INDEPENDIENTE,
        TipoBeneficiario.ENTIDAD_PUBLICA,
    ],
)
def test_es_valido_para_contratacion_tipos_validos(tipo):
    assert es_valido_para_contratacion(tipo) is True


@pytest.mark.parametrize(
    "tipo",
    [
        TipoBeneficiario.PENSIONADO,
        TipoBeneficiario.APRENDIZ,
        TipoBeneficiario.ENTIDAD_SEGURIDAD_SOCIAL,
        TipoBeneficiario.BENEFICIARIO_TRANSFERENCIA,
    ],
)
def test_es_valido_para_contratacion_tipos_invalidos(tipo):
    assert es_valido_para_contratacion(tipo) is False


# -----------------------------------------------------------------------------
# supervisor y responsable presupuestal
# -----------------------------------------------------------------------------


def test_es_valido_como_supervisor_solo_empleado():
    assert es_valido_como_supervisor(TipoBeneficiario.EMPLEADO) is True
    assert es_valido_como_supervisor(TipoBeneficiario.CONTRATISTA) is False
    assert es_valido_como_supervisor(TipoBeneficiario.PROVEEDOR) is False


def test_es_responsable_presupuestal_solo_empleado():
    assert es_responsable_presupuestal(TipoBeneficiario.EMPLEADO) is True
    assert es_responsable_presupuestal(TipoBeneficiario.CONTRATISTA) is False


def test_constante_tipos_responsable_presupuestal():
    assert TipoBeneficiario.EMPLEADO in TIPOS_RESPONSABLE_PRESUPUESTAL
    assert TipoBeneficiario.CONTRATISTA not in TIPOS_RESPONSABLE_PRESUPUESTAL


# -----------------------------------------------------------------------------
# validar_empleado_requiere_clase
# -----------------------------------------------------------------------------


def test_empleado_sin_clase_falla():
    ben = SimpleNamespace(
        tipo_beneficiario=TipoBeneficiario.EMPLEADO,
        tipo_persona=TipoPersona.NATURAL,
        clase_empleado=None,
    )
    error = validar_empleado_requiere_clase(ben)
    assert error is not None
    assert "clase_empleado" in error


def test_empleado_juridico_falla():
    ben = SimpleNamespace(
        tipo_beneficiario=TipoBeneficiario.EMPLEADO,
        tipo_persona=TipoPersona.JURIDICA,
        clase_empleado="CARRERA_ADMINISTRATIVA",
    )
    error = validar_empleado_requiere_clase(ben)
    assert error is not None
    assert "NATURAL" in error


def test_empleado_valido_ok():
    ben = SimpleNamespace(
        tipo_beneficiario=TipoBeneficiario.EMPLEADO,
        tipo_persona=TipoPersona.NATURAL,
        clase_empleado="LIBRE_NOMBRAMIENTO",
    )
    assert validar_empleado_requiere_clase(ben) is None


def test_no_empleado_no_aplica_validacion():
    ben = SimpleNamespace(
        tipo_beneficiario=TipoBeneficiario.CONTRATISTA,
        tipo_persona=TipoPersona.NATURAL,
        clase_empleado=None,
    )
    assert validar_empleado_requiere_clase(ben) is None


# -----------------------------------------------------------------------------
# validar_consorcio_requiere_razon_social
# -----------------------------------------------------------------------------


def test_consorcio_sin_razon_social_falla():
    ben = SimpleNamespace(
        tipo_beneficiario=TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
        razon_social="   ",
    )
    error = validar_consorcio_requiere_razon_social(ben)
    assert error is not None
    assert "razon_social" in error


def test_consorcio_con_razon_social_ok():
    ben = SimpleNamespace(
        tipo_beneficiario=TipoBeneficiario.CONSORCIO_UNION_TEMPORAL,
        razon_social="Consorcio Vías 2026",
    )
    assert validar_consorcio_requiere_razon_social(ben) is None


def test_no_consorcio_no_aplica():
    ben = SimpleNamespace(
        tipo_beneficiario=TipoBeneficiario.PROVEEDOR,
        razon_social=None,
    )
    assert validar_consorcio_requiere_razon_social(ben) is None


# -----------------------------------------------------------------------------
# puede_recibir_pago
# -----------------------------------------------------------------------------


def test_pago_inactivo_falla():
    ben = SimpleNamespace(
        estado=EstadoBeneficiario.INACTIVO,
        banco=None,
        banco_id=None,
        numero_cuenta=None,
    )
    pagable, motivo = puede_recibir_pago(ben)
    assert pagable is False
    assert "ACTIVO" in motivo


def test_pago_activo_sin_datos_bancarios_ok():
    """Un beneficiario activo sin datos bancarios igual puede recibir pago
    (puede ser efectivo, cheque o transferencia ad-hoc)."""
    ben = SimpleNamespace(
        estado=EstadoBeneficiario.ACTIVO,
        banco=None,
        banco_id=None,
        numero_cuenta=None,
    )
    pagable, motivo = puede_recibir_pago(ben)
    assert pagable is True
    assert motivo is None


def test_pago_banco_sin_cuenta_falla():
    ben = SimpleNamespace(
        estado=EstadoBeneficiario.ACTIVO,
        banco=object(),
        banco_id=1,
        numero_cuenta="",
    )
    pagable, motivo = puede_recibir_pago(ben)
    assert pagable is False
    assert "bancarios" in motivo


def test_pago_cuenta_sin_banco_falla():
    ben = SimpleNamespace(
        estado=EstadoBeneficiario.ACTIVO,
        banco=None,
        banco_id=None,
        numero_cuenta="1234567890",
    )
    pagable, motivo = puede_recibir_pago(ben)
    assert pagable is False
    assert "bancarios" in motivo


def test_pago_completo_ok():
    ben = SimpleNamespace(
        estado=EstadoBeneficiario.ACTIVO,
        banco=object(),
        banco_id=1,
        numero_cuenta="1234567890",
    )
    pagable, motivo = puede_recibir_pago(ben)
    assert pagable is True
    assert motivo is None
