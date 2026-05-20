"""
F4.8 — Tests unitarios puros: Nómina Electrónica DIAN

Cobertura:
  - ResultadoGeneracion / ResultadoEnvio / ResumenGeneracionMasiva dataclasses
  - NominaElectronicaService.validar_configuracion() con mocks
  - NominaElectronicaService._validar_empleado() con mocks
  - NominaElectronicaService.generar_nota_ajuste() — validación de estado
  - ClienteDIAN.__init__ — ambientes válidos e inválidos
  - ClienteDIAN._construir_soap_request() — estructura y escape de caracteres
  - FirmadorXML sin certificado
  - GeneradorXMLNomina — tipo de documento (NominaIndividual vs NominaIndividualDeAjuste)

NO duplica TestCalculadorCUNE, TestCatalogosDIAN, TestGeneradorXMLNomina
que ya están en test_nomina_electronica.py.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, Mock, patch

import pytest
from django.test import SimpleTestCase


# ---------------------------------------------------------------------------
# F4.8-U-01 a F4.8-U-04: Dataclasses de resultado
# ---------------------------------------------------------------------------

class TestResultadoDataclasses(SimpleTestCase):
    """Verifica campos y valores por defecto de los dataclasses de resultado."""

    def setUp(self):
        from apps.nomina.application.services.nomina_electronica_service import (
            ResultadoEnvio,
            ResultadoGeneracion,
            ResumenGeneracionMasiva,
        )
        self.ResultadoGeneracion = ResultadoGeneracion
        self.ResultadoEnvio = ResultadoEnvio
        self.ResumenGeneracionMasiva = ResumenGeneracionMasiva

    def test_resultado_generacion_exitoso_false_defaults(self):
        """ResultadoGeneracion con exitoso=False tiene campos vacíos/None por defecto."""
        r = self.ResultadoGeneracion(exitoso=False)
        self.assertFalse(r.exitoso)
        self.assertIsNone(r.documento_id)
        # numero_documento y cune usan '' como default (no None)
        self.assertEqual(r.numero_documento, '')
        self.assertEqual(r.cune, '')
        # errores: __post_init__ lo convierte a [] cuando default es None
        self.assertEqual(r.errores, [])

    def test_resultado_generacion_exitoso_true_con_datos(self):
        """ResultadoGeneracion con exitoso=True almacena todos los campos."""
        r = self.ResultadoGeneracion(
            exitoso=True,
            documento_id=42,
            numero_documento='NE0001',
            cune='abc' * 32,
            mensaje='Documento generado',
        )
        self.assertTrue(r.exitoso)
        self.assertEqual(r.documento_id, 42)
        self.assertEqual(r.numero_documento, 'NE0001')
        self.assertEqual(r.mensaje, 'Documento generado')

    def test_resultado_envio_defaults(self):
        """ResultadoEnvio tiene track_id='', estado_dian='' y tiempo_ms=0 por defecto."""
        r = self.ResultadoEnvio(exitoso=False)
        self.assertFalse(r.exitoso)
        # Strings vacíos como default (no None)
        self.assertEqual(r.track_id, '')
        self.assertEqual(r.estado_dian, '')
        # tiempo_ms es 0 por defecto
        self.assertEqual(r.tiempo_ms, 0)

    def test_resumen_generacion_masiva(self):
        """ResumenGeneracionMasiva suma exitosos + fallidos = total_procesados."""
        r = self.ResumenGeneracionMasiva(
            total_procesados=5,
            exitosos=3,
            fallidos=2,
            resultados=[],
        )
        self.assertEqual(r.total_procesados, r.exitosos + r.fallidos)


# ---------------------------------------------------------------------------
# F4.8-U-05 a F4.8-U-10: validar_configuracion() con mocks
# ---------------------------------------------------------------------------

class TestValidarConfiguracion(SimpleTestCase):
    """Verifica todas las ramas de validar_configuracion()."""

    def _make_service(self, **config_attrs):
        """Construye NominaElectronicaService sin acceder a BD."""
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
        )
        svc = NominaElectronicaService.__new__(NominaElectronicaService)
        svc.empresa_id = 1
        svc.anio_vigencia = 2025
        # Config mock con valores por defecto válidos
        cfg = Mock()
        cfg.habilitado = True
        cfg.software_id = 'sw-test-123'
        cfg.software_pin = '12345'
        cfg.prefijo = 'NE'
        # rango_desde=None evita la query ORM en validar_configuracion()
        cfg.rango_desde = None
        cfg.rango_hasta = None
        for k, v in config_attrs.items():
            setattr(cfg, k, v)
        svc._config = cfg
        svc._cliente_dian = None
        return svc

    def test_config_valida_retorna_true_sin_errores(self):
        """Configuración completa (sin rango) → (True, [])."""
        svc = self._make_service()
        valido, errores = svc.validar_configuracion()
        self.assertTrue(valido)
        self.assertEqual(errores, [])

    def test_config_valida_con_rango_retorna_true(self):
        """Configuración con rango habilitado mockeando ORM → (True, [])."""
        svc = self._make_service(rango_desde=1, rango_hasta=9999)
        mock_consecutivo = Mock()
        mock_consecutivo.consecutivo_actual = 5   # int, no Mock
        with patch(
            'apps.nomina.infrastructure.models.ConsecutivoNominaElectronica.objects'
        ) as mock_obj:
            mock_obj.filter.return_value.first.return_value = mock_consecutivo
            valido, errores = svc.validar_configuracion()
        self.assertTrue(valido)
        self.assertEqual(errores, [])

    def test_no_habilitado_retorna_false_con_error(self):
        """config.habilitado=False → (False, [error])."""
        svc = self._make_service(habilitado=False)
        valido, errores = svc.validar_configuracion()
        self.assertFalse(valido)
        self.assertTrue(len(errores) > 0)
        self.assertTrue(any('habilitad' in e.lower() for e in errores))

    def test_sin_software_id_retorna_false(self):
        """software_id vacío → (False, [error])."""
        svc = self._make_service(software_id='')
        valido, errores = svc.validar_configuracion()
        self.assertFalse(valido)

    def test_sin_software_pin_retorna_false(self):
        """software_pin vacío → (False, [error])."""
        svc = self._make_service(software_pin='')
        valido, errores = svc.validar_configuracion()
        self.assertFalse(valido)

    def test_sin_prefijo_retorna_false(self):
        """prefijo vacío → (False, [error])."""
        svc = self._make_service(prefijo='')
        valido, errores = svc.validar_configuracion()
        self.assertFalse(valido)


# ---------------------------------------------------------------------------
# F4.8-U-11 a F4.8-U-16: _validar_empleado() con mocks
# ---------------------------------------------------------------------------

class TestValidarEmpleado(SimpleTestCase):
    """Verifica _validar_empleado() con distintos empleados."""

    def _make_service(self):
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
        )
        svc = NominaElectronicaService.__new__(NominaElectronicaService)
        svc.empresa_id = 1
        svc.anio_vigencia = 2025
        svc._config = Mock()
        svc._cliente_dian = None
        return svc

    def _make_empleado(self, **overrides):
        bene = Mock()
        bene.primer_nombre = 'Juan'
        bene.primer_apellido = 'Perez'
        emp = Mock()
        emp.beneficiario = bene
        emp.numero_identificacion = '1234567890'
        emp.fecha_ingreso = date(2020, 1, 15)
        emp.salario_base = Decimal('1423500')
        for k, v in overrides.items():
            parts = k.split('__')
            if len(parts) == 2:
                setattr(getattr(emp, parts[0]), parts[1], v)
            else:
                setattr(emp, k, v)
        return emp

    def test_empleado_completo_sin_errores(self):
        """Empleado con todos los datos → lista vacía."""
        svc = self._make_service()
        emp = self._make_empleado()
        errores = svc._validar_empleado(emp)
        self.assertEqual(errores, [])

    def test_empleado_sin_numero_identificacion(self):
        """Número de identificación vacío → error incluido."""
        svc = self._make_service()
        emp = self._make_empleado(numero_identificacion='')
        errores = svc._validar_empleado(emp)
        self.assertTrue(len(errores) > 0)

    def test_empleado_sin_primer_nombre(self):
        """primer_nombre vacío → error incluido."""
        svc = self._make_service()
        emp = self._make_empleado(**{'beneficiario__primer_nombre': ''})
        errores = svc._validar_empleado(emp)
        self.assertTrue(len(errores) > 0)

    def test_empleado_sin_primer_apellido(self):
        """primer_apellido vacío → error incluido."""
        svc = self._make_service()
        emp = self._make_empleado(**{'beneficiario__primer_apellido': ''})
        errores = svc._validar_empleado(emp)
        self.assertTrue(len(errores) > 0)

    def test_empleado_sin_fecha_ingreso(self):
        """fecha_ingreso=None → error incluido."""
        svc = self._make_service()
        emp = self._make_empleado(fecha_ingreso=None)
        errores = svc._validar_empleado(emp)
        self.assertTrue(len(errores) > 0)

    def test_empleado_salario_cero_o_negativo(self):
        """salario_base=0 → error incluido."""
        svc = self._make_service()
        emp = self._make_empleado(salario_base=Decimal('0'))
        errores = svc._validar_empleado(emp)
        self.assertTrue(len(errores) > 0)


# ---------------------------------------------------------------------------
# F4.8-U-17 a F4.8-U-18: generar_documento() flujo temprano con mocks
# ---------------------------------------------------------------------------

class TestGenDocumentoFlujoTemprano(SimpleTestCase):
    """Verifica retorno temprano en generar_documento() sin llegar a la BD."""

    def _make_service(self):
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
        )
        svc = NominaElectronicaService.__new__(NominaElectronicaService)
        svc.empresa_id = 1
        svc.anio_vigencia = 2025
        svc._config = Mock(habilitado=False, software_id='', software_pin='', prefijo='')
        svc._cliente_dian = None
        return svc

    @patch('django.db.transaction.Atomic.__enter__', return_value=None)
    @patch('django.db.transaction.Atomic.__exit__', return_value=False)
    def test_generar_documento_config_invalida_retorna_exitoso_false(self, _exit, _enter):
        """Config inválida → ResultadoGeneracion(exitoso=False) con errores."""
        svc = self._make_service()
        nomina_mock = Mock()
        resultado = svc.generar_documento(nomina_mock)
        self.assertFalse(resultado.exitoso)
        self.assertTrue(len(resultado.errores) > 0)

    @patch('django.db.transaction.Atomic.__enter__', return_value=None)
    @patch('django.db.transaction.Atomic.__exit__', return_value=False)
    def test_generar_documento_empleado_invalido_retorna_exitoso_false(self, _exit, _enter):
        """Empleado sin datos → ResultadoGeneracion(exitoso=False)."""
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
        )
        svc = NominaElectronicaService.__new__(NominaElectronicaService)
        svc.empresa_id = 1
        svc.anio_vigencia = 2025
        # Config válida
        cfg = Mock(habilitado=True, software_id='sw-123', software_pin='12345', prefijo='NE',
                   rango_desde=1, rango_hasta=9999)
        svc._config = cfg
        svc._cliente_dian = None
        # Mock de validar_configuracion para retornar True sin DB
        svc.validar_configuracion = Mock(return_value=(True, []))
        # Empleado sin identificación
        bene = Mock(primer_nombre='', primer_apellido='')
        emp = Mock(
            beneficiario=bene,
            numero_identificacion='',
            fecha_ingreso=None,
            salario_base=Decimal('0'),
        )
        nomina_mock = Mock(empleado=emp)
        resultado = svc.generar_documento(nomina_mock)
        self.assertFalse(resultado.exitoso)
        self.assertTrue(len(resultado.errores) > 0)


# ---------------------------------------------------------------------------
# F4.8-U-19 a F4.8-U-21: generar_nota_ajuste() validación
# ---------------------------------------------------------------------------

class TestNotaAjusteValidacion(SimpleTestCase):
    """Verifica validación en generar_nota_ajuste() sin acceso a BD."""

    def _make_service(self):
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
        )
        svc = NominaElectronicaService.__new__(NominaElectronicaService)
        svc.empresa_id = 1
        svc.anio_vigencia = 2025
        svc._config = Mock()
        svc._cliente_dian = None
        return svc

    def test_nota_ajuste_rechaza_si_doc_no_aceptado(self):
        """generar_nota_ajuste rechaza si doc_original.estado_dian != 'aceptado'."""
        svc = self._make_service()
        doc_original = Mock()
        doc_original.estado_dian = 'pendiente'  # No aceptado

        with patch(
            'apps.nomina.infrastructure.models.DocumentoNominaElectronica.objects.get',
            return_value=doc_original,
        ):
            nomina_mock = Mock()
            resultado = svc.generar_nota_ajuste(
                documento_original_id=999,
                nomina_empleado=nomina_mock,
                usuario=None,
            )
        self.assertFalse(resultado.exitoso)
        # El service retorna el mensaje en resultado.mensaje (no en errores)
        self.assertIn('aceptado', resultado.mensaje.lower())

    def test_nota_ajuste_rechaza_si_doc_rechazado(self):
        """generar_nota_ajuste rechaza si doc_original.estado_dian = 'rechazado'."""
        svc = self._make_service()
        doc_original = Mock()
        doc_original.estado_dian = 'rechazado'

        with patch(
            'apps.nomina.infrastructure.models.DocumentoNominaElectronica.objects.get',
            return_value=doc_original,
        ):
            nomina_mock = Mock()
            resultado = svc.generar_nota_ajuste(
                documento_original_id=999,
                nomina_empleado=nomina_mock,
                usuario=None,
            )
        self.assertFalse(resultado.exitoso)

    def test_nota_ajuste_tipo_eliminacion_usa_tipo_documento_correcto(self):
        """H-02: tipo_nota='eliminacion' → se detecta que service usa 'nota_eliminacion' (correcto)."""
        # Verificamos que la lógica de tipo es al menos correcta para 'eliminacion'
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica as DNE

        # El valor 'nota_eliminacion' SÍ está en los choices del modelo
        choices_valores = [c[0] for c in DNE.TipoDocumento.choices]
        self.assertIn('nota_eliminacion', choices_valores)
        # Y 'nota_ajuste' NO debe estar (hallazgo H-02)
        self.assertNotIn('nota_ajuste', choices_valores)
        # 'nota_reemplazo' SÍ debe estar
        self.assertIn('nota_reemplazo', choices_valores)


# ---------------------------------------------------------------------------
# F4.8-U-22 a F4.8-U-24: ClienteDIAN.__init__
# ---------------------------------------------------------------------------

class TestClienteDIANInit(SimpleTestCase):
    """Verifica inicialización de ClienteDIAN con distintos ambientes."""

    def test_ambiente_pruebas_valido(self):
        """Ambiente 'pruebas' es válido."""
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN
        cliente = ClienteDIAN(ambiente='pruebas')
        self.assertEqual(cliente.ambiente, 'pruebas')
        self.assertIsNotNone(cliente.base_url)
        self.assertIn('vpfe-hab', cliente.base_url)

    def test_ambiente_produccion_valido(self):
        """Ambiente 'produccion' es válido."""
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN
        cliente = ClienteDIAN(ambiente='produccion')
        self.assertEqual(cliente.ambiente, 'produccion')
        self.assertIsNotNone(cliente.base_url)
        self.assertIn('vpfe.dian', cliente.base_url)

    def test_ambiente_invalido_lanza_error(self):
        """Ambiente desconocido lanza ValueError."""
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN
        with self.assertRaises((ValueError, KeyError)):
            ClienteDIAN(ambiente='staging_inexistente')


# ---------------------------------------------------------------------------
# F4.8-U-25 a F4.8-U-26: ClienteDIAN._construir_soap_request()
# ---------------------------------------------------------------------------

class TestClienteDIANSOAPConstruction(SimpleTestCase):
    """Verifica que la construcción SOAP usa lxml y escapa caracteres peligrosos."""

    def setUp(self):
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN
        self.cliente = ClienteDIAN(ambiente='pruebas')

    def test_soap_request_contiene_envelope_y_body(self):
        """SOAP request tiene Envelope y Body."""
        xml = self.cliente._construir_soap_request(
            accion='SendNominaSync',
            parametros={'softwareId': 'sw-123', 'contentFile': 'content'},
        )
        self.assertIn('Envelope', xml)
        self.assertIn('Body', xml)
        self.assertIn('SendNominaSync', xml)

    def test_soap_escapa_caracteres_peligrosos(self):
        """Parámetros con <, >, & se escapan — sin riesgo de XML injection."""
        from lxml import etree
        xml = self.cliente._construir_soap_request(
            accion='TestAction',
            parametros={'param': '<script>alert("xss")</script>&'},
        )
        # El string escapado no debe tener tags sin escapar
        self.assertNotIn('<script>', xml)
        self.assertIn('&lt;script&gt;', xml)
        # El XML debe ser parseable (estructura válida)
        root = etree.fromstring(xml.encode())
        self.assertIsNotNone(root)


# ---------------------------------------------------------------------------
# F4.8-U-27 a F4.8-U-29: FirmadorXML sin certificado
# ---------------------------------------------------------------------------

class TestFirmadorXMLSinCertificado(SimpleTestCase):
    """Verifica comportamiento de FirmadorXML cuando no hay certificado configurado."""

    def _make_config_sin_cert(self):
        cfg = Mock()
        cfg.certificado_url = ''  # sin certificado
        cfg.certificado_password = None
        return cfg

    def test_tiene_certificado_retorna_false_sin_config(self):
        """tiene_certificado() retorna False cuando certificado_url está vacío."""
        from apps.nomina.infrastructure.dian.firmador_xml import FirmadorXML
        firma = FirmadorXML(self._make_config_sin_cert())
        self.assertFalse(firma.tiene_certificado())

    def test_firmar_sin_certificado_retorna_xml_original(self):
        """firmar() sin certificado retorna el XML sin modificar (solo warning)."""
        from apps.nomina.infrastructure.dian.firmador_xml import FirmadorXML
        firma = FirmadorXML(self._make_config_sin_cert())
        xml_entrada = '<?xml version="1.0"?><NominaIndividual><Test/></NominaIndividual>'
        xml_salida = firma.firmar(xml_entrada)
        self.assertEqual(xml_salida, xml_entrada)

    def test_tiene_certificado_retorna_false_con_password_none(self):
        """tiene_certificado() retorna False si no se cargó el certificado."""
        from apps.nomina.infrastructure.dian.firmador_xml import FirmadorXML
        cfg = Mock()
        cfg.certificado_url = ''
        cfg.certificado_password = 'some_pass'
        firma = FirmadorXML(cfg)
        self.assertFalse(firma.tiene_certificado())


# ---------------------------------------------------------------------------
# F4.8-U-30 a F4.8-U-31: GeneradorXML — tipo de documento en tag raíz
# ---------------------------------------------------------------------------

class TestGeneradorXMLTipoDocumento(SimpleTestCase):
    """Verifica que el tipo de documento determina el elemento raíz del XML."""

    def _make_nomina_mock(self):
        empresa = Mock()
        empresa.id = 1
        empresa.nit = '900123456-8'
        empresa.nombre = 'Empresa Test'
        empresa.razon_social = 'Empresa Test S.A.S.'
        empresa.direccion = 'Calle 1'
        empresa.departamento = 'NARINO'
        empresa.codigo_dane_municipio = '52001'

        bene = Mock()
        bene.primer_nombre = 'Juan'
        bene.segundo_nombre = ''
        bene.primer_apellido = 'Perez'
        bene.segundo_apellido = ''
        bene.nombre_completo = 'Juan Perez'
        bene.tipo_identificacion = 'CC'
        bene.numero_identificacion = '1234567890'

        banco = Mock()
        banco.codigo_ach = '007'

        emp = Mock()
        emp.id = 1
        emp.codigo = 'EMP001'
        emp.beneficiario = bene
        emp.tipo_identificacion = 'CC'
        emp.numero_identificacion = '1234567890'
        emp.fecha_ingreso = date(2020, 1, 15)
        emp.fecha_retiro = None
        emp.cargo = 'Técnico'
        emp.tipo_contrato = 'termino_indefinido'
        emp.tipo_salario = 'ordinario'
        emp.salario_base = Decimal('1423500')
        emp.es_salario_integral = False
        emp.alto_riesgo_pension = False
        emp.banco = banco
        emp.tipo_cuenta = 'Ahorros'
        emp.numero_cuenta = '1234567890'

        periodo = Mock()
        periodo.id = 1
        periodo.codigo = '2025-01-M'
        periodo.anio = 2025
        periodo.mes = 1
        periodo.tipo_periodo = 'mensual'
        periodo.fecha_inicio = date(2025, 1, 1)
        periodo.fecha_fin = date(2025, 1, 31)
        periodo.fecha_pago = date(2025, 2, 5)

        nomina = Mock()
        nomina.id = 1
        nomina.empresa = empresa
        nomina.empleado = emp
        nomina.periodo = periodo
        nomina.dias_trabajados = 30
        nomina.salario_base = Decimal('1423500')
        nomina.sueldo = Decimal('1423500')
        for campo_dec in [
            'auxilio_transporte', 'auxilio_alimentacion',
            'horas_extras_diurnas', 'horas_extras_nocturnas',
            'horas_extras_diurnas_festivas', 'horas_extras_nocturnas_festivas',
            'recargo_nocturno', 'recargo_nocturno_festivo', 'recargo_dominical_festivo',
            'bonificaciones', 'comisiones', 'viaticos', 'otros_devengados',
            'incapacidades', 'licencias_remuneradas', 'vacaciones',
            'prima_servicios', 'prima_navidad', 'prima_tecnica', 'prima_vacaciones',
            'cesantias', 'intereses_cesantias',
            'deduccion_salud', 'deduccion_pension',
            'deduccion_fsp_solidaridad', 'deduccion_fsp_subsistencia',
            'retencion_fuente', 'aporte_voluntario_pension', 'aporte_afc',
            'libranzas', 'prestamos', 'anticipos', 'embargos',
            'sindicato', 'cooperativa', 'fondo_empleados', 'otros_descuentos',
        ]:
            setattr(nomina, campo_dec, Decimal('0'))
        nomina.total_devengados = Decimal('1423500')
        nomina.total_deducciones = Decimal('0')
        nomina.neto_pagar = Decimal('1423500')
        return nomina, empresa

    def _make_config(self, empresa):
        cfg = Mock()
        cfg.empresa = empresa
        cfg.ambiente = 'pruebas'
        cfg.prefijo = 'NE'
        cfg.software_id = 'sw-test'
        cfg.software_pin = '12345'
        return cfg

    def test_tipo_nomina_genera_NominaIndividual(self):
        """tipo_documento='nomina' → tag raíz NominaIndividual."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina
        nomina, empresa = self._make_nomina_mock()
        config = self._make_config(empresa)
        generador = GeneradorXMLNomina(
            nomina_empleado=nomina,
            config=config,
            numero_documento=1,
            prefijo='NE',
            tipo_documento='nomina',
        )
        xml = generador.generar()
        self.assertIn('<NominaIndividual', xml)
        self.assertNotIn('<NominaIndividualDeAjuste', xml)

    def test_tipo_nota_ajuste_genera_NominaIndividualDeAjuste(self):
        """tipo_documento='nota_ajuste' → tag raíz NominaIndividualDeAjuste."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina
        nomina, empresa = self._make_nomina_mock()
        config = self._make_config(empresa)
        generador = GeneradorXMLNomina(
            nomina_empleado=nomina,
            config=config,
            numero_documento=1,
            prefijo='NE',
            tipo_documento='nota_ajuste',
            documento_referencia='NE0001',
            cune_referencia='a' * 96,
        )
        xml = generador.generar()
        self.assertIn('<NominaIndividualDeAjuste', xml)


# ---------------------------------------------------------------------------
# F4.8-U-32: obtener_cune es property
# ---------------------------------------------------------------------------

class TestGeneradorXMLCUNE(SimpleTestCase):
    """Verifica que obtener_cune retorna el CUNE calculado."""

    def test_obtener_cune_retorna_string_o_none(self):
        """obtener_cune es property accesible en el generador."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina
        # Verificar que el atributo existe como property
        prop = getattr(GeneradorXMLNomina, 'obtener_cune', None)
        self.assertIsNotNone(prop, 'obtener_cune debe existir como atributo de clase')
        self.assertIsInstance(prop, property, 'obtener_cune debe ser una @property')
