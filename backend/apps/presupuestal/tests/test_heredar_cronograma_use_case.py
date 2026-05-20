"""
Tests de integración para el use case de herencia de cronogramas
Pruebas del caso de uso HeredarCronogramaRPaOPUseCase
"""
from decimal import Decimal
from datetime import date, timedelta
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError

from apps.comun.models import Empresa, VigenciaFiscal
from apps.autenticacion.models import Usuario
from apps.beneficiarios.models import Beneficiario
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, CronogramaPago
from apps.presupuestal.infrastructure.models.op import ObligacionPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.cdp import (
    CertificadoDisponibilidadPresupuestal,
    CDPDetalle,
)
from apps.presupuestal.application.use_cases.obligaciones.heredar_cronograma_use_case import (
    HeredarCronogramaRPaOPUseCase
)
from apps.presupuestal.application.dtos.cronograma_herencia_dto import (
    HeredarCronogramaInputDTO
)
from apps.presupuestal.infrastructure.repositories.cronograma_op_repository import (
    CronogramaPagoOPRepository
)


class TestHeredarCronogramaUseCaseIntegration(TestCase):
    """Tests de integración para heredar cronogramass"""

    def setUp(self):
        """Preparar datos de prueba"""
        # Crear empresa
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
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
            numero_identificacion='987654321-1',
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
            nombre_cuenta='Rubro Test',
            tipo_presupuesto='GASTO',
            presupuesto_inicial=Decimal('50000000.00'),
            presupuesto_actual=Decimal('50000000.00'),
            disponible=Decimal('50000000.00'),
            created_by='test@test.com'
        )

        # Crear CDP
        self.cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=self.empresa,
            vigencia_fiscal=2025,
            valor_total=Decimal('10000000.00'),
            tipo_operacion='C12',
            objeto_gasto='Objeto de prueba',
            dependencia_solicitante='Dependencia',
            estado='CERTIFICADO',
            fecha_expedicion=timezone.now().date(),
            created_by=self.usuario
        )

        CDPDetalle.objects.create(
            cdp=self.cdp,
            rubro_presupuestal=self.rubro,
            valor=Decimal('10000000.00')
        )

        # Crear RP con cronograma
        self.rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-001',
            objeto_contrato='Contrato de prueba',
            tipo_contrato='CONSULTORIA',
            modalidad_seleccion='CONTRATACION_DIRECTA',
            valor_cdp_total=Decimal('10000000.00'),
            valor_contrato=Decimal('10000000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C4',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=365),
            vigencia_fiscal=2025,
            tiene_cronograma=True,
            created_by=self.usuario
        )

        # Crear cuotas de cronograma del RP (4 cuotas trimestrales)
        self.cuotas_rp = []
        for i in range(1, 5):
            cuota = CronogramaPago.objects.create(
                rp=self.rp,
                numero_cuota=i,
                valor_cuota=Decimal('2500000.00'),
                porcentaje_cuota=Decimal('25.00'),
                descripcion=f'Cuota trimestral {i}',
                fecha_pago_programada=timezone.now().date() + timedelta(days=90 * i),
                estado='PLANIFICADO',
                created_by=self.usuario
            )
            self.cuotas_rp.append(cuota)

        # Crear OP (en estado ELABORADA para permitir herencia)
        self.op = ObligacionPresupuestal.objects.create(
            empresa=self.empresa,
            numero_op='OP-2025-TEST-001',
            rp=self.rp,
            vigencia_fiscal=2025,
            documento_tipo='FACTURA',
            documento_numero='FAC-001',
            documento_fecha=timezone.now().date(),
            objeto_obligacion='Obligación de prueba',
            valor_total=Decimal('10000000.00'),
            estado='ELABORADA',
            created_by=self.usuario
        )

    def test_heredar_cronograma_exitoso(self):
        """Test: Heredar cronograma completo exitosamente"""
        repository = CronogramaPagoOPRepository()
        use_case = HeredarCronogramaRPaOPUseCase(repository)

        input_dto = HeredarCronogramaInputDTO(
            rp_id=self.rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id,
            configuracion={
                'heredar_fechas': True,
                'heredar_valores': True,
                'heredar_descripciones': True,
                'heredar_configuracion_dias': True,
                'validar_suma_valores': True,
            }
        )

        resultado = use_case.ejecutar(input_dto)

        # Verificar resultado exitoso
        self.assertTrue(resultado.exito)
        self.assertEqual(resultado.op_id, self.op.id)
        self.assertEqual(resultado.total_cuotas, 4)
        self.assertEqual(resultado.valor_total, Decimal('10000000.00'))
        self.assertEqual(len(resultado.cuotas_heredadas), 4)

        # Verificar que la OP tiene cronograma heredado
        self.op.refresh_from_db()
        self.assertTrue(self.op.tiene_cronograma_heredado)

        # Verificar cuotas heredadas en la base de datos
        cuotas_db = repository.obtener_por_op(self.op.id)
        self.assertEqual(len(cuotas_db), 4)

        for i, cuota in enumerate(sorted(cuotas_db, key=lambda c: c.numero_cuota)):
            self.assertEqual(cuota.numero_cuota, i + 1)
            self.assertEqual(cuota.valor_cuota, Decimal('2500000.00'))
            self.assertEqual(cuota.porcentaje_cuota, Decimal('25.00'))
            self.assertEqual(cuota.estado, 'PENDIENTE')
            # Verificar que cada cuota tiene referencia a su origen
            self.assertIsNotNone(cuota.cuota_origen_rp_id)

    def test_heredar_cronograma_rp_sin_cronograma_falla(self):
        """Test: Debe fallar si el RP no tiene cronograma"""
        # Crear RP sin cronograma
        rp_sin_cronograma = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-002',
            objeto_contrato='Contrato sin cronograma',
            tipo_contrato='SUMINISTRO',
            modalidad_seleccion='SELECCION_ABREVIADA',
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('5000000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C5',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=180),
            vigencia_fiscal=2025,
            tiene_cronograma=False,  # Sin cronograma
            created_by=self.usuario
        )

        # Crear OP vinculada
        op_nueva = ObligacionPresupuestal.objects.create(
            empresa=self.empresa,
            numero_op='OP-2025-TEST-002',
            rp=rp_sin_cronograma,
            vigencia_fiscal=2025,
            documento_tipo='FACTURA',
            documento_numero='FAC-002',
            documento_fecha=timezone.now().date(),
            objeto_obligacion='Obligación',
            valor_total=Decimal('5000000.00'),
            estado='ELABORADA',
            created_by=self.usuario
        )

        repository = CronogramaPagoOPRepository()
        use_case = HeredarCronogramaRPaOPUseCase(repository)

        input_dto = HeredarCronogramaInputDTO(
            rp_id=rp_sin_cronograma.id,
            op_id=op_nueva.id,
            usuario_id=self.usuario.id
        )

        with self.assertRaises(ValidationError) as context:
            use_case.ejecutar(input_dto)

        self.assertIn('cronograma', str(context.exception).lower())

    def test_heredar_cronograma_op_ya_tiene_cronograma_falla(self):
        """Test: Debe fallar si la OP ya tiene cronograma heredado"""
        # Marcar la OP como que ya tiene cronograma
        self.op.tiene_cronograma_heredado = True
        self.op.save()

        repository = CronogramaPagoOPRepository()
        use_case = HeredarCronogramaRPaOPUseCase(repository)

        input_dto = HeredarCronogramaInputDTO(
            rp_id=self.rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id
        )

        with self.assertRaises(ValidationError) as context:
            use_case.ejecutar(input_dto)

        self.assertIn('ya tiene', str(context.exception).lower())

    def test_heredar_cronograma_op_no_pertenece_a_rp_falla(self):
        """Test: Debe fallar si la OP no pertenece al RP especificado"""
        # Crear otro RP diferente
        otro_rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato='CONT-2025-003',
            objeto_contrato='Otro contrato',
            tipo_contrato='OBRA_PUBLICA',
            modalidad_seleccion='LICITACION_PUBLICA',
            valor_cdp_total=Decimal('20000000.00'),
            valor_contrato=Decimal('20000000.00'),
            beneficiario=self.beneficiario,
            tipo_pago='C4',
            fuente_financiacion='FF1',
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=365),
            vigencia_fiscal=2025,
            tiene_cronograma=True,
            created_by=self.usuario
        )

        # Crear cuotas para el otro RP
        CronogramaPago.objects.create(
            rp=otro_rp,
            numero_cuota=1,
            valor_cuota=Decimal('20000000.00'),
            porcentaje_cuota=Decimal('100.00'),
            descripcion='Pago único',
            fecha_pago_programada=timezone.now().date() + timedelta(days=30),
            created_by=self.usuario
        )

        repository = CronogramaPagoOPRepository()
        use_case = HeredarCronogramaRPaOPUseCase(repository)

        # Intentar heredar desde otro_rp a self.op (que pertenece a self.rp)
        input_dto = HeredarCronogramaInputDTO(
            rp_id=otro_rp.id,  # RP diferente
            op_id=self.op.id,  # OP de self.rp
            usuario_id=self.usuario.id
        )

        with self.assertRaises(ValidationError) as context:
            use_case.ejecutar(input_dto)

        self.assertIn('no pertenece', str(context.exception).lower())

    def test_heredar_preserva_referencias_origen(self):
        """Test: Verificar que las cuotas heredadas mantienen referencia al origen"""
        repository = CronogramaPagoOPRepository()
        use_case = HeredarCronogramaRPaOPUseCase(repository)

        input_dto = HeredarCronogramaInputDTO(
            rp_id=self.rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id
        )

        resultado = use_case.ejecutar(input_dto)

        # Verificar que cada cuota heredada tiene referencia a su cuota origen
        cuotas_heredadas = repository.obtener_por_op(self.op.id)
        cuotas_origen_ids = [c.id for c in self.cuotas_rp]

        for cuota in cuotas_heredadas:
            self.assertIn(cuota.cuota_origen_rp_id, cuotas_origen_ids)

    def test_heredar_fechas_exactas(self):
        """Test: Verificar que las fechas se heredan exactamente"""
        repository = CronogramaPagoOPRepository()
        use_case = HeredarCronogramaRPaOPUseCase(repository)

        input_dto = HeredarCronogramaInputDTO(
            rp_id=self.rp.id,
            op_id=self.op.id,
            usuario_id=self.usuario.id
        )

        resultado = use_case.ejecutar(input_dto)

        # Verificar fechas
        cuotas_heredadas = sorted(
            repository.obtener_por_op(self.op.id),
            key=lambda c: c.numero_cuota
        )

        for i, cuota in enumerate(cuotas_heredadas):
            fecha_esperada = self.cuotas_rp[i].fecha_pago_programada
            self.assertEqual(cuota.fecha_pago_programada, fecha_esperada)


class TestHeredarCronogramaUseCaseUnitario(TestCase):
    """Tests unitarios con mocks para el use case"""

    def test_validar_precondiciones_op_estado_incorrecto(self):
        """Test unitario: Debe fallar si OP no está en estado ELABORADA"""
        # Este test requiere mocks más complejos
        # Se incluye como placeholder para expansión futura
        pass
