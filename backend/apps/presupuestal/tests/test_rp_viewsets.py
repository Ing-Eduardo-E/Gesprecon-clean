"""
Tests para ViewSets de RP (Registros Presupuestales)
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
from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
)

User = get_user_model()


class RPViewSetTest(APITestCase):
    """Tests para RPViewSet"""

    def setUp(self):
        """Preparar datos para los tests"""
        # Crear empresa
        self.empresa = Empresa.objects.create(
            nombre='Empresa Prueba',
            nit='123456789-1',
            tipo='PUBLICA',
            email='empresa@test.com'
        )

        # Crear vigencia
        self.vigencia = VigenciaFiscal.objects.create(
            empresa=self.empresa,
            anio=2025,
            estado='ABIERTA',
            fecha_apertura=timezone.make_aware(timezone.datetime(2025, 1, 1))
        )

        # Crear usuario autenticado
        self.usuario = Usuario = User.objects.create_user(
            email='test@test.com',
            password='test123456',
            empresa=self.empresa
        )

        # Crear beneficiario
        self.beneficiario = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='JURIDICA',
            tipo_identificacion='NIT',
            numero_identificacion='987654321',
            razon_social='Contratista Prueba',
            direccion='Calle 123 #45-67',
            email='contratista@test.com',
            estado='ACTIVO',
            created_by='test@test.com'
        )

        # Crear rubro
        self.rubro = RubroPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia=2025,
            codigo_completo='1.0.1',
            nivel=3,
            tipo='C',
            nombre_cuenta='Rubro Prueba',
            tipo_presupuesto='GASTO',
            presupuesto_inicial=Decimal('10000000.00'),
            presupuesto_actual=Decimal('10000000.00'),
            disponible=Decimal('10000000.00'),
            created_by='test@test.com'
        )

        # Crear CDP certificado
        self.cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia_fiscal=2025,
            valor_total=Decimal('5000000.00'),
            tipo_operacion='C12',
            objeto_gasto='Objeto de prueba',
            dependencia_solicitante='Dependencia Prueba',
            estado='CERTIFICADO',
            created_by=self.usuario
        )

        CDPDetalle.objects.create(
            cdp=self.cdp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('5000000.00')
        )

        # Cliente API
        self.client = APIClient()
        self.client.force_authenticate(user=self.usuario)

    def test_listar_rps(self):
        """Test: Listar todos los RPs"""
        # Crear un RP
        RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-001',
            objeto_contrato='Contrato de prueba',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('4500000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C2',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        # GET request
        response = self.client.get('/api/presupuestal/registros-presupuestales/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_crear_rp(self):
        """Test: Crear un RP nuevo"""
        data = {
            'numero_contrato': 'CONT-2025-NEW',
            'objeto_contrato': 'Nuevo contrato',
            'tipo_contrato': 'CONSULTORIA',
            'modalidad_seleccion': 'CONTRATACION_DIRECTA',
            'valor_contrato': '4500000.00',
            'cdp_ids': [self.cdp.id],
            'beneficiario_id': self.beneficiario.id,
            'tipo_pago': 'C2',
            'fuente_financiacion': 'FF1',
            'fecha_inicio_contrato': timezone.now().date().isoformat(),
            'fecha_fin_contrato': (timezone.now().date() + timedelta(days=30)).isoformat(),
        }

        response = self.client.post(
            '/api/presupuestal/registros-presupuestales/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('numero_rp', response.data)
        self.assertEqual(response.data['estado'], 'BORRADOR')

    def test_obtener_rp_detalle(self):
        """Test: Obtener detalle de un RP"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-DETAIL',
            objeto_contrato='Contrato para detalle',
            tipo_contrato='OBRA_PUBLICA',
            modalidad_seleccion='LICITACION_PUBLICA',
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('4500000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C4',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        response = self.client.get(
            f'/api/presupuestal/registros-presupuestales/{rp.id}/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['numero_contrato'], rp.numero_contrato)
        self.assertEqual(response.data['estado'], 'BORRADOR')

    def test_actualizar_rp(self):
        """Test: Actualizar un RP en BORRADOR"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-UPDATE',
            objeto_contrato='Contrato original',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('1000000.00'),
            valor_contrato=Decimal('900000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C2',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        data = {
            'objeto_contrato': 'Contrato actualizado'
        }

        response = self.client.patch(
            f'/api/presupuestal/registros-presupuestales/{rp.id}/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['objeto_contrato'], 'Contrato actualizado')

    def test_expedir_rp(self):
        """Test: Expedir un RP"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-EXPEDIR',
            objeto_contrato='Contrato para expedir',
            tipo_contrato='OBRA_PUBLICA',
            modalidad_seleccion='LICITACION_PUBLICA',
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('4500000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C4',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        # Crear detalle CDP
        RPDetalleCDP.objects.create(
            rp=rp,
            cdp=self.cdp,
            valor_comprometido=Decimal('5000000.00'),
            valor_disponible_cdp=self.cdp.disponible,
            created_by=self.usuario
        )

        # Crear detalle rubro (requerido por expedir())
        RPDetalleRubro.objects.create(
            rp=rp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('4500000.00'),
            porcentaje=Decimal('100.00'),
            created_by=self.usuario
        )

        response = self.client.post(
            f'/api/presupuestal/registros-presupuestales/{rp.id}/expedir/'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['estado'], 'EXPEDIDO')

    def test_anular_rp(self):
        """Test: Anular un RP"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-ANULAR',
            objeto_contrato='Contrato para anular',
            tipo_contrato='SUMINISTRO',
            modalidad_seleccion='SELECCION_ABREVIADA',
            valor_cdp_total=Decimal('2000000.00'),
            valor_contrato=Decimal('1800000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C5',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        data = {
            'motivo': 'Cambio de requisitos del proyecto'
        }

        response = self.client.delete(
            f'/api/presupuestal/registros-presupuestales/{rp.id}/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_obtener_cdps_disponibles(self):
        """Test: Obtener CDPs disponibles"""
        response = self.client.get(
            f'/api/presupuestal/registros-presupuestales/obtener_cdps_disponibles/?vigencia=2025'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data['count'], 1)

    def test_proximo_numero_rp(self):
        """Test: Obtener próximo número de RP"""
        response = self.client.get(
            f'/api/presupuestal/registros-presupuestales/proximo_numero/?vigencia=2025'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('proximo_numero', response.data)
        self.assertIn('RP-', response.data['proximo_numero'])

    def test_validar_disponibilidad(self):
        """Test: Validar disponibilidad presupuestal"""
        data = {
            'cdp_ids': [self.cdp.id],
            'valor_contrato': '4500000.00'
        }

        response = self.client.post(
            '/api/presupuestal/registros-presupuestales/validar_disponibilidad/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['disponible'])

    def test_estadisticas_rps(self):
        """Test: Obtener estadísticas de RPs"""
        # Crear varios RPs
        for i in range(3):
            RegistroPresupuestal.objects.create(
                empresa=self.empresa,
                numero_contrato=f'CONT-2025-STATS-{i}',
                objeto_contrato=f'Contrato {i}',
                tipo_contrato='CONSULTORIA',
                modalidad_seleccion='CONTRATACION_DIRECTA',
                valor_cdp_total=Decimal('1000000.00'),
                valor_contrato=Decimal('900000.00'),
                beneficiario=self.beneficiario,
                tipo_pago='C2',
                fuente_financiacion='FF1',
                fecha_inicio_contrato=timezone.now().date(),
                fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
                vigencia_fiscal=2025,
                created_by=self.usuario
            )

        response = self.client.get(
            '/api/presupuestal/registros-presupuestales/estadisticas/?vigencia_fiscal=2025'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data['total_rps'], 3)
        self.assertIn('por_estado', response.data)

    def test_filtrar_por_estado(self):
        """Test: Filtrar RPs por estado"""
        RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-FILTER-1',
            objeto_contrato='Contrato 1',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('1000000.00'),
            valor_contrato=Decimal('900000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C2',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            estado='BORRADOR',
            created_by=self.usuario
        )

        response = self.client.get(
            '/api/presupuestal/registros-presupuestales/?estado=BORRADOR'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for rp_data in response.data['results']:
            self.assertEqual(rp_data['estado'], 'BORRADOR')

    def test_buscar_rp_por_numero(self):
        """Test: Buscar RP por número"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-SEARCH',
            objeto_contrato='Contrato para buscar',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('1000000.00'),
            valor_contrato=Decimal('900000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C2',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        response = self.client.get(
            f'/api/presupuestal/registros-presupuestales/?search={rp.numero_contrato}'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(response.data['count'], 0)

    def test_no_autenticado_falla(self):
        """Test: Sin autenticación debe fallar"""
        client = APIClient()

        response = client.get('/api/presupuestal/registros-presupuestales/')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_multitenant_isolation_api(self):
        """Test: API respeta aislamiento multi-tenant"""
        # Crear otra empresa
        otra_empresa = Empresa.objects.create(
            nombre='Otra Empresa',
            nit='987654321-1',
            tipo='PUBLICA',
            email='otra@test.com'
        )

        # Crear usuario de otra empresa
        otro_usuario = User.objects.create_user(
            email='otro@test.com',
            password='test123456',
            empresa=otra_empresa
        )

        # Crear beneficiario en otra empresa
        otro_beneficiario = Beneficiario.objects.create(
            empresa=otra_empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='JURIDICA',
            tipo_identificacion='NIT',
            numero_identificacion='111111111-1',
            razon_social='Contratista Otra',
            direccion='Calle 456 #78-90',
            email='contratista_otra@test.com',
            estado='ACTIVO',
            created_by='otro@test.com'
        )

        # Crear RP en empresa 1
        rp1 = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-EMP1-API',
            objeto_contrato='Contrato empresa 1',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('1000000.00'),
            valor_contrato=Decimal('900000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C2',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        # Crear RP en empresa 2
        rp2 = RegistroPresupuestal.objects.create(
            empresa=otra_empresa,
            numero_rp='RP-EMP2-2025-API',  # Especificar manualmente para evitar colisión
            numero_contrato='CONT-EMP2-API',
            objeto_contrato='Contrato empresa 2',
            tipo_contrato='SUMINISTRO',
            modalidad_seleccion='SELECCION_ABREVIADA',
            valor_cdp_total=Decimal('2000000.00'),
            valor_contrato=Decimal('1800000.00'),
            beneficiario=otro_beneficiario,
            tipo_pago='C5',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=otro_usuario
        )

        # Usuario 1 lista RPs
        response = self.client.get('/api/presupuestal/registros-presupuestales/')
        self.assertIn(rp1.id, [r['id'] for r in response.data['results']])
        self.assertNotIn(rp2.id, [r['id'] for r in response.data['results']])

        # Usuario 2 lista RPs
        client2 = APIClient()
        client2.force_authenticate(user=otro_usuario)
        response2 = client2.get('/api/presupuestal/registros-presupuestales/')
        self.assertNotIn(rp1.id, [r['id'] for r in response2.data['results']])
        self.assertIn(rp2.id, [r['id'] for r in response2.data['results']])
