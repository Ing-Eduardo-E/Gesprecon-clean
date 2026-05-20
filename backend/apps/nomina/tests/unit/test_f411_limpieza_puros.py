"""
F4.11 — LIMPIEZA TÉCNICA: Tests puros (sin BD, sin fixtures).

Verifican que:
1. Los archivos dead code / DEPRECATED fueron eliminados del módulo.
2. Los imports del módulo activo siguen funcionando sin errores.
3. Las funciones y constantes del dominio exportadas siguen siendo accesibles.
4. No hay referencias rotas en los __init__.py.
"""
import importlib
import os
import sys

import pytest

# ---------------------------------------------------------------------------
# Rutas de archivos que DEBEN HABER SIDO ELIMINADOS
# ---------------------------------------------------------------------------
NOMINA_ROOT = os.path.join(
    os.path.dirname(__file__),          # tests/unit/
    "..", "..",                          # apps/nomina/
)
NOMINA_ROOT = os.path.normpath(NOMINA_ROOT)

ARCHIVOS_ELIMINADOS = [
    "domain/services/report_service.py",
    "domain/services/retroactivo_service.py",
    "domain/services/calculadora_service.py",
    "domain/calculos_nomina.py",
    "domain/constants.py",
    "application/use_cases/liquidar_nomina_use_case.py",
    "application/services/documentos_nomina_service.py",
    "application/use_cases/generar_documentos_nomina_use_case.py",
    "application/strategies/estrategia_documentos_nomina.py",
]


class TestArchivosEliminados:
    """Confirma que el código muerto fue removido del repositorio."""

    @pytest.mark.parametrize("relpath", ARCHIVOS_ELIMINADOS)
    def test_archivo_no_existe(self, relpath: str) -> None:
        full = os.path.join(NOMINA_ROOT, relpath.replace("/", os.sep))
        assert not os.path.exists(full), (
            f"El archivo '{relpath}' debió eliminarse en F4.11 pero sigue presente."
        )


# ---------------------------------------------------------------------------
# Imports activos del dominio — deben seguir funcionando sin error
# ---------------------------------------------------------------------------

class TestImportsDominioActivos:
    """El grafo de importaciones del dominio no debe estar roto."""

    def test_domain_init_importable(self) -> None:
        mod = importlib.import_module("apps.nomina.domain")
        # Re-exportaciones públicas del dominio
        assert hasattr(mod, "calcular_salario_basico"), \
            "calcular_salario_basico no está en apps.nomina.domain"
        assert hasattr(mod, "calcular_aportes_patronales"), \
            "calcular_aportes_patronales no está en apps.nomina.domain"

    def test_domain_services_init_importable(self) -> None:
        mod = importlib.import_module("apps.nomina.domain.services")
        assert hasattr(mod, "calcular_valor_hora")
        assert hasattr(mod, "calcular_ibc")
        assert hasattr(mod, "calcular_provisiones_mensuales")

    def test_domain_constants_importable(self) -> None:
        mod = importlib.import_module("apps.nomina.domain.constants")
        assert hasattr(mod, "Parametros2025")

    def test_domain_constants_nomina_constants_importable(self) -> None:
        mod = importlib.import_module("apps.nomina.domain.constants.nomina_constants")
        assert hasattr(mod, "Parametros2025")
        assert hasattr(mod, "Parametros2026")

    def test_application_use_cases_init_importable(self) -> None:
        mod = importlib.import_module("apps.nomina.application.use_cases")
        assert hasattr(mod, "CalcularNominaUseCase")
        assert hasattr(mod, "AprobarPeriodoUseCase")
        assert hasattr(mod, "CrearEmpleadoUseCase")

    def test_application_services_init_importable(self) -> None:
        mod = importlib.import_module("apps.nomina.application.services")
        assert hasattr(mod, "NominaService")
        assert hasattr(mod, "IntegracionPresupuestalNominaService")
        assert hasattr(mod, "ValidacionPreparacionNominaService")

    def test_application_strategies_init_importable(self) -> None:
        """El __init__ de strategies está vacío pero debe importarse sin error."""
        importlib.import_module("apps.nomina.application.strategies")

    def test_no_import_calculadora_service(self) -> None:
        """CalculadoraNominaService fue eliminado; no debe existir en el namespace."""
        mod = importlib.import_module("apps.nomina.domain.services")
        assert not hasattr(mod, "CalculadoraNominaService"), \
            "CalculadoraNominaService debió eliminarse en F4.11"

    def test_no_import_reporte_nomina_service(self) -> None:
        """ReporteNominaService fue eliminado; no debe existir en el namespace."""
        mod = importlib.import_module("apps.nomina.domain.services")
        assert not hasattr(mod, "ReporteNominaService"), \
            "ReporteNominaService debió eliminarse en F4.11"


# ---------------------------------------------------------------------------
# Constantes del dominio — valores de negocio sin cambios
# ---------------------------------------------------------------------------

class TestConstantesDominioSinCambios:
    """Verifica que las constantes de negocio mantienen sus valores correctos."""

    def test_parametros_2025_smmlv(self) -> None:
        from apps.nomina.domain.constants.nomina_constants import Parametros2025
        assert Parametros2025.SMLMV == 1_423_500, \
            "SMLMV 2025 debe ser 1.423.500"

    def test_parametros_2025_auxilio_transporte(self) -> None:
        from apps.nomina.domain.constants.nomina_constants import Parametros2025
        assert Parametros2025.AUXILIO_TRANSPORTE == 200_000, \
            "Auxilio transporte 2025 debe ser 200.000"

    def test_parametros_2025_uvt(self) -> None:
        from apps.nomina.domain.constants.nomina_constants import Parametros2025
        assert Parametros2025.UVT == 49_799, \
            "UVT 2025 debe ser 49.799"

    def test_parametros_2026_smmlv_mayor_que_2025(self) -> None:
        from apps.nomina.domain.constants.nomina_constants import Parametros2025, Parametros2026
        assert Parametros2026.SMLMV > Parametros2025.SMLMV, \
            "SMLMV 2026 debe ser mayor que el 2025"


# ---------------------------------------------------------------------------
# Funciones de cálculo del dominio — humo básico
# ---------------------------------------------------------------------------

class TestFuncionesDominioHumo:
    """Smoke tests: cada función pública del dominio debe ser callable."""

    def test_calcular_valor_hora_callable(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_valor_hora
        resultado = calcular_valor_hora(1_423_500)
        assert isinstance(resultado, int)
        assert resultado > 0

    def test_calcular_ibc_callable(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_ibc
        ibc = calcular_ibc(salario_base=1_423_500)
        assert isinstance(ibc, int)
        assert ibc == 1_423_500

    def test_calcular_salud_empleado(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_salud_empleado
        salud = calcular_salud_empleado(ibc=1_423_500)
        assert isinstance(salud, int)
        assert salud > 0

    def test_calcular_pension_empleado(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_pension_empleado
        pension = calcular_pension_empleado(ibc=1_423_500)
        assert isinstance(pension, int)
        assert pension > 0

    def test_calcular_aportes_patronales_devuelve_dict(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_aportes_patronales
        resultado = calcular_aportes_patronales(
            ibc=1_423_500,
            clase_riesgo_arl='I',
            salario_base=1_423_500,
        )
        assert isinstance(resultado, dict)
        for clave in ("salud_empleador", "pension_empleador", "arl", "sena", "icbf", "caja_compensacion"):
            assert clave in resultado, f"Falta clave '{clave}' en aportes patronales"

    def test_calcular_provisiones_mensuales_devuelve_dict(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_provisiones_mensuales
        resultado = calcular_provisiones_mensuales(
            salario_base=1_423_500,
            auxilio_transporte=200_000,
            tipo_salario='ordinario',
        )
        assert isinstance(resultado, dict)
        for clave in ("prima", "cesantias", "intereses_cesantias", "vacaciones"):
            assert clave in resultado, f"Falta clave '{clave}' en provisiones"

    def test_calcular_neto_pagar(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import calcular_neto_pagar
        neto = calcular_neto_pagar(
            total_devengado=1_623_500,
            total_deducciones=200_000,
        )
        assert neto == 1_423_500

    def test_redondear_a_pila(self) -> None:
        from apps.nomina.domain.services.calculos_nomina_service import redondear_a_pila
        # Redondea al múltiplo de 100 superior
        assert redondear_a_pila(101) == 200
        assert redondear_a_pila(200) == 200


# ---------------------------------------------------------------------------
# Calculos_prestaciones — módulo activo
# ---------------------------------------------------------------------------

class TestCalculosPrestacionesActivo:
    """calculos_prestaciones.py es módulo activo; debe importar sin error."""

    def test_calculos_prestaciones_importable(self) -> None:
        mod = importlib.import_module("apps.nomina.domain.calculos_prestaciones")
        assert mod is not None

    def test_calculos_prestaciones_tiene_funcion_principal(self) -> None:
        from apps.nomina.domain import calculos_prestaciones
        # Verificar que tiene la función de doceavas que es el único punto de cálculo
        assert hasattr(calculos_prestaciones, "calcular_doceavas_prestaciones"), \
            "calculos_prestaciones debe tener la función calcular_doceavas_prestaciones"


# ---------------------------------------------------------------------------
# Deuda técnica documentada (sin implementar intencional)
# ---------------------------------------------------------------------------

class TestDeudaTecnicaDocumentada:
    """
    Verifica que los stubs intencionales están donde se esperan.
    Estos métodos existen en nomina_service pero lanzan NotImplementedError
    porque aún no están implementados. Se documentan aquí para visibilidad.
    """

    def test_nomina_service_stubs_documentados(self) -> None:
        """Los stubs de NominaService están identificados y documentados."""
        import inspect
        from apps.nomina.application.services.nomina_service import NominaService

        metodos_stub = [
            "anular_periodo",
            "reactivar_empleado",
            "obtener_novedad",
            "aprobar_novedad",
            "rechazar_novedad",
            "obtener_resumen_prestaciones",
            "generar_certificado_ingresos",
        ]
        for metodo in metodos_stub:
            assert hasattr(NominaService, metodo), \
                f"NominaService debe tener el stub '{metodo}' documentado"
            src = inspect.getsource(getattr(NominaService, metodo))
            assert "NotImplementedError" in src, \
                f"El método '{metodo}' debe lanzar NotImplementedError (stub intencional)"
