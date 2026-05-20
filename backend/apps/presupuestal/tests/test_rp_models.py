"""
Tests unitarios para modelos RP (Registros Presupuestales)
Decreto 111 de 1996 - Artículos 76-80
"""

from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

from apps.comun.models import Empresa, VigenciaFiscal
from apps.autenticacion.models import Usuario
from apps.beneficiarios.models import Beneficiario
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal, CDPDetalle
from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
    CronogramaPago,
)


class RegistroPresupuestalModelTest(TestCase):
    """Tests para el modelo RegistroPresupuestal"""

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
            fecha_apertura=timezone.now()
        )

        # Crear usuario
        self.usuario = Usuario.objects.create_user(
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

        # Crear rubro presupuestal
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

        # Crear CDP
        self.cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia_fiscal=2025,
            valor_total=Decimal('5000000.00'),
            tipo_operacion='C12',
            objeto_gasto='Objeto de prueba',
            dependencia_solicitante='Dependencia Prueba',
            created_by=self.usuario
        )

        # Crear detalle del CDP
        CDPDetalle.objects.create(
            cdp=self.cdp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('5000000.00')
        )

        # Certificar el CDP
        self.cdp.estado = 'CERTIFICADO'
        self.cdp.fecha_expedicion = timezone.now().date()
        self.cdp.save()

    def test_crear_rp_basico(self):
        """Test: Crear un RP básico"""
        rp = RegistroPresupuestal.objects.create(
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

        self.assertIsNotNone(rp.id)
        self.assertIn('RP-', rp.numero_rp)
        self.assertEqual(rp.estado, 'BORRADOR')
        self.assertEqual(rp.valor_diferencia, Decimal('500000.00'))
        self.assertTrue(rp.puede_editarse)

    def test_generar_numero_rp_automatico(self):
        """Test: Generación automática de número de RP"""
        rp1 = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-001',
            objeto_contrato='Contrato 1',
            tipo_contrato='OBRA_PUBLICA',
            modalidad_seleccion='LICITACION_PUBLICA',
            valor_cdp_total=Decimal('1000000.00'),
            valor_contrato=Decimal('900000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C4',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        rp2 = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-002',
            objeto_contrato='Contrato 2',
            tipo_contrato='SUMINISTRO',
            modalidad_seleccion='SELECCION_ABREVIADA',
            valor_cdp_total=Decimal('1000000.00'),
            valor_contrato=Decimal('900000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C5',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        # Los números deben ser diferentes y secuenciales
        self.assertNotEqual(rp1.numero_rp, rp2.numero_rp)
        self.assertEqual(rp1.numero_rp, 'RP-2025-0001')
        self.assertEqual(rp2.numero_rp, 'RP-2025-0002')

    def test_calcular_diferencia_cdp_contrato(self):
        """Test: Cálculo automático de diferencia CDP - Contrato"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-003',
            objeto_contrato='Contrato con diferencia',
            tipo_contrato='PRESTACION_SERVICIOS',
            modalidad_seleccion='MINIMA_CUANTIA',
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('4200000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C1',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=self.usuario
        )

        # La diferencia debe calcularse automáticamente
        self.assertEqual(rp.valor_diferencia, Decimal('800000.00'))

    def test_expedir_rp(self):
        """Test: Expedir un RP"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-004',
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

        # Crear detalle de rubro (requerido por expedir())
        RPDetalleRubro.objects.create(
            rp=rp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('4500000.00'),
            porcentaje=Decimal('100.00'),
            created_by=self.usuario
        )

        # Expedir debe cambiar estado
        rp.expedir(self.usuario)
        rp.refresh_from_db()

        self.assertEqual(rp.estado, 'EXPEDIDO')
        self.assertIsNotNone(rp.fecha_expedicion)

    def test_expedir_sin_cdps_falla(self):
        """Test: Expedir sin CDPs debe fallar"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-005',
            objeto_contrato='Contrato sin CDPs',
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

        with self.assertRaises(Exception):
            rp.expedir(self.usuario)

    def test_anular_rp(self):
        """Test: Anular un RP"""
        rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-006',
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

        motivo = 'Contrato cancelado por cambio de requisitos'
        rp.anular(self.usuario, motivo)
        rp.refresh_from_db()

        self.assertEqual(rp.estado, 'ANULADO')
        self.assertEqual(rp.motivo_anulacion, motivo)
        self.assertIsNotNone(rp.fecha_anulacion)
        self.assertFalse(rp.activo)

    def test_validar_valor_contrato_negativo(self):
        """Test: No se puede crear RP con valor negativo"""
        with self.assertRaises(ValidationError):
            rp = RegistroPresupuestal(
                empresa=self.empresa,
                numero_contrato='CONT-2025-007',
                objeto_contrato='Contrato con valor negativo',
                tipo_contrato='CONSULTORIA',
                modalidad_seleccion='CONTRATACION_DIRECTA',
                valor_cdp_total=Decimal('1000000.00'),
                valor_contrato=Decimal('-100000.00'),  # NEGATIVO
                beneficiario=self.beneficiario,
                tipo_pago='C2',
                fuente_financiacion='FF1',
                fecha_inicio_contrato=timezone.now().date(),
                fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
                vigencia_fiscal=2025,
                created_by=self.usuario
            )
            rp.clean()
            rp.save()

    def test_validar_fechas_inicio_fin(self):
        """Test: Validar que fecha fin > fecha inicio"""
        with self.assertRaises(ValidationError):
            rp = RegistroPresupuestal(
                empresa=self.empresa,
                numero_contrato='CONT-2025-008',
                objeto_contrato='Contrato con fechas inválidas',
                tipo_contrato='OBRA_PUBLICA',
                modalidad_seleccion='LICITACION_PUBLICA',
                valor_cdp_total=Decimal('3000000.00'),
                valor_contrato=Decimal('2800000.00'),
                beneficiario=self.beneficiario,
                tipo_pago='C4',
                fuente_financiacion='FF1',
                fecha_inicio_contrato=timezone.now().date() + timedelta(days=30),
                fecha_fin_contrato=timezone.now().date(),  # ANTES que inicio
                vigencia_fiscal=2025,
                created_by=self.usuario
            )
            rp.clean()
            rp.save()

    def test_multitenant_isolation(self):
        """Test: Aislamiento multi-tenant"""
        # Crear otra empresa
        otra_empresa = Empresa.objects.create(
            nombre='Otra Empresa',
            nit='987654321-1',
            tipo='PUBLICA',
            email='otra@test.com'
        )

        # Crear usuario de otra empresa
        otro_usuario = Usuario.objects.create_user(
            email='otro@test.com',
            password='test123456',
            empresa=otra_empresa
        )

        # Crear RP en empresa 1
        rp1 = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-EMP1-001',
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

        # Verificar que es empresa 1
        self.assertEqual(rp1.empresa, self.empresa)

        # Crear RP en empresa 2
        beneficiario2 = Beneficiario.objects.create(
            empresa=otra_empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='JURIDICA',
            tipo_identificacion='NIT',
            numero_identificacion='111111111-1',
            razon_social='Contratista 2',
            direccion='Calle 456 #78-90',
            email='contratista2@test.com',
            estado='ACTIVO',
            created_by='test@test.com'
        )

        rp2 = RegistroPresupuestal.objects.create(
            empresa=otra_empresa,
            numero_rp='RP-EMP2-2025-0001',  # Especificar manualmente para evitar colisión
            numero_contrato='CONT-EMP2-001',
            objeto_contrato='Contrato empresa 2',
            tipo_contrato='SUMINISTRO',
            modalidad_seleccion='SELECCION_ABREVIADA',
            valor_cdp_total=Decimal('2000000.00'),
            valor_contrato=Decimal('1800000.00'),
            beneficiario=beneficiario2,
            tipo_pago='C5',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=30),
            vigencia_fiscal=2025,
            created_by=otro_usuario
        )

        # Verificar que son empresas diferentes
        self.assertNotEqual(rp1.empresa, rp2.empresa)

        # Verificar que cada empresa solo ve sus RPs
        rps_empresa1 = RegistroPresupuestal.objects.filter(empresa=self.empresa)
        rps_empresa2 = RegistroPresupuestal.objects.filter(empresa=otra_empresa)

        self.assertIn(rp1, rps_empresa1)
        self.assertNotIn(rp2, rps_empresa1)
        self.assertIn(rp2, rps_empresa2)
        self.assertNotIn(rp1, rps_empresa2)


class RPDetailModelsTest(TestCase):
    """Tests para modelos de detalles RP"""

    def setUp(self):
        """Preparar datos"""
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='123456789-1',
            tipo='PUBLICA',
            email='empresa@test.com'
        )

        self.usuario = Usuario.objects.create_user(
            email='test@test.com',
            password='test123456',
            empresa=self.empresa
        )

        self.beneficiario = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='JURIDICA',
            tipo_identificacion='NIT',
            numero_identificacion='987654321-1',
            razon_social='Contratista',
            direccion='Calle 123 #45-67',
            email='contratista@test.com',
            estado='ACTIVO',
            created_by='test@test.com'
        )

        self.rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-001',
            objeto_contrato='Contrato de prueba',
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

        self.rubro = RubroPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia=2025,
            codigo_completo='1.0.1',
            nivel=3,
            tipo='C',
            nombre_cuenta='Rubro Test',
            tipo_presupuesto='GASTO',
            presupuesto_inicial=Decimal('5000000.00'),
            presupuesto_actual=Decimal('5000000.00'),
            disponible=Decimal('5000000.00'),
            created_by='test@test.com'
        )

    def test_crear_rp_detalle_cdp(self):
        """Test: Crear detalle CDP en RP"""
        cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia_fiscal=2025,
            valor_total=Decimal('1000000.00'),
            tipo_operacion='C12',
            objeto_gasto='Objeto prueba',
            dependencia_solicitante='Dependencia',
            created_by=self.usuario
        )

        detalle = RPDetalleCDP.objects.create(
            rp=self.rp,
            cdp=cdp,
            valor_comprometido=Decimal('1000000.00'),
            valor_disponible_cdp=cdp.disponible,
            created_by=self.usuario
        )

        self.assertIsNotNone(detalle.id)
        self.assertEqual(detalle.rp, self.rp)
        self.assertEqual(detalle.cdp, cdp)

    def test_crear_rp_detalle_rubro(self):
        """Test: Crear detalle rubro en RP"""
        detalle = RPDetalleRubro.objects.create(
            rp=self.rp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('900000.00'),
            porcentaje=Decimal('100.00'),
            created_by=self.usuario
        )

        self.assertIsNotNone(detalle.id)
        self.assertEqual(detalle.rp, self.rp)
        self.assertEqual(detalle.rubro_presupuestal, self.rubro)
        self.assertEqual(detalle.valor, Decimal('900000.00'))


class CronogramaPagoTest(TestCase):
    """Tests para el modelo CronogramaPago"""

    def setUp(self):
        """Preparar datos"""
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='123456789-1',
            tipo='PUBLICA',
            email='empresa@test.com'
        )

        self.usuario = Usuario.objects.create_user(
            email='test@test.com',
            password='test123456',
            empresa=self.empresa
        )

        self.beneficiario = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='JURIDICA',
            tipo_identificacion='NIT',
            numero_identificacion='987654321-1',
            razon_social='Contratista',
            direccion='Calle 123 #45-67',
            email='contratista@test.com',
            estado='ACTIVO',
            created_by='test@test.com'
        )

        self.rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-001',
            objeto_contrato='Contrato',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('1200000.00'),
            valor_contrato=Decimal('1200000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C2',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=360),
            vigencia_fiscal=2025,
            tiene_cronograma=True,
            created_by=self.usuario
        )

    def test_crear_cronograma_pago(self):
        """Test: Crear cuota de cronograma"""
        cuota = CronogramaPago.objects.create(
            rp=self.rp,
            numero_cuota=1,
            valor_cuota=Decimal('300000.00'),
            porcentaje_cuota=Decimal('25.00'),
            descripcion='Adelanto 25%',
            fecha_pago_programada=timezone.now().date() + timedelta(days=30),
            created_by=self.usuario
        )

        self.assertIsNotNone(cuota.id)
        self.assertEqual(cuota.numero_cuota, 1)
        self.assertEqual(cuota.estado, 'PENDIENTE')  # Estado actual por defecto del modelo

    def test_marcar_cronograma_pagado(self):
        """Test: Marcar cuota como pagada"""
        cuota = CronogramaPago.objects.create(
            rp=self.rp,
            numero_cuota=1,
            valor_cuota=Decimal('300000.00'),
            porcentaje_cuota=Decimal('25.00'),
            fecha_pago_programada=timezone.now().date(),
            created_by=self.usuario
        )

        cuota.marcar_pagada()
        cuota.refresh_from_db()

        self.assertEqual(cuota.estado, 'PAGADO')
        self.assertIsNotNone(cuota.fecha_pago_real)
