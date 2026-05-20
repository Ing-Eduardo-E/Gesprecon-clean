"""
Tests unitarios para Nómina Electrónica.

Verifica:
- Cálculo de CUNE
- Generación de XML según Anexo Técnico DIAN
- Catálogos y mapeos DIAN
- Servicio de nómina electrónica
"""

from datetime import date, datetime
from decimal import Decimal
from unittest.mock import Mock, patch

from django.test import TestCase


class TestCalculadorCUNE(TestCase):
    """Tests para el calculador de CUNE."""

    def test_cune_estructura_basica(self):
        """Verifica estructura básica del CUNE."""
        from apps.nomina.infrastructure.dian.calculador_cune import CalculadorCUNE

        calculador = CalculadorCUNE(
            numero_documento='NE0001',
            fecha_generacion=date(2025, 1, 15),
            hora_generacion=datetime(2025, 1, 15, 10, 30, 0),
            devengados=Decimal('2500000.00'),
            deducciones=Decimal('200000.00'),
            total_pagar=Decimal('2300000.00'),
            nit_empleador='900123456',
            documento_empleado='1234567890',
            tipo_documento='102',
            software_pin='12345',
            ambiente='1',
        )

        cune = calculador.calcular()

        # CUNE debe ser un hash SHA-384 (96 caracteres hexadecimales)
        self.assertEqual(len(cune), 96)
        self.assertTrue(all(c in '0123456789abcdef' for c in cune))

    def test_cune_cadena_construccion(self):
        """Verifica construcción correcta de la cadena para CUNE."""
        from apps.nomina.infrastructure.dian.calculador_cune import CalculadorCUNE

        calculador = CalculadorCUNE(
            numero_documento='NE0001',
            fecha_generacion=date(2025, 1, 15),
            hora_generacion=datetime(2025, 1, 15, 10, 30, 0),
            devengados=Decimal('2500000.00'),
            deducciones=Decimal('200000.00'),
            total_pagar=Decimal('2300000.00'),
            nit_empleador='900.123.456-7',  # Con puntos y guiones
            documento_empleado='1234567890',
            tipo_documento='102',
            software_pin='12345',
            ambiente='1',
        )

        cadena = calculador.construir_cadena()

        # Verificar componentes de la cadena
        self.assertIn('NE0001', cadena)
        self.assertIn('2025-01-15', cadena)
        self.assertIn('10:30:00-05:00', cadena)
        self.assertIn('2500000.00', cadena)
        self.assertIn('200000.00', cadena)
        self.assertIn('2300000.00', cadena)
        self.assertIn('900123456', cadena)  # NIT body sin DV
        self.assertIn('1234567890', cadena)
        self.assertIn('102', cadena)
        self.assertIn('12345', cadena)
        self.assertIn('1', cadena)

    def test_cune_mismo_input_mismo_output(self):
        """Verifica que el mismo input produce el mismo CUNE."""
        from apps.nomina.infrastructure.dian.calculador_cune import CalculadorCUNE

        kwargs = {
            'numero_documento': 'NE0001',
            'fecha_generacion': date(2025, 1, 15),
            'hora_generacion': datetime(2025, 1, 15, 10, 30, 0),
            'devengados': Decimal('2500000.00'),
            'deducciones': Decimal('200000.00'),
            'total_pagar': Decimal('2300000.00'),
            'nit_empleador': '900123456',
            'documento_empleado': '1234567890',
            'tipo_documento': '102',
            'software_pin': '12345',
            'ambiente': '1',
        }

        cune1 = CalculadorCUNE(**kwargs).calcular()
        cune2 = CalculadorCUNE(**kwargs).calcular()

        self.assertEqual(cune1, cune2)

    def test_cune_diferente_input_diferente_output(self):
        """Verifica que diferentes inputs producen diferentes CUNEs."""
        from apps.nomina.infrastructure.dian.calculador_cune import CalculadorCUNE

        base_kwargs = {
            'numero_documento': 'NE0001',
            'fecha_generacion': date(2025, 1, 15),
            'hora_generacion': datetime(2025, 1, 15, 10, 30, 0),
            'devengados': Decimal('2500000.00'),
            'deducciones': Decimal('200000.00'),
            'total_pagar': Decimal('2300000.00'),
            'nit_empleador': '900123456',
            'documento_empleado': '1234567890',
            'tipo_documento': '102',
            'software_pin': '12345',
            'ambiente': '1',
        }

        cune1 = CalculadorCUNE(**base_kwargs).calcular()

        # Cambiar un valor
        kwargs2 = base_kwargs.copy()
        kwargs2['numero_documento'] = 'NE0002'
        cune2 = CalculadorCUNE(**kwargs2).calcular()

        self.assertNotEqual(cune1, cune2)


class TestCatalogosDIAN(TestCase):
    """Tests para los catálogos DIAN."""

    def test_tipo_documento_identidad_mapeo(self):
        """Verifica mapeo de tipos de documento."""
        from apps.nomina.infrastructure.dian.catalogos import TipoDocumentoIdentidad

        self.assertEqual(
            TipoDocumentoIdentidad.mapear_desde_beneficiario('CC'),
            '13'
        )
        self.assertEqual(
            TipoDocumentoIdentidad.mapear_desde_beneficiario('CE'),
            '22'
        )
        self.assertEqual(
            TipoDocumentoIdentidad.mapear_desde_beneficiario('PA'),
            '41'
        )
        # Default para tipo desconocido
        self.assertEqual(
            TipoDocumentoIdentidad.mapear_desde_beneficiario('DESCONOCIDO'),
            '13'
        )

    def test_tipo_contrato_mapeo(self):
        """Verifica mapeo de tipos de contrato."""
        from apps.nomina.infrastructure.dian.catalogos import TipoContratoDIAN

        self.assertEqual(
            TipoContratoDIAN.mapear_desde_empleado('termino_indefinido'),
            '1'
        )
        self.assertEqual(
            TipoContratoDIAN.mapear_desde_empleado('termino_fijo'),
            '2'
        )
        self.assertEqual(
            TipoContratoDIAN.mapear_desde_empleado('obra_labor'),
            '3'
        )
        # Default para tipo desconocido
        self.assertEqual(
            TipoContratoDIAN.mapear_desde_empleado('DESCONOCIDO'),
            '1'
        )

    def test_tipo_periodo_nomina_mapeo(self):
        """Verifica mapeo de tipos de periodo."""
        from apps.nomina.infrastructure.dian.catalogos import TipoPeriodoNomina

        self.assertEqual(
            TipoPeriodoNomina.mapear_desde_periodo('mensual'),
            '5'
        )
        self.assertEqual(
            TipoPeriodoNomina.mapear_desde_periodo('primera_quincena'),
            '4'
        )

    def test_calcular_digito_verificacion(self):
        """Verifica cálculo de dígito de verificación del NIT."""
        from apps.nomina.infrastructure.dian.catalogos import CatalogosDIAN

        # NIT de prueba
        dv = CatalogosDIAN.calcular_digito_verificacion('900123456')
        self.assertTrue(dv.isdigit())
        self.assertEqual(len(dv), 1)

        # NIT con puntos y guiones
        dv2 = CatalogosDIAN.calcular_digito_verificacion('900.123.456-7')
        self.assertEqual(dv, dv2)  # Debe ser el mismo

    def test_ambiente_dian_codigos(self):
        """Verifica códigos de ambiente."""
        from apps.nomina.infrastructure.dian.catalogos import AmbienteDIAN

        self.assertEqual(AmbienteDIAN.obtener_codigo('pruebas'), '1')
        self.assertEqual(AmbienteDIAN.obtener_codigo('PRUEBAS'), '1')
        self.assertEqual(AmbienteDIAN.obtener_codigo('produccion'), '2')
        self.assertEqual(AmbienteDIAN.obtener_codigo('PRODUCCION'), '2')
        self.assertEqual(AmbienteDIAN.obtener_codigo('production'), '2')


class TestGeneradorXMLNomina(TestCase):
    """Tests para el generador de XML."""

    def setUp(self):
        """Configura mocks necesarios."""
        # Mock de empresa
        self.empresa = Mock()
        self.empresa.id = 1
        self.empresa.nit = '900123456-8'
        self.empresa.nombre = 'Empresa de Prueba'
        self.empresa.razon_social = 'Empresa de Prueba S.A.S.'
        self.empresa.direccion = 'Calle 123'
        self.empresa.departamento = 'NARINO'
        self.empresa.codigo_dane_municipio = '52001'

        # Mock de beneficiario
        self.beneficiario = Mock()
        self.beneficiario.primer_nombre = 'Juan'
        self.beneficiario.segundo_nombre = 'Carlos'
        self.beneficiario.primer_apellido = 'Pérez'
        self.beneficiario.segundo_apellido = 'García'
        self.beneficiario.nombre_completo = 'Juan Carlos Pérez García'
        self.beneficiario.tipo_identificacion = 'CC'
        self.beneficiario.numero_identificacion = '1234567890'

        # Mock de banco
        self.banco = Mock()
        self.banco.codigo_ach = '007'

        # Mock de empleado
        self.empleado = Mock()
        self.empleado.id = 1
        self.empleado.codigo = 'EMP001'
        self.empleado.beneficiario = self.beneficiario
        self.empleado.tipo_identificacion = 'CC'
        self.empleado.numero_identificacion = '1234567890'
        self.empleado.fecha_ingreso = date(2020, 1, 15)
        self.empleado.fecha_retiro = None
        self.empleado.cargo = 'Desarrollador'
        self.empleado.tipo_contrato = 'termino_indefinido'
        self.empleado.tipo_salario = 'ordinario'
        self.empleado.salario_base = Decimal('3000000')
        self.empleado.es_salario_integral = False
        self.empleado.alto_riesgo_pension = False
        self.empleado.banco = self.banco
        self.empleado.tipo_cuenta = 'Ahorros'
        self.empleado.numero_cuenta = '1234567890'

        # Mock de periodo
        self.periodo = Mock()
        self.periodo.id = 1
        self.periodo.codigo = '2025-01-M'
        self.periodo.anio = 2025
        self.periodo.mes = 1
        self.periodo.tipo_periodo = 'mensual'
        self.periodo.fecha_inicio = date(2025, 1, 1)
        self.periodo.fecha_fin = date(2025, 1, 31)
        self.periodo.fecha_pago = date(2025, 2, 5)

        # Mock de nómina empleado
        self.nomina = Mock()
        self.nomina.id = 1
        self.nomina.empresa = self.empresa
        self.nomina.empleado = self.empleado
        self.nomina.periodo = self.periodo
        self.nomina.dias_trabajados = 30
        self.nomina.salario_base = Decimal('3000000')
        self.nomina.sueldo = Decimal('3000000')
        self.nomina.auxilio_transporte = Decimal('140606')
        self.nomina.auxilio_alimentacion = Decimal('0')
        self.nomina.horas_extras_diurnas = Decimal('0')
        self.nomina.horas_extras_nocturnas = Decimal('0')
        self.nomina.horas_extras_diurnas_festivas = Decimal('0')
        self.nomina.horas_extras_nocturnas_festivas = Decimal('0')
        self.nomina.recargo_nocturno = Decimal('0')
        self.nomina.recargo_nocturno_festivo = Decimal('0')
        self.nomina.recargo_dominical_festivo = Decimal('0')
        self.nomina.bonificaciones = Decimal('0')
        self.nomina.comisiones = Decimal('0')
        self.nomina.viaticos = Decimal('0')
        self.nomina.otros_devengados = Decimal('0')
        self.nomina.incapacidades = Decimal('0')
        self.nomina.licencias_remuneradas = Decimal('0')
        self.nomina.vacaciones = Decimal('0')
        self.nomina.prima_servicios = Decimal('0')
        self.nomina.prima_navidad = Decimal('0')
        self.nomina.prima_tecnica = Decimal('0')
        self.nomina.prima_vacaciones = Decimal('0')
        self.nomina.total_devengados = Decimal('3140606')
        self.nomina.deduccion_salud = Decimal('120000')
        self.nomina.deduccion_pension = Decimal('120000')
        self.nomina.deduccion_fsp_solidaridad = Decimal('0')
        self.nomina.deduccion_fsp_subsistencia = Decimal('0')
        self.nomina.retencion_fuente = Decimal('0')
        self.nomina.aporte_afc = Decimal('0')
        self.nomina.aporte_voluntario_pension = Decimal('0')
        self.nomina.libranzas = Decimal('0')
        self.nomina.prestamos = Decimal('0')
        self.nomina.anticipos = Decimal('0')
        self.nomina.embargos = Decimal('0')
        self.nomina.sindicato = Decimal('0')
        self.nomina.cooperativa = Decimal('0')
        self.nomina.fondo_empleados = Decimal('0')
        self.nomina.otros_descuentos = Decimal('0')
        self.nomina.total_deducciones = Decimal('240000')
        self.nomina.neto_pagar = Decimal('2900606')

        # Mock de configuración
        self.config = Mock()
        self.config.empresa = self.empresa
        self.config.ambiente = 'pruebas'
        self.config.prefijo = 'NE'
        self.config.software_id = 'software-id-test'
        self.config.software_pin = '12345'

    def test_generar_xml_estructura_basica(self):
        """Verifica que el XML generado tiene estructura correcta."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Verificar que es XML válido (lxml usa comillas simples en la declaración)
        self.assertTrue(
            '<?xml version="1.0" encoding="UTF-8"?>' in xml
            or "<?xml version='1.0' encoding='UTF-8'?>" in xml,
            'El XML no contiene declaración XML válida',
        )
        self.assertIn('<NominaIndividual', xml)
        self.assertIn('</NominaIndividual>', xml)

        # Verificar secciones principales
        self.assertIn('<InformacionGeneral', xml)
        self.assertIn('<Empleador', xml)
        self.assertIn('<Trabajador', xml)
        self.assertIn('<Pago', xml)
        self.assertIn('<FechasPagos', xml)
        self.assertIn('<Periodo', xml)
        self.assertIn('<Devengados', xml)
        self.assertIn('<Deducciones', xml)
        self.assertIn('<DevengadosTotal', xml)
        self.assertIn('<DeduccionesTotal', xml)
        self.assertIn('<ComprobanteTotal', xml)

    def test_generar_xml_contiene_cune(self):
        """Verifica que el XML contiene el CUNE."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Verificar que hay un CUNE (96 caracteres hex)
        self.assertIn('CUNE=', xml)
        self.assertIn('EncripCUNE="CUNE-SHA384"', xml)

    def test_generar_xml_datos_empleador(self):
        """Verifica datos del empleador en el XML."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Verificar datos del empleador
        self.assertIn('NIT="900123456"', xml)
        self.assertIn('DV="8"', xml)
        self.assertIn('RazonSocial="Empresa de Prueba S.A.S."', xml)
        self.assertIn('Pais="CO"', xml)
        self.assertIn('DepartamentoEstado="52"', xml)
        self.assertIn('MunicipioCiudad="52001"', xml)

    def test_generar_xml_datos_trabajador(self):
        """Verifica datos del trabajador en el XML."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Verificar datos del trabajador
        self.assertIn('TipoDocumento="13"', xml)  # CC
        self.assertIn('NumeroDocumento="1234567890"', xml)
        self.assertIn('PrimerNombre="Juan"', xml)
        self.assertIn('PrimerApellido="Pérez"', xml)

    def test_generar_xml_devengados(self):
        """Verifica sección de devengados en el XML."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Verificar devengados
        self.assertIn('<Basico', xml)
        self.assertIn('DiasTrabajados="30"', xml)
        self.assertIn('SueldoTrabajado="3000000.00"', xml)
        self.assertIn('<Transporte', xml)
        self.assertIn('AuxilioTransporte="140606.00"', xml)

    def test_generar_xml_deducciones(self):
        """Verifica sección de deducciones en el XML."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Verificar deducciones
        self.assertIn('<Salud', xml)
        self.assertIn('Porcentaje="4.00"', xml)
        self.assertIn('Deduccion="120000.00"', xml)
        self.assertIn('<FondoPension', xml)

    def test_generar_xml_totales(self):
        """Verifica totales en el XML."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Verificar totales
        self.assertIn('<DevengadosTotal>3140606.00</DevengadosTotal>', xml)
        self.assertIn('<DeduccionesTotal>240000.00</DeduccionesTotal>', xml)
        self.assertIn('<ComprobanteTotal>2900606.00</ComprobanteTotal>', xml)

    def test_parsear_nit_con_dv(self):
        """Verifica que _parsear_nit extrae NIT y DV correctamente."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        # NIT con guión y DV
        nit_body, dv = generador._parsear_nit('814002965-4')
        self.assertEqual(nit_body, '814002965')
        self.assertEqual(dv, '4')

        # NIT sin guión
        nit_body2, dv2 = generador._parsear_nit('900123456')
        self.assertEqual(nit_body2, '900123456')
        self.assertTrue(dv2.isdigit())

    def test_ubicacion_desde_codigo_dane_municipio(self):
        """Verifica que departamento y municipio se derivan de codigo_dane_municipio."""
        from apps.nomina.infrastructure.dian.generador_xml import GeneradorXMLNomina

        # Configurar empresa con código DANE de Albán (52019)
        self.empresa.codigo_dane_municipio = '52019'
        self.empresa.departamento = 'NARINO'

        generador = GeneradorXMLNomina(
            nomina_empleado=self.nomina,
            config=self.config,
            numero_documento=1,
            prefijo='NE',
        )

        xml = generador.generar()

        # Departamento se deriva de los primeros 2 dígitos del código DANE
        self.assertIn('DepartamentoEstado="52"', xml)
        # Municipio es el código DANE completo
        self.assertIn('MunicipioCiudad="52019"', xml)


class TestClienteDIAN(TestCase):
    """Tests para el cliente DIAN."""

    def test_urls_configuradas(self):
        """Verifica que las URLs están configuradas correctamente."""
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN

        cliente_pruebas = ClienteDIAN(ambiente='pruebas')
        self.assertIn('vpfe-hab.dian.gov.co', cliente_pruebas.base_url)

        cliente_produccion = ClienteDIAN(ambiente='produccion')
        self.assertIn('vpfe.dian.gov.co', cliente_produccion.base_url)

    def test_ambiente_invalido(self):
        """Verifica que ambiente inválido lanza error."""
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN

        with self.assertRaises(ValueError):
            ClienteDIAN(ambiente='invalido')

    @patch('apps.nomina.infrastructure.dian.cliente_dian.requests.Session')
    def test_enviar_documento_timeout(self, mock_session):
        """Verifica manejo de timeout."""
        import requests
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN

        mock_session.return_value.post.side_effect = requests.exceptions.Timeout()

        cliente = ClienteDIAN(ambiente='pruebas')
        respuesta = cliente.enviar_documento(
            xml_firmado='<xml>test</xml>',
            nombre_archivo='test.xml',
            software_id='test-id',
        )

        self.assertFalse(respuesta.exitoso)
        self.assertEqual(respuesta.codigo, 'TIMEOUT')

    @patch('apps.nomina.infrastructure.dian.cliente_dian.requests.Session')
    def test_enviar_documento_connection_error(self, mock_session):
        """Verifica manejo de error de conexión."""
        import requests
        from apps.nomina.infrastructure.dian.cliente_dian import ClienteDIAN

        mock_session.return_value.post.side_effect = requests.exceptions.ConnectionError()

        cliente = ClienteDIAN(ambiente='pruebas', reintentos=1)
        respuesta = cliente.enviar_documento(
            xml_firmado='<xml>test</xml>',
            nombre_archivo='test.xml',
            software_id='test-id',
        )

        self.assertFalse(respuesta.exitoso)
        self.assertEqual(respuesta.codigo, 'CONNECTION_ERROR')


class TestValidadorRespuestaDIAN(TestCase):
    """Tests para el validador de respuestas DIAN."""

    def test_es_exitoso(self):
        """Verifica identificación de respuestas exitosas."""
        from apps.nomina.infrastructure.dian.cliente_dian import (
            RespuestaDIAN,
            ValidadorRespuestaDIAN,
        )

        respuesta_ok = RespuestaDIAN(
            exitoso=True,
            codigo='00',
            mensaje='OK',
        )
        self.assertTrue(ValidadorRespuestaDIAN.es_exitoso(respuesta_ok))

        respuesta_error = RespuestaDIAN(
            exitoso=False,
            codigo='01',
            mensaje='Error',
        )
        self.assertFalse(ValidadorRespuestaDIAN.es_exitoso(respuesta_error))

    def test_esta_procesando(self):
        """Verifica identificación de procesamiento en curso."""
        from apps.nomina.infrastructure.dian.cliente_dian import (
            RespuestaDIAN,
            ValidadorRespuestaDIAN,
        )

        respuesta_procesando = RespuestaDIAN(
            exitoso=False,
            codigo='99',
            mensaje='En procesamiento',
        )
        self.assertTrue(ValidadorRespuestaDIAN.esta_procesando(respuesta_procesando))

    def test_requiere_reenvio(self):
        """Verifica identificación de necesidad de reenvío."""
        from apps.nomina.infrastructure.dian.cliente_dian import (
            RespuestaDIAN,
            ValidadorRespuestaDIAN,
        )

        respuesta_timeout = RespuestaDIAN(
            exitoso=False,
            codigo='TIMEOUT',
            mensaje='Timeout',
        )
        self.assertTrue(ValidadorRespuestaDIAN.requiere_reenvio(respuesta_timeout))

        respuesta_rechazada = RespuestaDIAN(
            exitoso=False,
            codigo='01',
            mensaje='Documento inválido',
        )
        self.assertFalse(ValidadorRespuestaDIAN.requiere_reenvio(respuesta_rechazada))
