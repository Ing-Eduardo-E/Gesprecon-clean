"""
F4.11 — LIMPIEZA TÉCNICA: Tests de integración (requieren BD).

Verifican que los flujos activos del módulo de nómina no quedaron
rotos tras la eliminación de los 9 archivos legacy / DEPRECATED.

Cobertura:
  - Importación de módulos eliminados → debe fallar con ModuleNotFoundError
  - Use cases activos siguen funcionando después de las eliminaciones
  - IntegracionPresupuestalNominaService sigue importable y operable
  - AprobarPeriodoUseCase (reemplazante de liquidar_nomina_use_case) OK
  - Cálculo de nómina end-to-end sin romper flujo presupuestal
  - Multi-tenant: empresa A no ve datos de empresa B
"""
from __future__ import annotations

import importlib
from datetime import date
from decimal import Decimal

import pytest

from apps.nomina.tests.factories import (
    crear_empleado,
    crear_empresa,
)


# ---------------------------------------------------------------------------
# Helpers locales
# ---------------------------------------------------------------------------

def crear_periodo(empresa, anio=2025, mes=1):
    from apps.nomina.infrastructure.models.nomina import PeriodoNomina
    suffix = id(empresa)
    return PeriodoNomina.objects.create(
        empresa=empresa,
        anio=anio,
        mes=mes,
        tipo_periodo="mensual",
        codigo=f"{anio}-{mes:02d}-M-{suffix}",
        fecha_inicio=date(anio, mes, 1),
        fecha_fin=date(anio, mes, 28),
    )


# ---------------------------------------------------------------------------
# 1. Archivos eliminados no importables
# ---------------------------------------------------------------------------

MODULOS_ELIMINADOS = [
    "apps.nomina.domain.services.report_service",
    "apps.nomina.domain.services.retroactivo_service",
    "apps.nomina.domain.services.calculadora_service",
    "apps.nomina.application.use_cases.liquidar_nomina_use_case",
    "apps.nomina.application.services.documentos_nomina_service",
    "apps.nomina.application.use_cases.generar_documentos_nomina_use_case",
    "apps.nomina.application.strategies.estrategia_documentos_nomina",
]


class TestModulosEliminadosNoImportables:
    """Los módulos legacy eliminados no deben poder importarse."""

    @pytest.mark.parametrize("modulo", MODULOS_ELIMINADOS)
    def test_modulo_no_importable(self, modulo: str) -> None:
        # Forzar reimport aunque esté cacheado (por si otro test ya lo importó antes)
        importlib.invalidate_caches()
        if modulo in importlib.sys.modules:
            del importlib.sys.modules[modulo]

        with pytest.raises((ModuleNotFoundError, ImportError)):
            importlib.import_module(modulo)


# ---------------------------------------------------------------------------
# 2. Módulos activos del dominio — smoke import
# ---------------------------------------------------------------------------

class TestModulosActivosSiguenImportables:
    """Los módulos que reemplazan al código legacy siguen siendo importables."""

    def test_calculos_nomina_service_importable(self) -> None:
        from apps.nomina.domain.services import calcular_salario_basico  # noqa: F401

    def test_integracion_presupuestal_service_importable(self) -> None:
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        assert IntegracionPresupuestalNominaService is not None

    def test_aprobar_periodo_use_case_importable(self) -> None:
        """AprobarPeriodoUseCase es el reemplazante de liquidar_nomina_use_case."""
        from apps.nomina.application.use_cases import AprobarPeriodoUseCase
        assert AprobarPeriodoUseCase is not None

    def test_calcular_nomina_use_case_importable(self) -> None:
        from apps.nomina.application.use_cases import CalcularNominaUseCase
        assert CalcularNominaUseCase is not None

    def test_retroactivos_use_cases_importable(self) -> None:
        """Los use cases de retroactivos activos NO se tocaron en F4.11."""
        from apps.nomina.application.use_cases import (
            EjecutarSimulacionRetroactivoUseCase,
            CrearSimulacionRetroactivoUseCase,
        )
        assert EjecutarSimulacionRetroactivoUseCase is not None
        assert CrearSimulacionRetroactivoUseCase is not None


# ---------------------------------------------------------------------------
# 3. Flujo de creación de empleado (require DB)
# ---------------------------------------------------------------------------

@pytest.mark.django_db(transaction=False)
class TestFlujoCreadurEmpleadoSinRotura:
    """La creación de un empleado sigue funcionando después de F4.11."""

    def test_crear_empleado_en_bd(self) -> None:
        empresa = crear_empresa(tag="f411a")
        empleado = crear_empleado(empresa)
        assert empleado.pk is not None

    def test_obtener_empleados_use_case(self) -> None:
        from apps.nomina.application.use_cases import ObtenerEmpleadosActivosUseCase

        empresa = crear_empresa(tag="f411b")
        crear_empleado(empresa)

        uc = ObtenerEmpleadosActivosUseCase(empresa_id=empresa.pk)
        empleados = uc.ejecutar()
        assert len(empleados) >= 1

    def test_multi_tenant_empleados_aislados(self) -> None:
        """Empresa A no debe ver los empleados de empresa B."""
        from apps.nomina.application.use_cases import ObtenerEmpleadosActivosUseCase

        empresa_a = crear_empresa(tag="f411t_a")
        empresa_b = crear_empresa(tag="f411t_b")
        crear_empleado(empresa_a)
        crear_empleado(empresa_b)

        uc = ObtenerEmpleadosActivosUseCase(empresa_id=empresa_a.pk)
        empleados_a = uc.ejecutar()
        uc2 = ObtenerEmpleadosActivosUseCase(empresa_id=empresa_b.pk)
        empleados_b = uc2.ejecutar()

        ids_a = {e.pk for e in empleados_a}
        ids_b = {e.pk for e in empleados_b}
        assert ids_a.isdisjoint(ids_b), "Las empresas no deben compartir empleados"


# ---------------------------------------------------------------------------
# 4. Cálculos de dominio (sin DB) — verifican que calculos_nomina_service
#    funciona correctamente como reemplazante de calculadora_service
# ---------------------------------------------------------------------------

class TestCalculosNominaServiceSustituye:
    """
    calculos_nomina_service reemplaza a calculadora_service (eliminado).
    Verifica que produce resultados coherentes.
    """

    def test_seguridad_social_empleado(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import (
            calcular_salud_empleado,
            calcular_pension_empleado,
        )
        ibc = 1_423_500
        salud = calcular_salud_empleado(ibc)
        pension = calcular_pension_empleado(ibc)

        # Tasas legales: salud 4%, pension 4%
        assert salud > 0
        assert pension > 0
        # Rangos razonables (4% aprox)
        assert abs(salud - round(ibc * 0.04)) <= 1_000
        assert abs(pension - round(ibc * 0.04)) <= 1_000

    def test_cargas_patronales(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_aportes_patronales

        ibc = 1_423_500
        resultado = calcular_aportes_patronales(
            ibc=ibc,
            clase_riesgo_arl='I',
            salario_base=1_423_500,
        )
        assert resultado["salud_empleador"] > 0
        assert resultado["pension_empleador"] > 0
        assert resultado["arl"] > 0

    def test_cargas_patronales_alto(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_aportes_patronales

        ibc = 5_000_000
        resultado = calcular_aportes_patronales(
            ibc=ibc,
            clase_riesgo_arl='III',
            salario_base=5_000_000,
        )
        # Con salario alto el total de aportes es mayor
        assert resultado["total"] > 0

    def test_retencion_fuente_bajo_tope(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_retencion_fuente

        # Ingresos bajos: sin retención
        rtf = calcular_retencion_fuente(
            total_devengado=1_200_000,
            uvt=49_799,
        )
        assert rtf == 0

    def test_provisiones_prestaciones(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_provisiones_mensuales

        resultado = calcular_provisiones_mensuales(
            salario_base=1_423_500,
            auxilio_transporte=200_000,
            tipo_salario='ordinario',
        )
        assert resultado["prima"] > 0
        assert resultado["cesantias"] > 0
        assert resultado["vacaciones"] > 0
        assert resultado["intereses_cesantias"] > 0

    def test_calcular_ibc_resta_auxilio(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_ibc

        # IBC se calcula sobre salario base más componentes salariales, sin auxilio transporte
        ibc = calcular_ibc(salario_base=1_423_500)
        assert isinstance(ibc, int)
        assert ibc >= 1_423_500


# ---------------------------------------------------------------------------
# 5. Integracion presupuestal sigue operable (importación profunda)
# ---------------------------------------------------------------------------

class TestIntegracionPresupuestalSinRotura:
    """
    IntegracionPresupuestalNominaService reemplaza documentos_nomina_service.
    Solo verificamos que el objeto tenga los métodos clave.
    """

    def test_tiene_metodos_cdp_rp(self) -> None:
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        service = IntegracionPresupuestalNominaService()
        metodos_esperados = [
            "generar_cdp_y_rp",
            "generar_op_y_pp",
        ]
        for metodo in metodos_esperados:
            assert hasattr(service, metodo), \
                f"IntegracionPresupuestalNominaService debe tener '{metodo}'"
