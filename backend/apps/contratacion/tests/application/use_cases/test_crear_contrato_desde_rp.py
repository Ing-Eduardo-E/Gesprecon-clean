import pytest
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

from apps.contratacion.application.use_cases.crear_contrato_desde_rp_use_case import CrearContratoDesdeRPUseCase
from apps.contratacion.infrastructure.models import (
    ProcesoContratacionModel, 
    EstudioPrevioModel, 
    ContratoModel
)
from apps.contratacion.domain.enums.estado_contrato import EstadoContrato
from apps.contratacion.domain.enums.etapa_proceso import EtapaProceso
from apps.contratacion.domain.enums.estado_proceso import EstadoProceso
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP
from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal, EstadoRP
from django.contrib.auth import get_user_model
from apps.comun.models.empresa import Empresa
from apps.beneficiarios.models import Beneficiario

User = get_user_model()

@pytest.mark.django_db
class TestCrearContratoDesdeRPUseCase(TestCase):
    def setUp(self):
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
            created_by=self.usuario.email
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
            beneficiario=self.beneficiario,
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
        # Vincular RP al CDP a través de RPDetalleCDP de modo manual o simularlo.
        # En la vida real hay un manager que lo hace, pero el caso de uso requiere que el RP
        # tenga asociado el CDP. Crearemos la vinculación:
        self.rp.cdps.create(
            cdp=self.cdp,
            valor_comprometido=Decimal('10000000.00'),
            created_by=self.usuario
        )
        
        # Proceso de contratación ya existente para ese CDP
        self.proceso = ProcesoContratacionModel.objects.create(
            empresa=self.empresa,
            cdp=self.cdp,
            estado=EstadoProceso.ADJUDICADO,
            etapa_actual=EtapaProceso.PRECONTRACTUAL,
            creado_por=self.usuario,
            objeto_contrato="Objeto"
        )
        # Estudio previo ya existente
        self.estudio = EstudioPrevioModel.objects.create(
            proceso_contratacion=self.proceso,
            empresa=self.empresa,
            numero_estudio="EST-2025-001",
            objeto_estudio="Objeto",
            justificacion="Just",
            tipo_contratacion="PRESTACION_SERVICIOS",
            modalidad_seleccion="CONTRATACION_DIRECTA",
            valor_estimado=Decimal('10000000.00'),
            fecha_elaboracion=timezone.now().date(),
            elaborado_por=self.usuario
        )
        
        self.use_case = CrearContratoDesdeRPUseCase()

    def test_creacion_contrato_exitosa(self):
        """Prueba la lógica de pasar a etapa contractual usando un RP."""
        datos_adicionales = {
            "plazo_dias": 30,
            "lugar_ejecucion": "Sede principal",
            "descripcion_necesidad": "Necesidad",
        }
        
        resultado = self.use_case.execute(
            rp_id=self.rp.id,
            empresa_id=self.empresa.id,
            usuario_id=self.usuario.id,
            supervisor_id=None,
            datos_adicionales=datos_adicionales,
            generar_documentos=False
        )
        
        proceso = resultado['proceso']
        contrato = resultado['contrato']
        
        # Verificamos estado
        self.assertEqual(proceso.estado, EstadoProceso.ADJUDICADO)
        # Verificamos contrato
        self.assertIsInstance(contrato, ContratoModel)
        self.assertEqual(contrato.proceso_contratacion_id, proceso.id)
        self.assertEqual(contrato.registro_presupuestal_id, self.rp.id)
        self.assertEqual(contrato.estado, EstadoContrato.BORRADOR)
        self.assertEqual(contrato.contratista_id, self.beneficiario.id)

    def test_falla_con_rp_no_expedido(self):
        """Debe fallar si el RP no está expedido."""
        self.rp.estado = EstadoRP.BORRADOR
        self.rp.save()
        
        with self.assertRaisesMessage(ValidationError, "EXPEDIDO"):
            self.use_case.execute(self.rp.id, self.empresa.id, self.usuario.id)

    def test_falla_si_no_encuentra_cdp(self):
        """Debe fallar si el RP no tiene CDP asoaciados."""
        self.rp.cdps.all().delete()
        
        with self.assertRaisesMessage(ValidationError, "CDPs asociados"):
            self.use_case.execute(self.rp.id, self.empresa.id, self.usuario.id)

    def test_falla_si_no_encuentra_proceso(self):
        """Debe fallar si el CDP no tiene un proceso en curso."""
        self.estudio.delete()
        self.proceso.delete()
        
        with self.assertRaisesMessage(ValidationError, "No se encontró un proceso"):
            self.use_case.execute(self.rp.id, self.empresa.id, self.usuario.id)
