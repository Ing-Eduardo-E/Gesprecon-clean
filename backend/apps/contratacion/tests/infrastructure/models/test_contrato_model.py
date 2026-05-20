"""
Tests para ContratoModel - Validaciones de negocio (método clean)

Cubre las validaciones:
- Fechas (terminación > inicio, suscripción no futura)
- Valores (anticipo <= total, adiciones no negativas)
- Plazos
- Estados válidos
- Relaciones (contratista != supervisor)
"""
import pytest
from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.contratacion.infrastructure.models import ContratoModel
from apps.contratacion.domain.enums.estado_contrato import EstadoContrato
from apps.contratacion.domain.enums.tipo_contratacion import TipoContratacion
from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal, EstadoRP
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP
from django.contrib.auth import get_user_model
from apps.comun.models.empresa import Empresa
from apps.beneficiarios.models import Beneficiario

User = get_user_model()


@pytest.mark.django_db
class TestContratoModelClean(TestCase):
    """Tests para el método clean() de ContratoModel"""

    def setUp(self):
        """Configuración de datos de prueba"""
        self.empresa = Empresa.objects.create(
            nit="123456789-1",
            nombre="Empresa Test",
            email="test@test.com",
            representante_legal="Juan Perez",
            cargo_representante="Gerente"
        )
        self.usuario = User.objects.create_user(
            email="user@test.com",
            password="password",
            empresa=self.empresa
        )

        # Crear CDP
        self.cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=self.empresa,
            numero_cdp="2025-001",
            estado=EstadoCDP.CERTIFICADO,
            valor_total=Decimal('10000000.00'),
            tipo_operacion="C1",
            activo=True,
            created_by=self.usuario,
            objeto_gasto="Gastos de prueba",
            vigencia_fiscal=2025,
            dependencia_solicitante="Dependencia"
        )

        # Crear RP
        self.rp = RegistroPresupuestal.objects.create(
            empresa=self.empresa,
            numero_contrato="RP-001",
            objeto_contrato="Contrato de prueba",
            tipo_contrato="PRESTACION_SERVICIOS",
            modalidad_seleccion="CONTRATACION_DIRECTA",
            valor_cdp_total=Decimal('10000000.00'),
            valor_contrato=Decimal('10000000.00'),
            beneficiario=None,  # Se asigna después
            tipo_pago="C1",
            fuente_financiacion="FF1",
            fecha_inicio_contrato=timezone.now().date(),
            fecha_fin_contrato=timezone.now().date() + timedelta(days=365),
            vigencia_fiscal=2025,
            tiene_cronograma=True,
            created_by=self.usuario,
            estado=EstadoRP.EXPEDIDO,
            activo=True
        )

        # Crear contratista
        self.contratista = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_beneficiario='CONTRATISTA',
            tipo_persona='JURIDICA',
            tipo_identificacion='NIT',
            numero_identificacion='987654321-1',
            razon_social='Contratista Prueba',
            direccion='Calle 123 #45-67',
            email='contratista@test.com',
            estado='ACTIVO',
            created_by=self.usuario.email
        )

        # Crear supervisor (diferente del contratista)
        self.supervisor = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_beneficiario='EMPLEADO',
            tipo_persona='NATURAL',
            tipo_identificacion='CC',
            numero_identificacion='12345678',
            primer_nombre='Supervisor',
            primer_apellido='Prueba',
            direccion='Calle 456 #78-90',
            email='supervisor@test.com',
            estado='ACTIVO',
            created_by=self.usuario.email
        )

        # Asignar beneficiario al RP
        self.rp.beneficiario = self.contratista
        self.rp.save()

        # Vincular RP al CDP
        self.rp.cdps.create(
            cdp=self.cdp,
            valor_comprometido=Decimal('10000000.00'),
            created_by=self.usuario
        )

    # -------------------------------------------------------------------------
    # Tests de Validación de Fechas
    # -------------------------------------------------------------------------

    def test_clean_fecha_terminacion_debe_ser_posterior_a_inicio(self):
        """La fecha de terminación debe ser posterior a la fecha de inicio"""
        hoy = timezone.now().date()
        inicio = hoy + timedelta(days=10)
        terminacion = hoy + timedelta(days=5)  # Anterior a inicio

        contrato = ContratoModel(
            numero_contrato="CON-TEST-001",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=hoy,
            fecha_inicio=inicio,
            fecha_terminacion=terminacion,
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('fecha_terminacion', context.exception.message_dict)
        self.assertIn('posterior', context.exception.message_dict['fecha_terminacion'][0])

    def test_clean_fecha_suscripcion_no_puede_ser_futura(self):
        """La fecha de suscripción no puede ser futura"""
        hoy = timezone.now().date()
        fecha_futura = hoy + timedelta(days=30)
        inicio = hoy + timedelta(days=35)
        terminacion = hoy + timedelta(days=215)

        contrato = ContratoModel(
            numero_contrato="CON-TEST-002",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=fecha_futura,  # Futura
            fecha_inicio=inicio,
            fecha_terminacion=terminacion,
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('fecha_suscripcion', context.exception.message_dict)
        self.assertIn('futura', context.exception.message_dict['fecha_suscripcion'][0])

    def test_clean_fecha_suscripcion_no_puede_ser_posterior_a_inicio(self):
        """La fecha de suscripción debe ser anterior o igual a la fecha de inicio"""
        hoy = timezone.now().date()
        suscripcion = hoy + timedelta(days=20)
        inicio = hoy + timedelta(days=5)  # Anterior a suscripción
        terminacion = hoy + timedelta(days=185)

        contrato = ContratoModel(
            numero_contrato="CON-TEST-003",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=suscripcion,
            fecha_inicio=inicio,
            fecha_terminacion=terminacion,
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('fecha_suscripcion', context.exception.message_dict)
        self.assertIn('anterior', context.exception.message_dict['fecha_suscripcion'][0])

    def test_clean_fechas_validas_no_lanza_error(self):
        """Fechas válidas no deben lanzar error de validación"""
        hoy = timezone.now().date()
        suscripcion = hoy - timedelta(days=10)  # Pasada
        inicio = hoy
        terminacion = hoy + timedelta(days=180)

        contrato = ContratoModel(
            numero_contrato="CON-TEST-004",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=suscripcion,
            fecha_inicio=inicio,
            fecha_terminacion=terminacion,
            plazo_dias=180,
            creado_por=self.usuario
        )

        # No debe lanzar ValidationError
        contrato.full_clean()

    # -------------------------------------------------------------------------
    # Tests de Validación de Valores
    # -------------------------------------------------------------------------

    def test_clean_anticipo_no_puede_superar_valor_total(self):
        """El anticipo no puede superar el valor total del contrato"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-005",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            valor_anticipo=Decimal('7000000.00'),  # Mayor que total
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('valor_anticipo', context.exception.message_dict)
        self.assertIn('no puede superar', context.exception.message_dict['valor_anticipo'][0])

    def test_clean_anticipo_negativo_invalido(self):
        """El anticipo no puede ser negativo"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-006",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            valor_anticipo=Decimal('-1000000.00'),  # Negativo
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('valor_anticipo', context.exception.message_dict)

    def test_clean_adiciones_negativas_invalidas(self):
        """Las adiciones no pueden ser negativas"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-007",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            valor_adiciones=Decimal('-1000000.00'),  # Negativo
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('valor_adiciones', context.exception.message_dict)

    # -------------------------------------------------------------------------
    # Tests de Validación de Plazos
    # -------------------------------------------------------------------------

    def test_clean_plazo_dias_must_be_positive(self):
        """El plazo en días debe ser mayor a 0"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-008",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=0,  # Cero
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('plazo_dias', context.exception.message_dict)

    def test_clean_plazo_dias_negativo_invalido(self):
        """El plazo en días no puede ser negativo"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-009",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=-10,  # Negativo
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('plazo_dias', context.exception.message_dict)

    # -------------------------------------------------------------------------
    # Tests de Validación de Estados
    # -------------------------------------------------------------------------

    def test_clean_estado_invalido_lanza_error(self):
        """Un estado no válido debe lanzar error de validación"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-010",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            estado='ESTADO_INVALIDO',  # No existe en EstadoContrato
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('estado', context.exception.message_dict)
        # El mensaje específico puede variar por codificación, solo verificamos que exista el error
        self.assertIsNotNone(context.exception.message_dict['estado'])

    def test_clean_estados_validos_no_lanzan_error(self):
        """Todos los estados válidos no deben lanzar error"""
        hoy = timezone.now().date()

        for estado in EstadoContrato:
            contrato = ContratoModel(
                numero_contrato=f"CON-TEST-{estado.value}",
                empresa=self.empresa,
                registro_presupuestal=self.rp,
                contratista=self.contratista,
                objeto_contractual="Objeto de prueba",
                tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
                valor_total=Decimal('5000000.00'),
                estado=estado.value,
                fecha_suscripcion=hoy - timedelta(days=10),
                fecha_inicio=hoy,
                fecha_terminacion=hoy + timedelta(days=180),
                plazo_dias=180,
                creado_por=self.usuario
            )
            contrato.full_clean()  # No debe lanzar error

    # -------------------------------------------------------------------------
    # Tests de Validación de Relaciones
    # -------------------------------------------------------------------------

    def test_clean_contratista_no_puede_ser_supervisor(self):
        """El contratista y el supervisor no pueden ser la misma persona"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-011",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            supervisor=self.contratista,  # ¡Misma persona!
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        self.assertIn('supervisor', context.exception.message_dict)
        self.assertIn('mismo', context.exception.message_dict['supervisor'][0])

    def test_clean_supervisor_diferente_contratista_valido(self):
        """Supervisor diferente al contratista es válido"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-012",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            supervisor=self.supervisor,  # Persona diferente
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )
        contrato.full_clean()  # No debe lanzar error

    # -------------------------------------------------------------------------
    # Tests de Propiedad valor_final
    # -------------------------------------------------------------------------

    def test_propiedad_valor_final(self):
        """La propiedad valor_final calcula correctamente"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-013",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            valor_adiciones=Decimal('1000000.00'),
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )

        # valor_final = valor_total + valor_adiciones
        self.assertEqual(contrato.valor_final, Decimal('6000000.00'))

    def test_propiedad_valor_final_sin_adiciones(self):
        """La propiedad valor_final funciona sin adiciones"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-014",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            valor_adiciones=Decimal('0.00'),
            fecha_suscripcion=hoy - timedelta(days=10),
            fecha_inicio=hoy,
            fecha_terminacion=hoy + timedelta(days=180),
            plazo_dias=180,
            creado_por=self.usuario
        )

        self.assertEqual(contrato.valor_final, Decimal('5000000.00'))

    # -------------------------------------------------------------------------
    # Tests de Validación Múltiple
    # -------------------------------------------------------------------------

    def test_clean_multiples_errores_se_reportan_juntos(self):
        """Múltiples errores de validación deben reportarse juntos"""
        hoy = timezone.now().date()
        contrato = ContratoModel(
            numero_contrato="CON-TEST-015",
            empresa=self.empresa,
            registro_presupuestal=self.rp,
            contratista=self.contratista,
            supervisor=self.contratista,  # Error 1: mismo que contratista
            objeto_contractual="Objeto de prueba",
            tipo_contratacion=TipoContratacion.PRESTACION_SERVICIOS.value,
            valor_total=Decimal('5000000.00'),
            valor_anticipo=Decimal('7000000.00'),  # Error 2: supera total
            estado='ESTADO_INVALIDO',  # Error 3: estado inválido
            fecha_suscripcion=hoy + timedelta(days=30),  # Error 4: fecha futura
            fecha_inicio=hoy + timedelta(days=35),
            fecha_terminacion=hoy + timedelta(days=30),  # Error 5: terminación antes de inicio
            plazo_dias=0,  # Error 6: plazo cero
            creado_por=self.usuario
        )

        with self.assertRaises(ValidationError) as context:
            contrato.full_clean()

        errors = context.exception.message_dict
        # Debe reportar múltiples errores
        self.assertGreater(len(errors), 3)
        self.assertIn('supervisor', errors)
        self.assertIn('valor_anticipo', errors)
        self.assertIn('estado', errors)
