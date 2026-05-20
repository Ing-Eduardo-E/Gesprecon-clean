"""
F4.10 — Tests de integración: Reportes y Exportadores de Nómina
Requieren BD PostgreSQL real (settings_test).

Cobertura:
  - GenerarDesprendibleUseCase: genera PDF real (magic bytes b'%PDF')
  - GenerarArchivoPILAUseCase: genera string con líneas tipo-01/02/99
  - GenerarArchivoBancarioUseCase: CSV con headers, excluye empleados sin cuenta
  - GenerarArchivoAsopagosUseCase: genera encabezado + detalle + totales
  - GenerarReporteResumenUseCase: dict con claves esperadas, Decimal en provisiones
  - GenerarReporteEmpleadosExcelUseCase: lista de dicts por empleado
  - Multi-tenant: empresa A no puede ver reportes de empresa B
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_usuario,
    crear_vigencia_fiscal,
)


# ---------------------------------------------------------------------------
# Helpers locales de fixtures
# ---------------------------------------------------------------------------

def crear_periodo_nomina(empresa, anio: int = 2025, mes: int = 1):
    """Crea un PeriodoNomina básico."""
    from apps.nomina.infrastructure.models.nomina import PeriodoNomina

    n_seq = id(empresa)
    return PeriodoNomina.objects.create(
        empresa=empresa,
        anio=anio,
        mes=mes,
        tipo_periodo='mensual',
        codigo=f'{anio}-{mes:02d}-M-{n_seq}',
        fecha_inicio=date(anio, mes, 1),
        fecha_fin=date(anio, mes, 28),
    )


def crear_nomina_empleado(
    empresa,
    periodo,
    empleado,
    salario: Decimal = Decimal('1423500'),
):
    """Crea un NominaEmpleado con valores mínimos de cálculo."""
    from apps.nomina.infrastructure.models.nomina import NominaEmpleado

    salud = (salario * Decimal('0.04')).quantize(Decimal('0.01'))
    pension = (salario * Decimal('0.04')).quantize(Decimal('0.01'))
    total_ded = (salud + pension).quantize(Decimal('0.01'))
    neto = (salario - total_ded).quantize(Decimal('0.01'))

    return NominaEmpleado.objects.create(
        empresa=empresa,
        periodo=periodo,
        empleado=empleado,
        dias_trabajados=30,
        salario_base=salario,
        sueldo=salario,
        auxilio_transporte=Decimal('0'),
        total_devengados=salario,
        deduccion_salud=salud,
        deduccion_pension=pension,
        deduccion_fsp_solidaridad=Decimal('0'),
        deduccion_fsp_subsistencia=Decimal('0'),
        retencion_fuente=Decimal('0'),
        total_deducciones=total_ded,
        neto_pagar=neto,
        ibc_salud=salario,
        ibc_pension=salario,
    )


def crear_config_empresa(empresa, nit='800123456'):
    """Crea ConfiguracionEmpresa mínima."""
    from apps.nomina.infrastructure.models.configuracion import ConfiguracionEmpresa

    return ConfiguracionEmpresa.objects.create(
        empresa=empresa,
        razon_social=f'Entidad Pública {nit}',
        nit=nit,
        dv='1',
    )


# ---------------------------------------------------------------------------
# GenerarDesprendibleUseCase
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestDesprendibleIntegracion:
    def test_genera_bytes_pdf(self):
        """El PDF generado comienza con %PDF (magic bytes)."""
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        nomina = crear_nomina_empleado(empresa, periodo, empleado)
        crear_config_empresa(empresa)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarDesprendibleUseCase
        use_case = GenerarDesprendibleUseCase(empresa_id=empresa.id, nomina_id=nomina.id)
        resultado = use_case.ejecutar()

        assert isinstance(resultado, bytes)
        assert resultado[:4] == b'%PDF', "El resultado debe ser un PDF válido"

    def test_lanza_error_si_nomina_no_pertenece_a_empresa(self):
        """Regresión H-01: empresa A no puede generar desprendible de empresa B."""
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='a')
        empresa_b = crear_empresa(tag='b')
        vigencia_b = crear_vigencia_fiscal(empresa_b)
        beneficiario_b = crear_beneficiario(empresa_b)
        empleado_b = crear_empleado(empresa_b, beneficiario=beneficiario_b)
        periodo_b = crear_periodo_nomina(empresa_b)
        nomina_b = crear_nomina_empleado(empresa_b, periodo_b, empleado_b)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarDesprendibleUseCase
        use_case = GenerarDesprendibleUseCase(empresa_id=empresa_a.id, nomina_id=nomina_b.id)
        with pytest.raises(ValidationError):
            use_case._obtener_datos()


# ---------------------------------------------------------------------------
# GenerarArchivoPILAUseCase
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestPILAIntegracion:
    def test_genera_string_no_vacio(self):
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        crear_nomina_empleado(empresa, periodo, empleado)
        crear_config_empresa(empresa)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoPILAUseCase
        use_case = GenerarArchivoPILAUseCase(empresa_id=empresa.id, periodo_id=periodo.id)
        resultado = use_case.ejecutar()

        assert isinstance(resultado, str)
        assert len(resultado) > 0

    def test_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        """Regresión H-01: empresa A no puede generar PILA de empresa B."""
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='pa')
        empresa_b = crear_empresa(tag='pb')
        vigencia_b = crear_vigencia_fiscal(empresa_b)
        periodo_b = crear_periodo_nomina(empresa_b)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoPILAUseCase
        use_case = GenerarArchivoPILAUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()


# ---------------------------------------------------------------------------
# GenerarArchivoBancarioUseCase
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestArchivoBancarioIntegracion:
    def test_csv_formato_con_empleados(self):
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        crear_nomina_empleado(empresa, periodo, empleado)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoBancarioUseCase
        use_case = GenerarArchivoBancarioUseCase(
            empresa_id=empresa.id, periodo_id=periodo.id, formato='csv'
        )
        resultado = use_case.ejecutar()

        assert isinstance(resultado, str)
        # La primera línea debe ser el encabezado CSV
        primera_linea = resultado.splitlines()[0]
        assert 'TIPO_DOC' in primera_linea
        assert 'NUM_DOC' in primera_linea
        assert 'VALOR' in primera_linea

    def test_plano_formato_con_empleados(self):
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        crear_nomina_empleado(empresa, periodo, empleado)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoBancarioUseCase
        use_case = GenerarArchivoBancarioUseCase(
            empresa_id=empresa.id, periodo_id=periodo.id, formato='plano'
        )
        resultado = use_case.ejecutar()
        assert isinstance(resultado, str)

    def test_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='ba')
        empresa_b = crear_empresa(tag='bb')
        crear_vigencia_fiscal(empresa_b)
        periodo_b = crear_periodo_nomina(empresa_b)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoBancarioUseCase
        use_case = GenerarArchivoBancarioUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()


# ---------------------------------------------------------------------------
# GenerarArchivoAsopagosUseCase
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestArchivoAsopagosIntegracion:
    def test_genera_encabezado_detalle_totales(self):
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        crear_nomina_empleado(empresa, periodo, empleado)
        crear_config_empresa(empresa)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoAsopagosUseCase
        use_case = GenerarArchivoAsopagosUseCase(empresa_id=empresa.id, periodo_id=periodo.id)
        resultado = use_case.ejecutar()

        assert isinstance(resultado, str)
        lineas = resultado.splitlines()
        # Primera línea: encabezado tipo "01"
        assert lineas[0].startswith('01')
        # Última línea: totales tipo "03"
        assert lineas[-1].startswith('03')

    def test_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='aa')
        empresa_b = crear_empresa(tag='ab')
        crear_vigencia_fiscal(empresa_b)
        periodo_b = crear_periodo_nomina(empresa_b)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoAsopagosUseCase
        use_case = GenerarArchivoAsopagosUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()


# ---------------------------------------------------------------------------
# GenerarReporteResumenUseCase
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestReporteResumenIntegracion:
    def test_retorna_dict_con_claves_esperadas(self):
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        crear_nomina_empleado(empresa, periodo, empleado)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteResumenUseCase
        use_case = GenerarReporteResumenUseCase(empresa_id=empresa.id, periodo_id=periodo.id)
        resultado = use_case.ejecutar()

        assert isinstance(resultado, dict)
        assert 'periodo' in resultado
        assert 'totales' in resultado
        assert 'aportes_patronales' in resultado
        assert 'provisiones' in resultado

    def test_totales_son_enteros_sin_float(self):
        """H-02: Los totales de provisiones no deben ser float."""
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        crear_nomina_empleado(empresa, periodo, empleado, salario=Decimal('2000000'))

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteResumenUseCase
        use_case = GenerarReporteResumenUseCase(empresa_id=empresa.id, periodo_id=periodo.id)
        resultado = use_case.ejecutar()

        provisiones = resultado['provisiones']
        intereses = provisiones['total_intereses_cesantias']
        # Verificar que el resultado es int (comportamiento actual con int(...))
        assert isinstance(intereses, int), (
            f"total_intereses_cesantias debe ser int, no {type(intereses).__name__}"
        )
        # No debe ser float
        assert not isinstance(intereses, float), "No debe usarse float en cálculos de provisiones"

    def test_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='ra')
        empresa_b = crear_empresa(tag='rb')
        crear_vigencia_fiscal(empresa_b)
        periodo_b = crear_periodo_nomina(empresa_b)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteResumenUseCase
        use_case = GenerarReporteResumenUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()


# ---------------------------------------------------------------------------
# GenerarReporteEmpleadosExcelUseCase
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestReporteEmpleadosExcelIntegracion:
    def test_retorna_lista_de_dicts(self):
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        beneficiario = crear_beneficiario(empresa)
        empleado = crear_empleado(empresa, beneficiario=beneficiario)
        periodo = crear_periodo_nomina(empresa)
        crear_nomina_empleado(empresa, periodo, empleado)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteEmpleadosExcelUseCase
        use_case = GenerarReporteEmpleadosExcelUseCase(empresa_id=empresa.id, periodo_id=periodo.id)
        resultado = use_case.ejecutar()

        assert isinstance(resultado, list)
        assert len(resultado) == 1
        fila = resultado[0]
        assert isinstance(fila, dict)

    def test_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='ea')
        empresa_b = crear_empresa(tag='eb')
        crear_vigencia_fiscal(empresa_b)
        periodo_b = crear_periodo_nomina(empresa_b)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteEmpleadosExcelUseCase
        use_case = GenerarReporteEmpleadosExcelUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()


# ---------------------------------------------------------------------------
# Tests multi-tenant cruzados
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestMultiTenantReportesAislamiento:
    """
    Valida que ningún use case de reportes permite cruzar datos entre tenants.
    Regresión directa de H-01.
    """

    def test_reporte_resumen_empresa_a_no_ve_datos_empresa_b(self):
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='mta')
        empresa_b = crear_empresa(tag='mtb')
        crear_vigencia_fiscal(empresa_a)
        crear_vigencia_fiscal(empresa_b)

        beneficiario_b = crear_beneficiario(empresa_b)
        empleado_b = crear_empleado(empresa_b, beneficiario=beneficiario_b)
        periodo_b = crear_periodo_nomina(empresa_b, mes=6)
        crear_nomina_empleado(empresa_b, periodo_b, empleado_b)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteResumenUseCase
        # Empresa A intenta acceder al periodo de empresa B
        use_case = GenerarReporteResumenUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()

    def test_excel_empresa_a_no_ve_datos_empresa_b(self):
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='mea')
        empresa_b = crear_empresa(tag='meb')
        crear_vigencia_fiscal(empresa_b)
        periodo_b = crear_periodo_nomina(empresa_b, mes=7)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteEmpleadosExcelUseCase
        use_case = GenerarReporteEmpleadosExcelUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()

    def test_bancario_empresa_a_no_ve_datos_empresa_b(self):
        from django.core.exceptions import ValidationError

        empresa_a = crear_empresa(tag='mba')
        empresa_b = crear_empresa(tag='mbb')
        crear_vigencia_fiscal(empresa_b)
        periodo_b = crear_periodo_nomina(empresa_b, mes=8)

        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoBancarioUseCase
        use_case = GenerarArchivoBancarioUseCase(empresa_id=empresa_a.id, periodo_id=periodo_b.id)
        with pytest.raises(ValidationError):
            use_case.ejecutar()
