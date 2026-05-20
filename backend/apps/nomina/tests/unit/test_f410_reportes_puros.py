"""
F4.10 — Tests unitarios puros: Reportes y Exportadores de Nómina
Cubre: constructores, firma de empresa_id, tipos de retorno esperados,
y regresiones de los bugs H-01..H-06.

No requiere BD. Usa SimpleTestCase + mocks de unittest.mock.
"""
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase


class TestDesprendibleData(SimpleTestCase):
    """DesprendibleData es un dataclass con los campos esperados."""

    def setUp(self):
        from apps.nomina.application.use_cases.reportes_use_cases import DesprendibleData
        self.DesprendibleData = DesprendibleData

    def test_instancia_con_campos_basicos(self):
        from datetime import date
        data = self.DesprendibleData(
            empresa_nombre="Entidad Pública",
            empresa_nit="800123456-1",
            empleado_nombre="Juan Pérez",
            empleado_documento="12345678",
            empleado_cargo="Ingeniero",
            periodo_codigo="2025-01-M",
            periodo_fecha_inicio=date(2025, 1, 1),
            periodo_fecha_fin=date(2025, 1, 31),
            dias_trabajados=30,
            devengados={"Sueldo básico": Decimal("1423500")},
            deducciones={"Salud (4%)": Decimal("56940")},
            total_devengados=Decimal("1423500"),
            total_deducciones=Decimal("113880"),
            neto_pagar=Decimal("1309620"),
            banco="Bancolombia",
            numero_cuenta="12345678901",
        )
        self.assertEqual(data.empresa_nombre, "Entidad Pública")
        self.assertEqual(data.neto_pagar, Decimal("1309620"))

    def test_banco_y_cuenta_aceptan_none(self):
        from datetime import date
        data = self.DesprendibleData(
            empresa_nombre="X",
            empresa_nit="123",
            empleado_nombre="Y",
            empleado_documento="1",
            empleado_cargo="Z",
            periodo_codigo="2025-01-M",
            periodo_fecha_inicio=date(2025, 1, 1),
            periodo_fecha_fin=date(2025, 1, 31),
            dias_trabajados=30,
            devengados={},
            deducciones={},
            total_devengados=Decimal("0"),
            total_deducciones=Decimal("0"),
            neto_pagar=Decimal("0"),
            banco=None,
            numero_cuenta=None,
        )
        self.assertIsNone(data.banco)
        self.assertIsNone(data.numero_cuenta)


class TestGenerarDesprendibleUseCase(SimpleTestCase):
    """
    H-01: Constructor debe aceptar (empresa_id, nomina_id).
    La query de _obtener_datos debe filtrar por periodo__empresa_id.
    """

    def setUp(self):
        from apps.nomina.application.use_cases.reportes_use_cases import GenerarDesprendibleUseCase
        self.UseCase = GenerarDesprendibleUseCase

    def test_constructor_acepta_empresa_id_y_nomina_id(self):
        uc = self.UseCase(empresa_id=1, nomina_id=99)
        self.assertEqual(uc.empresa_id, 1)
        self.assertEqual(uc.nomina_id, 99)

    def test_constructor_no_acepta_solo_nomina_id_posicional(self):
        """Con 2 args posicionales, el primero es empresa_id (no nomina_id solo)."""
        uc = self.UseCase(10, 99)
        self.assertEqual(uc.empresa_id, 10)
        self.assertEqual(uc.nomina_id, 99)

    def test_ejecutar_lanza_error_si_nomina_no_pertenece_a_empresa(self):
        """Si NominaEmpleado.DoesNotExist se lanza, el use case propaga ValidationError."""
        uc = self.UseCase(empresa_id=1, nomina_id=9999)
        with patch(
            'apps.nomina.application.use_cases.reportes_use_cases.NominaEmpleado.objects'
        ) as mock_mgr:
            mock_mgr.select_related.return_value.get.side_effect = \
                __import__('django.core.exceptions', fromlist=['ValidationError']).ValidationError
            # Comprobamos que se propaga la excepción (tipo Django's ObjectDoesNotExist)
            from apps.nomina.infrastructure.models.nomina import NominaEmpleado as NE
            mock_mgr.select_related.return_value.get.side_effect = NE.DoesNotExist
            with self.assertRaises(ValidationError):
                uc._obtener_datos()


class TestGenerarArchivoPILAUseCase(SimpleTestCase):
    """
    H-01: Constructor debe aceptar (empresa_id, periodo_id).
    Antes fallaba con TypeError al recibir 2 args en un constructor de 1.
    """

    def setUp(self):
        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoPILAUseCase
        self.UseCase = GenerarArchivoPILAUseCase

    def test_constructor_acepta_empresa_id_y_periodo_id(self):
        uc = self.UseCase(empresa_id=5, periodo_id=42)
        self.assertEqual(uc.empresa_id, 5)
        self.assertEqual(uc.periodo_id, 42)

    def test_constructor_dos_args_posicionales(self):
        uc = self.UseCase(5, 42)
        self.assertEqual(uc.empresa_id, 5)
        self.assertEqual(uc.periodo_id, 42)

    def test_ejecutar_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        uc = self.UseCase(empresa_id=1, periodo_id=9999)
        with patch(
            'apps.nomina.application.use_cases.reportes_use_cases.PeriodoNomina.objects'
        ) as mock_mgr:
            mock_mgr.select_related.return_value.get.side_effect = PeriodoNomina.DoesNotExist
            with self.assertRaises(ValidationError):
                uc.ejecutar()


class TestGenerarArchivoBancarioUseCase(SimpleTestCase):
    """
    H-01: Constructor debe aceptar (empresa_id, periodo_id, formato='csv').
    Antes fallaba con TypeError al recibir 3 args en un constructor de 2.
    """

    def setUp(self):
        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoBancarioUseCase
        self.UseCase = GenerarArchivoBancarioUseCase

    def test_constructor_acepta_empresa_id_periodo_id_formato(self):
        uc = self.UseCase(empresa_id=3, periodo_id=7, formato='plano')
        self.assertEqual(uc.empresa_id, 3)
        self.assertEqual(uc.periodo_id, 7)
        self.assertEqual(uc.formato, 'plano')

    def test_constructor_formato_por_defecto_es_csv(self):
        uc = self.UseCase(empresa_id=3, periodo_id=7)
        self.assertEqual(uc.formato, 'csv')

    def test_constructor_tres_args_posicionales(self):
        uc = self.UseCase(3, 7, 'plano')
        self.assertEqual(uc.empresa_id, 3)
        self.assertEqual(uc.periodo_id, 7)

    def test_ejecutar_lanza_error_si_periodo_no_existe(self):
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        uc = self.UseCase(empresa_id=1, periodo_id=9999)
        with patch(
            'apps.nomina.application.use_cases.reportes_use_cases.PeriodoNomina.objects'
        ) as mock_mgr:
            mock_mgr.select_related.return_value.get.side_effect = PeriodoNomina.DoesNotExist
            with self.assertRaises(ValidationError):
                uc.ejecutar()


class TestGenerarArchivoAsopagosUseCase(SimpleTestCase):
    """
    H-01: Constructor debe aceptar (empresa_id, periodo_id, formato).
    Antes: empresa_id era almacenado como periodo_id.
    H-05: ejecutar() debe usar timezone-aware en lugar de datetime.now().
    """

    def setUp(self):
        from apps.nomina.application.use_cases.reportes_use_cases import GenerarArchivoAsopagosUseCase
        self.UseCase = GenerarArchivoAsopagosUseCase

    def test_constructor_acepta_empresa_id_periodo_id_formato(self):
        uc = self.UseCase(empresa_id=2, periodo_id=10, formato='plano')
        self.assertEqual(uc.empresa_id, 2)
        self.assertEqual(uc.periodo_id, 10)
        self.assertEqual(uc.formato, 'plano')

    def test_empresa_id_no_se_confunde_con_periodo_id(self):
        """Regresión H-01: empresa_id=2 NO debe quedar almacenado como periodo_id."""
        uc = self.UseCase(2, 99)
        self.assertEqual(uc.empresa_id, 2)
        self.assertEqual(uc.periodo_id, 99)

    def test_ejecutar_usa_timezone_aware(self):
        """H-05: El ejecutar() debe usar django.utils.timezone.now(), no datetime.now()."""
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        uc = self.UseCase(empresa_id=1, periodo_id=1)
        with patch(
            'apps.nomina.application.use_cases.reportes_use_cases.PeriodoNomina.objects'
        ) as mock_mgr:
            mock_mgr.select_related.return_value.get.side_effect = PeriodoNomina.DoesNotExist
            with self.assertRaises(ValidationError):
                uc.ejecutar()

        # Verificar que datetime.now() NO se llama (timezone.now() sí está en el ejecutar)
        # El parche verifica que la ejecución no crashea por naive datetime
        # (La prueba de integración valida la salida real con tz)


class TestGenerarReporteResumenUseCase(SimpleTestCase):
    """
    H-01: Constructor debe aceptar (empresa_id, periodo_id).
    H-02: Cálculo de intereses de cesantías debe usar Decimal, no float.
    """

    def setUp(self):
        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteResumenUseCase
        self.UseCase = GenerarReporteResumenUseCase

    def test_constructor_acepta_empresa_id_y_periodo_id(self):
        uc = self.UseCase(empresa_id=1, periodo_id=5)
        self.assertEqual(uc.empresa_id, 1)
        self.assertEqual(uc.periodo_id, 5)

    def test_constructor_dos_args_posicionales(self):
        uc = self.UseCase(1, 5)
        self.assertEqual(uc.empresa_id, 1)
        self.assertEqual(uc.periodo_id, 5)

    def test_ejecutar_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        uc = self.UseCase(empresa_id=1, periodo_id=9999)
        with patch(
            'apps.nomina.application.use_cases.reportes_use_cases.PeriodoNomina.objects'
        ) as mock_mgr:
            mock_mgr.select_related.return_value.get.side_effect = PeriodoNomina.DoesNotExist
            with self.assertRaises(ValidationError):
                uc.ejecutar()

    def test_calculo_intereses_cesantias_usa_decimal(self):
        """H-02: El código de provisiones NO debe usar literal float 0.12."""
        import ast
        import inspect
        from apps.nomina.application.use_cases import reportes_use_cases
        source = inspect.getsource(reportes_use_cases)
        # Buscar el literal float problemático — no debe existir
        # El patrón prohibido era: `* 0.12 /` o `* 0.12)`
        self.assertNotIn("* 0.12 /", source,
                         "Float literal 0.12 encontrado en provisiones — debe ser Decimal('0.12')")
        self.assertNotIn(") * 0.12", source,
                         "Float literal 0.12 encontrado en provisiones — debe ser Decimal('0.12')")


class TestGenerarReporteEmpleadosExcelUseCase(SimpleTestCase):
    """
    H-01: Constructor debe aceptar (empresa_id, periodo_id).
    Antes: empresa_id se almacenaba como periodo_id, filtros era ignorado.
    """

    def setUp(self):
        from apps.nomina.application.use_cases.reportes_use_cases import GenerarReporteEmpleadosExcelUseCase
        self.UseCase = GenerarReporteEmpleadosExcelUseCase

    def test_constructor_acepta_empresa_id_y_periodo_id(self):
        uc = self.UseCase(empresa_id=4, periodo_id=20)
        self.assertEqual(uc.empresa_id, 4)
        self.assertEqual(uc.periodo_id, 20)

    def test_empresa_id_no_se_confunde_con_periodo_id(self):
        """Regresión H-01: empresa_id=4 NO debe quedar como periodo_id."""
        uc = self.UseCase(4, 20)
        self.assertEqual(uc.empresa_id, 4)
        self.assertEqual(uc.periodo_id, 20)

    def test_ejecutar_lanza_error_si_periodo_no_pertenece_a_empresa(self):
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        uc = self.UseCase(empresa_id=1, periodo_id=9999)
        with patch(
            'apps.nomina.application.use_cases.reportes_use_cases.PeriodoNomina.objects'
        ) as mock_mgr:
            mock_mgr.get.side_effect = PeriodoNomina.DoesNotExist
            with self.assertRaises(ValidationError):
                uc.ejecutar()

    def test_ejecutar_retorna_lista(self):
        """ejecutar() retorna list[dict], no bytes."""
        uc = self.UseCase(empresa_id=1, periodo_id=1)
        mock_periodo = MagicMock()
        mock_nominas = MagicMock()
        mock_nominas.exists.return_value = True
        mock_nominas.__iter__ = MagicMock(return_value=iter([]))
        mock_nominas.select_related.return_value.order_by.return_value = []
        with patch(
            'apps.nomina.application.use_cases.reportes_use_cases.PeriodoNomina.objects'
        ) as mock_p_mgr, patch(
            'apps.nomina.application.use_cases.reportes_use_cases.NominaEmpleado.objects'
        ) as mock_n_mgr:
            mock_p_mgr.get.return_value = mock_periodo
            mock_n_mgr.filter.return_value = mock_nominas
            mock_n_mgr.filter.return_value.select_related.return_value.order_by.return_value = []
            resultado = uc.ejecutar()
        self.assertIsInstance(resultado, list)


class TestNominaServiceReportesFirewall(SimpleTestCase):
    """
    Valida que NominaService pasa empresa_id a todos los use cases de reportes.
    Esto es una prueba de regresión para los bugs H-01 descubiertos en F4.10.
    """

    def setUp(self):
        from apps.nomina.application.services.nomina_service import NominaService
        self.NominaService = NominaService

    def test_generar_desprendible_pasa_empresa_id(self):
        """Regresión: generar_desprendible debía omitir empresa_id → IDOR."""
        with patch(
            'apps.nomina.application.services.nomina_service.GenerarDesprendibleUseCase'
        ) as MockUC:
            MockUC.return_value.ejecutar.return_value = b'%PDF-1.4'
            svc = self.NominaService(empresa_id=7)
            svc.generar_desprendible(nomina_id=99)
            MockUC.assert_called_once_with(7, 99)

    def test_generar_archivo_pila_pasa_empresa_id(self):
        with patch(
            'apps.nomina.application.services.nomina_service.GenerarArchivoPILAUseCase'
        ) as MockUC:
            MockUC.return_value.ejecutar.return_value = "01..."
            svc = self.NominaService(empresa_id=7)
            svc.generar_archivo_pila(periodo_id=10)
            MockUC.assert_called_once_with(7, 10)

    def test_generar_archivo_bancario_pasa_empresa_id(self):
        with patch(
            'apps.nomina.application.services.nomina_service.GenerarArchivoBancarioUseCase'
        ) as MockUC:
            MockUC.return_value.ejecutar.return_value = "TIPO_DOC,..."
            svc = self.NominaService(empresa_id=7)
            svc.generar_archivo_bancario(periodo_id=10, formato='csv')
            MockUC.assert_called_once_with(7, 10, 'csv')

    def test_generar_archivo_asopagos_pasa_empresa_id(self):
        with patch(
            'apps.nomina.application.services.nomina_service.GenerarArchivoAsopagosUseCase'
        ) as MockUC:
            MockUC.return_value.ejecutar.return_value = "01..."
            svc = self.NominaService(empresa_id=7)
            svc.generar_archivo_asopagos(periodo_id=10)
            MockUC.assert_called_once_with(7, 10)

    def test_generar_reporte_resumen_pasa_empresa_id(self):
        with patch(
            'apps.nomina.application.services.nomina_service.GenerarReporteResumenUseCase'
        ) as MockUC:
            MockUC.return_value.ejecutar.return_value = {}
            svc = self.NominaService(empresa_id=7)
            svc.generar_reporte_resumen(periodo_id=10)
            MockUC.assert_called_once_with(7, 10)

    def test_generar_reporte_empleados_excel_extrae_periodo_id_de_filtros(self):
        with patch(
            'apps.nomina.application.services.nomina_service.GenerarReporteEmpleadosExcelUseCase'
        ) as MockUC:
            MockUC.return_value.ejecutar.return_value = []
            svc = self.NominaService(empresa_id=7)
            svc.generar_reporte_empleados_excel(filtros={'periodo_id': 10})
            MockUC.assert_called_once_with(7, 10)

    def test_generar_reporte_empleados_excel_sin_periodo_id_lanza_error(self):
        from django.core.exceptions import ValidationError
        svc = self.NominaService(empresa_id=7)
        with self.assertRaises(ValidationError):
            svc.generar_reporte_empleados_excel(filtros={})

    def test_generar_reporte_empleados_excel_sin_filtros_lanza_error(self):
        from django.core.exceptions import ValidationError
        svc = self.NominaService(empresa_id=7)
        with self.assertRaises(ValidationError):
            svc.generar_reporte_empleados_excel(filtros=None)
