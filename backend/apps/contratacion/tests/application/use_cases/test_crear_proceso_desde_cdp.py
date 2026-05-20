import pytest
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.contratacion.application.use_cases.crear_proceso_desde_cdp_use_case import CrearProcesoDesdeCDPUseCase
from apps.contratacion.infrastructure.models import ProcesoContratacionModel, EstudioPrevioModel
from apps.contratacion.domain.enums.etapa_proceso import EtapaProceso
from apps.contratacion.domain.enums.estado_proceso import EstadoProceso
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP
from django.contrib.auth import get_user_model
from apps.comun.models.empresa import Empresa

User = get_user_model()

@pytest.mark.django_db
class TestCrearProcesoDesdeCDPUseCase(TestCase):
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
        
        # CDP de prueba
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
        
        self.use_case = CrearProcesoDesdeCDPUseCase()

    def test_creacion_proceso_exitosa(self):
        """Prueba que se cree correctamente el proceso y estudio previo desde un CDP."""
        datos_proceso = {
            "tipo_contratacion": "PRESTACION_SERVICIOS",
            "modalidad_seleccion": "CONTRATACION_DIRECTA",
            "objeto_contrato": "Objeto contrato de prueba"
        }
        datos_estudio = {
            "justificacion": "Justificacion prueba"
        }
        
        resultado = self.use_case.execute(
            cdp_id=self.cdp.id,
            empresa_id=self.empresa.id,
            usuario_id=self.usuario.id,
            datos_proceso=datos_proceso,
            datos_estudio=datos_estudio,
            generar_documentos=False
        )
        
        proceso = resultado['proceso']
        estudio = resultado['estudio']
        cdp_actualizado = resultado['cdp']
        
        # Validar instancias
        self.assertIsInstance(proceso, ProcesoContratacionModel)
        self.assertIsInstance(estudio, EstudioPrevioModel)
        
        # Validar estado del proceso
        self.assertEqual(proceso.estado, EstadoProceso.BORRADOR)
        self.assertEqual(proceso.etapa_actual, EtapaProceso.PRECONTRACTUAL)
        
        # Validar vinculación
        self.assertEqual(proceso.cdp_id, self.cdp.id)
        self.assertEqual(estudio.proceso_contratacion_id, proceso.id)

    def test_falla_con_cdp_no_certificado(self):
        """Debe fallar si el CDP no está certificado."""
        self.cdp.estado = EstadoCDP.ELABORADO
        self.cdp.save()
        
        with self.assertRaisesMessage(ValidationError, "CERTIFICADO"):
            self.use_case.execute(self.cdp.id, self.empresa.id, self.usuario.id)

    def test_falla_si_ya_existe_proceso(self):
        """Debe fallar si ya existe un proceso asociado al CDP."""
        ProcesoContratacionModel.objects.create(
            empresa=self.empresa,
            cdp=self.cdp,
            creado_por=self.usuario,
            objeto_contrato="Dummy"
        )
        
        with self.assertRaisesMessage(ValidationError, "Ya existe un proceso"):
            self.use_case.execute(self.cdp.id, self.empresa.id, self.usuario.id)
