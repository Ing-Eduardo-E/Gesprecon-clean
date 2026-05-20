"""
Tests para importación de Obligaciones Presupuestales desde Excel
"""

from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase
from rest_framework import status
from django.utils import timezone
from datetime import timedelta

from apps.comun.models import Empresa, VigenciaFiscal
from apps.beneficiarios.models import Beneficiario
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal, CDPDetalle
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, RPDetalleCDP
from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import CronogramaPago
from apps.presupuestal.infrastructure.models.op import ObligacionPresupuestal

User = get_user_model()


class PlantillaOPsDownloadTest(APITestCase):
    """
    Tests para verificar que la plantilla de OPs incluye datos de RPs y cuotas
    """

    def setUp(self):
        """Preparar datos para los tests"""
        # Crear empresa
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test Plantilla OPs',
            nit='111222333-1',
            tipo='PUBLICA',
            email='test_plantilla@test.com'
        )

        # Crear vigencia
        self.vigencia = VigenciaFiscal.objects.create(
            empresa=self.empresa,
            anio=2026,
            estado='ABIERTA',
            fecha_apertura=timezone.make_aware(timezone.datetime(2026, 1, 1))
        )

        # Crear usuario autenticado
        self.usuario = User.objects.create_user(
            email='plantilla_test@test.com',
            password='test123456',
            empresa=self.empresa
        )

        # Crear beneficiario
        self.beneficiario = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='NATURAL',
            tipo_identificacion='CC',
            numero_identificacion='1081594227',
            primer_nombre='Juan',
            primer_apellido='Perez',
            direccion='Calle 123 #45-67 Barrio Centro',  # Al menos 10 caracteres
            email='juan@test.com',
            estado='ACTIVO',
            created_by='test@test.com'
        )

        # Crear rubro
        self.rubro = RubroPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia=2026,
            codigo_completo='2.1.1.01',
            nivel=4,
            tipo='C',
            nombre_cuenta='Gastos de Personal',
            tipo_presupuesto='GASTO',
            presupuesto_inicial=Decimal('100000000.00'),
            presupuesto_actual=Decimal('100000000.00'),
            disponible=Decimal('100000000.00'),
            created_by='test@test.com'
        )

        # Crear CDP certificado
        self.cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia_fiscal=2026,
            valor_total=Decimal('50000000.00'),
            tipo_operacion='C1',
            objeto_gasto='CDP para prueba de plantilla OPs',
            dependencia_solicitante='Gerencia',
            estado='CERTIFICADO',
            created_by=self.usuario
        )

        CDPDetalle.objects.create(
            cdp=self.cdp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('50000000.00')
        )

        # Crear RP expedido con cronograma
        self.rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2026-001',
            objeto_contrato='Contrato de prueba para plantilla OPs',
            tipo_contrato='PRESTACION_SERVICIOS',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('24000000.00'),
            valor_contrato=Decimal('24000000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C1',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=365),
            vigencia_fiscal=2026,
            estado='EXPEDIDO',  # ¡Importante! Estado EXPEDIDO
            fecha_expedicion=timezone.now().date(),
            tiene_cronograma=True,
            created_by=self.usuario
        )

        # Crear detalle CDP para el RP
        RPDetalleCDP.objects.create(
            rp=self.rp,
            cdp=self.cdp,
            valor_comprometido=Decimal('24000000.00'),
            valor_disponible_cdp=self.cdp.disponible,
            created_by=self.usuario
        )

        # Crear cuotas del cronograma (12 meses)
        for i in range(1, 13):
            CronogramaPago.objects.create(
                rp=self.rp,
                numero_cuota=i,
                valor_cuota=Decimal('2000000.00'),
                porcentaje_cuota=Decimal('8.33'),
                descripcion=f'Cuota {i}/12 servicios profesionales',
                fecha_pago_programada=timezone.now().date() + timedelta(days=30 * i),
                estado='PENDIENTE',
                created_by=self.usuario
            )

        # Crear segundo RP para más datos
        self.rp2 = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2026-002',
            objeto_contrato='Segundo contrato de prueba',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='MINIMA_CUANTIA',
            valor_cdp_total=Decimal('10000000.00'),
            valor_contrato=Decimal('10000000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C2',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=90),
            vigencia_fiscal=2026,
            estado='EXPEDIDO',
            fecha_expedicion=timezone.now().date(),
            tiene_cronograma=True,
            created_by=self.usuario
        )

        # Crear 3 cuotas para segundo RP
        for i in range(1, 4):
            CronogramaPago.objects.create(
                rp=self.rp2,
                numero_cuota=i,
                valor_cuota=Decimal('3333333.33'),
                porcentaje_cuota=Decimal('33.33'),
                descripcion=f'Cuota {i}/3 consultoría',
                fecha_pago_programada=timezone.now().date() + timedelta(days=30 * i),
                estado='PENDIENTE',
                created_by=self.usuario
            )

        # Cliente API
        self.client = APIClient()
        self.client.force_authenticate(user=self.usuario)

    def test_rps_disponibles_existen(self):
        """Test: Verificar que hay RPs expedidos y activos en la base de datos"""
        from apps.presupuestal.infrastructure.models.rp.rp_model import EstadoRP
        
        rps = RegistroPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=2026,
            estado=EstadoRP.EXPEDIDO,
            activo=True
        )
        
        self.assertEqual(rps.count(), 2, "Debe haber 2 RPs expedidos y activos")
        
        for rp in rps:
            print(f"RP: {rp.numero_rp}, Beneficiario: {rp.beneficiario.nombre_completo if rp.beneficiario else 'N/A'}")
            print(f"   Valor: {rp.valor_contrato}, Saldo: {rp.saldo_disponible}")
            print(f"   Tiene cronograma: {rp.tiene_cronograma}")

    def test_cuotas_programadas_existen(self):
        """Test: Verificar que hay cuotas de cronograma disponibles"""
        from apps.presupuestal.infrastructure.models.rp.rp_model import EstadoRP
        
        cuotas = CronogramaPago.objects.filter(
            rp__empresa=self.empresa,
            rp__vigencia_fiscal=2026,
            rp__estado=EstadoRP.EXPEDIDO,
            rp__activo=True
        )
        
        self.assertEqual(cuotas.count(), 15, "Debe haber 15 cuotas (12 + 3)")
        
        for cuota in cuotas[:5]:  # Mostrar solo las primeras 5
            print(f"Cuota ID: {cuota.id}, RP: {cuota.rp.numero_rp}, Número: {cuota.numero_cuota}")
            print(f"   Valor: {cuota.valor_cuota}, Fecha: {cuota.fecha_pago_programada}")
            print(f"   Ya tiene OP: {cuota.obligacion is not None}")

    def test_descargar_plantilla_con_datos(self):
        """Test: Descargar plantilla y verificar que contiene datos"""
        response = self.client.get(
            '/api/presupuestal/obligaciones-presupuestales/descargar_plantilla/?vigencia_fiscal=2026'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
        # Verificar que el archivo tiene contenido
        self.assertGreater(len(response.content), 1000, "El archivo Excel debe tener contenido significativo")
        
        # Opcional: Guardar para inspección manual
        # with open('plantilla_ops_test.xlsx', 'wb') as f:
        #     f.write(response.content)
        
        print(f"Plantilla descargada: {len(response.content)} bytes")

    def test_plantilla_contiene_rps(self):
        """Test: Verificar que la plantilla contiene los RPs en la hoja correspondiente"""
        import openpyxl
        from io import BytesIO
        
        response = self.client.get(
            '/api/presupuestal/obligaciones-presupuestales/descargar_plantilla/?vigencia_fiscal=2026'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Cargar el Excel
        wb = openpyxl.load_workbook(BytesIO(response.content))
        
        # Verificar hojas
        self.assertIn('RPs_Disponibles', wb.sheetnames, "Debe existir hoja RPs_Disponibles")
        self.assertIn('Cuotas_Cronograma', wb.sheetnames, "Debe existir hoja Cuotas_Cronograma")
        self.assertIn('Importar_OPs', wb.sheetnames, "Debe existir hoja Importar_OPs")
        
        # Verificar datos en RPs_Disponibles
        ws_rps = wb['RPs_Disponibles']
        
        # Fila 1 son encabezados, datos desde fila 2
        rp_numeros = [ws_rps.cell(row=i, column=1).value for i in range(2, ws_rps.max_row + 1)]
        rp_numeros = [n for n in rp_numeros if n]  # Filtrar vacíos
        
        self.assertGreater(len(rp_numeros), 0, "La hoja RPs_Disponibles debe tener datos de RPs")
        print(f"RPs encontrados en plantilla: {rp_numeros}")
        
        # Verificar que incluye los RPs creados
        self.assertIn(self.rp.numero_rp, rp_numeros)
        self.assertIn(self.rp2.numero_rp, rp_numeros)

    def test_plantilla_contiene_cuotas(self):
        """Test: Verificar que la plantilla contiene las cuotas en la hoja correspondiente"""
        import openpyxl
        from io import BytesIO
        
        response = self.client.get(
            '/api/presupuestal/obligaciones-presupuestales/descargar_plantilla/?vigencia_fiscal=2026'
        )
        
        wb = openpyxl.load_workbook(BytesIO(response.content))
        ws_cuotas = wb['Cuotas_Cronograma']
        
        # Contar cuotas (desde fila 2)
        cuota_ids = [ws_cuotas.cell(row=i, column=1).value for i in range(2, ws_cuotas.max_row + 1)]
        cuota_ids = [c for c in cuota_ids if c]  # Filtrar vacíos
        
        self.assertGreater(len(cuota_ids), 0, "La hoja Cuotas_Programadas debe tener datos")
        print(f"Cuotas encontradas en plantilla: {len(cuota_ids)}")

    def test_plantilla_rps_contiene_campos_completos(self):
        """Test: Verificar que los RPs tienen todos los campos esperados"""
        import openpyxl
        from io import BytesIO
        
        response = self.client.get(
            '/api/presupuestal/obligaciones-presupuestales/descargar_plantilla/?vigencia_fiscal=2026'
        )
        
        wb = openpyxl.load_workbook(BytesIO(response.content))
        ws_rps = wb['RPs_Disponibles']
        
        # Leer encabezados
        encabezados = [ws_rps.cell(row=1, column=col).value for col in range(1, 20)]
        encabezados = [e for e in encabezados if e]
        print(f"Encabezados RPs: {encabezados}")
        
        # Verificar encabezados esperados
        expected_headers = ['rp_numero', 'beneficiario', 'nit', 'objeto', 'valor_contrato']
        for header in expected_headers:
            self.assertIn(header, encabezados, f"Falta encabezado: {header}")
        
        # Verificar que la fila 2 tiene datos
        fila2 = [ws_rps.cell(row=2, column=col).value for col in range(1, len(encabezados) + 1)]
        print(f"Primera fila de datos: {fila2}")
        
        self.assertIsNotNone(fila2[0], "El rp_numero no debe ser vacío")


class ImportarOPsFromExcelTest(APITestCase):
    """Tests para la importación de OPs desde Excel"""
    
    def setUp(self):
        """Preparar datos para los tests de importación"""
        # Reutilizar la configuración del test anterior
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test Import OPs',
            nit='444555666-1',
            tipo='PUBLICA',
            email='test_import@test.com'
        )
        
        self.vigencia = VigenciaFiscal.objects.create(
            empresa=self.empresa,
            anio=2026,
            estado='ABIERTA',
            fecha_apertura=timezone.make_aware(timezone.datetime(2026, 1, 1))
        )
        
        self.usuario = User.objects.create_user(
            email='import_test@test.com',
            password='test123456',
            empresa=self.empresa
        )
        
        self.beneficiario = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='NATURAL',
            tipo_identificacion='CC',
            numero_identificacion='9998887776',
            primer_nombre='Maria',
            primer_apellido='Lopez',
            direccion='Carrera 456 #78-90 Barrio Norte',  # Al menos 10 caracteres
            email='maria@test.com',
            estado='ACTIVO',
            created_by='test@test.com'
        )
        
        self.rubro = RubroPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia=2026,
            codigo_completo='2.1.2.01',
            nivel=4,
            tipo='C',
            nombre_cuenta='Servicios Personales',
            tipo_presupuesto='GASTO',
            presupuesto_inicial=Decimal('50000000.00'),
            presupuesto_actual=Decimal('50000000.00'),
            disponible=Decimal('50000000.00'),
            created_by='test@test.com'
        )
        
        self.cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia_fiscal=2026,
            valor_total=Decimal('20000000.00'),
            tipo_operacion='C1',
            objeto_gasto='CDP para importación',
            dependencia_solicitante='Secretaría',
            estado='CERTIFICADO',
            created_by=self.usuario
        )
        
        CDPDetalle.objects.create(
            cdp=self.cdp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('20000000.00')
        )
        
        self.rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='IMPORT-2026-001',
            objeto_contrato='Contrato para prueba de importación',
            tipo_contrato='PRESTACION_SERVICIOS',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('12000000.00'),
            valor_contrato=Decimal('12000000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C1',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=180),
            vigencia_fiscal=2026,
            estado='EXPEDIDO',
            fecha_expedicion=timezone.now().date(),
            tiene_cronograma=True,
            created_by=self.usuario
        )
        
        RPDetalleCDP.objects.create(
            rp=self.rp,
            cdp=self.cdp,
            valor_comprometido=Decimal('12000000.00'),
            valor_disponible_cdp=self.cdp.disponible,
            created_by=self.usuario
        )
        
        # Crear cuotas
        for i in range(1, 7):
            CronogramaPago.objects.create(
                rp=self.rp,
                numero_cuota=i,
                valor_cuota=Decimal('2000000.00'),
                porcentaje_cuota=Decimal('16.67'),
                descripcion=f'Cuota {i}/6',
                fecha_pago_programada=timezone.now().date() + timedelta(days=30 * i),
                estado='PENDIENTE',
                created_by=self.usuario
            )
        
        self.client = APIClient()
        self.client.force_authenticate(user=self.usuario)

    def test_importar_op_basica(self):
        """Test: Importar una OP básica desde Excel"""
        import openpyxl
        from io import BytesIO
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        # Crear Excel con datos
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Importar_OPs"
        
        # Encabezados
        headers = ['rp_numero', 'cuota_id', 'objeto_obligacion', 'valor_total', 
                   'documento_tipo', 'documento_numero', 'documento_fecha',
                   'estado', 'fecha_causacion', 'fecha_pago', 'observaciones']
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        
        # Datos de prueba
        ws.cell(row=2, column=1, value=self.rp.numero_rp)  # rp_numero
        ws.cell(row=2, column=2, value='')  # cuota_id (vacío)
        ws.cell(row=2, column=3, value='Pago servicios mes 1')  # objeto
        ws.cell(row=2, column=4, value=2000000)  # valor
        ws.cell(row=2, column=5, value='CUENTA_COBRO')  # doc tipo
        ws.cell(row=2, column=6, value='CC-001')  # doc numero
        ws.cell(row=2, column=7, value='2026-01-15')  # doc fecha
        ws.cell(row=2, column=8, value='')  # estado (default)
        ws.cell(row=2, column=9, value='')  # fecha causacion
        ws.cell(row=2, column=10, value='')  # fecha pago
        ws.cell(row=2, column=11, value='Prueba importación')  # observaciones
        
        # Guardar a BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Crear archivo con nombre para que pase la validación de extensión
        archivo = SimpleUploadedFile(
            'import_ops.xlsx',
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
        # Enviar al endpoint
        response = self.client.post(
            '/api/presupuestal/obligaciones-presupuestales/importar_excel/',
            {'file': archivo, 'vigencia_fiscal': 2026},
            format='multipart'
        )
        
        print(f"Response: {response.status_code}")
        print(f"Data: {response.data}")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['importados'], 1)
        self.assertEqual(len(response.data['ops_creadas']), 1)
