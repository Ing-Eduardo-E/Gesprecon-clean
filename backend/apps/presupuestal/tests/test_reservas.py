"""
Tests para el módulo de Reservas Presupuestales y Cuentas por Pagar
Basado en Art. 89 del Decreto 111 de 1996
"""
from decimal import Decimal
from datetime import date, timedelta
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.presupuestal.infrastructure.models.reservas import (
    ReservaPresupuestal,
    MovimientoReserva,
    TipoReserva,
    EstadoReserva,
    TipoGastoReserva
)
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal
from apps.presupuestal.infrastructure.models.op import ObligacionPresupuestal
from apps.beneficiarios.models import Beneficiario


class ReservaPresupuestalModelTest(TestCase):
    """Tests para el modelo ReservaPresupuestal"""
    
    @classmethod
    def setUpTestData(cls):
        """Configuración inicial para los tests"""
        from apps.autenticacion.models import Usuario
        from apps.comun.models.empresa import Empresa
        from apps.comun.models.vigencia_fiscal import VigenciaFiscal
        from apps.presupuestal.infrastructure.models import RubroPresupuestal
        
        # Crear empresa de prueba
        cls.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='900123456-7',
            tipo='PUBLICA',
            tipo_entidad_presupuestal='DESCENTRALIZADA',
            email='empresa.test@test.com',
        )
        
        # Crear usuario de prueba
        cls.usuario = Usuario.objects.create_user(
            email='test@test.com',
            password='testpass123',
            empresa=cls.empresa,
            first_name='Test',
            last_name='User'
        )
        
        # Crear vigencias (skip_validation=True para evitar validaciones secuenciales en tests)
        v2025 = VigenciaFiscal(
            empresa=cls.empresa, anio=2025, estado='CERRADA',
            fecha_apertura=date(2025, 1, 1), fecha_cierre=date(2025, 12, 31)
        )
        v2025.save(skip_validation=True)
        cls.vigencia_2025 = v2025

        v2026 = VigenciaFiscal(
            empresa=cls.empresa, anio=2026, estado='ABIERTA',
            fecha_apertura=date(2026, 1, 1)
        )
        v2026.save(skip_validation=True)
        cls.vigencia_2026 = v2026
        
        # Crear rubro de prueba
        cls.rubro = RubroPresupuestal.objects.create(
            empresa=cls.empresa,
            vigencia=2025,
            codigo_completo='2.1.1.01.01',
            nivel=5,
            tipo='C',
            nombre_cuenta='Sueldos de personal',
            tipo_presupuesto='GASTO',
            presupuesto_inicial=Decimal('100000000.00'),
            presupuesto_actual=Decimal('100000000.00'),
            disponible=Decimal('100000000.00'),
            created_by='test@test.com'
        )

        # Crear beneficiario de prueba
        cls.beneficiario = Beneficiario.objects.create(
            empresa=cls.empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='JURIDICA',
            tipo_identificacion='NIT',
            numero_identificacion='987654321',
            razon_social='Contratista Test',
            direccion='Calle 1 #2-3',
            email='contratista@test.com',
            estado='ACTIVO',
            created_by='test@test.com'
        )

        # Crear RP de origen para las reservas presupuestales
        cls.rp = RegistroPresupuestal.objects.create(
            empresa=cls.empresa,
            vigencia_fiscal=2025,
            tipo_compromiso='NO_CONTRACTUAL',
            valor_cdp_total=Decimal('50000000.00'),
            valor_contrato=Decimal('50000000.00'),
            tipo_pago='C2',
            fuente_financiacion='FF1',
            objeto_contrato='RP de prueba para reservas',
            beneficiario=cls.beneficiario,
            created_by=cls.usuario
        )

        # Crear OP de origen para las cuentas por pagar
        cls.op = ObligacionPresupuestal.objects.create(
            empresa=cls.empresa,
            vigencia_fiscal=2025,
            rp=cls.rp,
            objeto_obligacion='OP de prueba para cuentas por pagar',
            valor_total=Decimal('10000000.00'),
            created_by=cls.usuario
        )
    
    def test_crear_reserva_presupuestal(self):
        """Test crear una reserva presupuestal básica"""
        reserva = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('15000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Reserva de prueba',
            justificacion_constitucion='Justificación de prueba',
            created_by=self.usuario
        )
        
        self.assertIsNotNone(reserva.numero_reserva)
        self.assertTrue(reserva.numero_reserva.startswith('RES-2025-'))
        self.assertEqual(reserva.estado, EstadoReserva.CONSTITUIDA)
        self.assertEqual(reserva.valor_pendiente, Decimal('15000000.00'))
    
    def test_crear_cuenta_por_pagar(self):
        """Test crear una cuenta por pagar"""
        cpp = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.CUENTA_POR_PAGAR,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            op_origen=self.op,
            valor_constituido=Decimal('5000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Cuenta por pagar de prueba',
            justificacion_constitucion='Justificación de prueba',
            created_by=self.usuario
        )
        
        self.assertTrue(cpp.numero_reserva.startswith('CPP-2025-'))
    
    def test_ejecutar_reserva_parcial(self):
        """Test ejecución parcial de una reserva"""
        reserva = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('10000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Reserva para ejecución',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        
        # Ejecutar parcialmente
        reserva.ejecutar(
            valor=Decimal('4000000.00'),
            usuario=self.usuario,
            observacion='Pago parcial'
        )
        
        self.assertEqual(reserva.estado, EstadoReserva.EN_EJECUCION)
        self.assertEqual(reserva.valor_ejecutado, Decimal('4000000.00'))
        self.assertEqual(reserva.valor_pendiente, Decimal('6000000.00'))
        
        # Verificar movimiento creado
        movimiento = reserva.movimientos.first()
        self.assertEqual(movimiento.tipo_movimiento, 'EJECUCION')
        self.assertEqual(movimiento.valor, Decimal('4000000.00'))
    
    def test_ejecutar_reserva_total(self):
        """Test ejecución total de una reserva"""
        reserva = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('5000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Reserva para ejecución total',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        
        # Ejecutar totalmente
        reserva.ejecutar(
            valor=Decimal('5000000.00'),
            usuario=self.usuario,
            observacion='Pago total'
        )
        
        self.assertEqual(reserva.estado, EstadoReserva.EJECUTADA)
        self.assertEqual(reserva.valor_pendiente, Decimal('0.00'))
    
    def test_no_ejecutar_mas_del_pendiente(self):
        """Test que no se puede ejecutar más del valor pendiente"""
        reserva = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('5000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Reserva test',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        
        with self.assertRaises(ValidationError):
            reserva.ejecutar(
                valor=Decimal('6000000.00'),  # Más del valor constituido
                usuario=self.usuario
            )
    
    def test_cancelar_reserva(self):
        """Test cancelación de una reserva"""
        disponible_inicial = self.rubro.disponible
        
        reserva = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('3000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Reserva para cancelar',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        
        # Cancelar totalmente
        reserva.cancelar(
            valor=Decimal('3000000.00'),
            usuario=self.usuario,
            justificacion='Proveedor no cumplió con especificaciones técnicas'
        )
        
        self.assertEqual(reserva.estado, EstadoReserva.CANCELADA)
        self.assertEqual(reserva.valor_cancelado, Decimal('3000000.00'))
        
        # Verificar que se liberó al rubro
        self.rubro.refresh_from_db()
        self.assertEqual(
            self.rubro.disponible, 
            disponible_inicial + Decimal('3000000.00')
        )
    
    def test_fenecer_reserva(self):
        """Test fenecimiento de una reserva vencida"""
        disponible_inicial = self.rubro.disponible
        
        reserva = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('2000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Reserva para fenecer',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        
        # Fenecer
        reserva.fenecer(
            usuario=self.usuario,
            justificacion='Venció plazo sin ejecutar'
        )
        
        self.assertEqual(reserva.estado, EstadoReserva.FENECIDA)
        
        # Verificar que se liberó al rubro
        self.rubro.refresh_from_db()
        self.assertEqual(
            self.rubro.disponible, 
            disponible_inicial + Decimal('2000000.00')
        )
    
    def test_propiedad_esta_vencida(self):
        """Test de la propiedad esta_vencida"""
        # Reserva no vencida
        reserva_vigente = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('1000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date.today() + timedelta(days=30),
            concepto='Reserva vigente',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        self.assertFalse(reserva_vigente.esta_vencida)
        
        # Reserva vencida
        reserva_vencida = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('1000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date.today() - timedelta(days=1),
            concepto='Reserva vencida',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        self.assertTrue(reserva_vencida.esta_vencida)
    
    def test_porcentaje_ejecucion(self):
        """Test del cálculo de porcentaje de ejecución"""
        reserva = ReservaPresupuestal.objects.create(
            tipo_reserva=TipoReserva.RESERVA_PRESUPUESTAL,
            tipo_gasto=TipoGastoReserva.FUNCIONAMIENTO,
            empresa=self.empresa,
            vigencia_origen=self.vigencia_2025,
            vigencia_ejecucion=self.vigencia_2026,
            rubro=self.rubro,
            rp_origen=self.rp,
            valor_constituido=Decimal('10000000.00'),
            fecha_constitucion=date(2025, 12, 31),
            fecha_limite_ejecucion=date(2026, 12, 31),
            concepto='Reserva para porcentaje',
            justificacion_constitucion='Test',
            created_by=self.usuario
        )
        
        self.assertEqual(reserva.porcentaje_ejecucion, Decimal('0.00'))
        
        reserva.ejecutar(Decimal('2500000.00'), self.usuario)
        self.assertEqual(reserva.porcentaje_ejecucion, Decimal('25.00'))
        
        reserva.ejecutar(Decimal('2500000.00'), self.usuario)
        self.assertEqual(reserva.porcentaje_ejecucion, Decimal('50.00'))
