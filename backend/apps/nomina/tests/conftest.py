"""
conftest.py — Fixtures compartidos para el módulo de nómina.

Usa el sistema de fixtures de pytest-django para proporcionar
datos reutilizables en todas las suites de prueba.
"""
from decimal import Decimal

import pytest  # type: ignore[import]
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_cdp_anual,
    crear_empleado,
    crear_empresa,
    crear_estado_preparacion,
    crear_parametro_nomina,
    crear_usuario,
    crear_vigencia_fiscal,
    crear_vinculos_rubros_completos,
)
from django.contrib.auth import get_user_model

User = get_user_model()


# ---------------------------------------------------------------------------
# Fixtures básicos de infraestructura
# ---------------------------------------------------------------------------

@pytest.fixture
def empresa():
    """Empresa pública de prueba."""
    return crear_empresa(tipo='PUBLICA', tag='conf')


@pytest.fixture
def empresa_eice():
    """Empresa EICE de prueba."""
    return crear_empresa(tipo='EICE', tag='eice')


@pytest.fixture
def usuario(empresa):
    """Usuario autenticado perteneciente a la empresa pública."""
    return crear_usuario(empresa)


@pytest.fixture
def vigencia(empresa):
    """VigenciaFiscal 2025 ABIERTA para la empresa pública."""
    return crear_vigencia_fiscal(empresa, anio=2025, estado='ABIERTA')


# ---------------------------------------------------------------------------
# Fixtures de nómina
# ---------------------------------------------------------------------------

@pytest.fixture
def empleado(empresa):
    """Empleado activo con salario mínimo 2025."""
    benef = crear_beneficiario(empresa)
    return crear_empleado(empresa, beneficiario=benef)


@pytest.fixture
def empleado_alto_salario(empresa):
    """Empleado con 4 SMLMV — sin derecho a auxilio de transporte."""
    benef = crear_beneficiario(empresa)
    return crear_empleado(
        empresa,
        beneficiario=benef,
        salario_base=Decimal('5694000'),  # 4 × 1 423 500
    )


@pytest.fixture
def parametros(empresa, vigencia):
    """ParametroNomina 2025 configurado para la empresa."""
    return crear_parametro_nomina(empresa, vigencia, anio=2025)


@pytest.fixture
def estado_preparacion(empresa, vigencia):
    """EstadoPreparacionNomina inicial (todos los pasos en False)."""
    return crear_estado_preparacion(empresa, vigencia, anio=2025)


@pytest.fixture
def vinculos_rubros(empresa, vigencia):
    """Los 7 vínculos rubro-concepto obligatorios para la preparación."""
    return crear_vinculos_rubros_completos(empresa, vigencia)


@pytest.fixture
def cdp_salarios(empresa, vigencia):
    """CDPNominaAnual de tipo salarios_jornales en estado ELABORADO."""
    return crear_cdp_anual(
        empresa, vigencia,
        tipo_apropiacion='salarios_jornales',
        valor=Decimal('50000000'),
    )


@pytest.fixture
def cdp_aportes(empresa, vigencia):
    """CDPNominaAnual de tipo aportes_patronales en estado ELABORADO."""
    return crear_cdp_anual(
        empresa, vigencia,
        tipo_apropiacion='aportes_patronales',
        valor=Decimal('15000000'),
    )


# ---------------------------------------------------------------------------
# Fixture de empresa completamente preparada (los 3 pasos completos)
# ---------------------------------------------------------------------------

@pytest.fixture
def empresa_preparada(empresa, vigencia):
    """
    Empresa con todos los prerrequisitos de preparación satisfechos:
    - Empleado activo con datos completos
    - ParametroNomina configurado
    - 7 vínculos rubro-concepto
    """
    benef = crear_beneficiario(empresa)
    crear_empleado(empresa, beneficiario=benef)
    crear_parametro_nomina(empresa, vigencia, anio=2025)
    crear_vinculos_rubros_completos(empresa, vigencia)
    return empresa
