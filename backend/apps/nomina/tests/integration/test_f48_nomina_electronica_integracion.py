"""
F4.8 — Tests de integración: Nómina Electrónica DIAN

Cobertura (requieren BD PostgreSQL real):
  - ConfigNominaElectronica: creación, relación empresa, campos opcionales
  - ConsecutivoNominaElectronica: siguiente() incrementa, get_or_create por empresa+tipo+prefijo+anio
  - DocumentoNominaElectronica: creación, defaults, unique_together(empresa, prefijo, numero)
  - Multi-tenant: documentos de empresa A no visibles desde empresa B
  - generar_documentos_periodo: excluye nóminas que ya tienen documento

Nota: Los tests de servicios que implican generación real de XML/DIAN se mockean
para evitar dependencias de datos de nómina completamente formados.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, Mock, patch

import pytest

from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_usuario,
    crear_vigencia_fiscal,
)


# ---------------------------------------------------------------------------
# Helpers locales de fixtures
# ---------------------------------------------------------------------------

def crear_periodo_nomina(empresa, anio: int = 2025, mes: int = 1):
    """Crea un PeriodoNomina básico."""
    from apps.nomina.infrastructure.models import PeriodoNomina
    from apps.nomina.infrastructure.models.nomina import PeriodoNomina as _P  # noqa

    n_seq = id(empresa)  # Único por instancia
    return PeriodoNomina.objects.create(
        empresa=empresa,
        anio=anio,
        mes=mes,
        tipo_periodo='mensual',
        codigo=f'{anio}-{mes:02d}-M-{n_seq}',
        fecha_inicio=date(anio, mes, 1),
        fecha_fin=date(anio, mes, 28),
    )


def crear_nomina_empleado(empresa, periodo, empleado):
    """Crea un NominaEmpleado mínimo."""
    from apps.nomina.infrastructure.models import NominaEmpleado

    return NominaEmpleado.objects.create(
        empresa=empresa,
        periodo=periodo,
        empleado=empleado,
        salario_base=Decimal('1423500'),
        sueldo=Decimal('1423500'),
    )


def crear_config_ne(empresa):
    """Crea ConfigNominaElectronica con datos mínimos."""
    from apps.nomina.infrastructure.models import ConfigNominaElectronica

    return ConfigNominaElectronica.objects.create(
        empresa=empresa,
        habilitado=True,
        ambiente='pruebas',
        software_id='sw-test-001',
        software_pin='12345',
        prefijo='NE',
        rango_desde=1,
        rango_hasta=9999,
    )


# ---------------------------------------------------------------------------
# F4.8-I-01 a F4.8-I-03: ConfigNominaElectronica
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestConfigNominaElectronicaModel:
    """Tests de creación y acceso a ConfigNominaElectronica."""

    def test_crear_config_minima(self):
        """Se puede crear ConfigNominaElectronica con campos mínimos."""
        empresa = crear_empresa()
        config = crear_config_ne(empresa)
        assert config.empresa_id == empresa.id
        assert config.habilitado is True
        assert config.ambiente == 'pruebas'

    def test_config_relacion_empresa_onetoone(self):
        """La relación OneToOne empresa→config es accesible."""
        from apps.nomina.infrastructure.models import ConfigNominaElectronica

        empresa = crear_empresa()
        crear_config_ne(empresa)
        # Re-leer desde BD
        config_db = ConfigNominaElectronica.objects.get(empresa=empresa)
        assert config_db.software_id == 'sw-test-001'

    def test_campos_opcionales_son_nulos_por_defecto(self):
        """Campos opcionales (certificado, test_set_id) son None/blank por defecto."""
        empresa = crear_empresa()
        config = crear_config_ne(empresa)
        assert not config.certificado_url  # blank/null
        assert not config.certificado_password

    def test_config_habilitado_false(self):
        """ConfigNominaElectronica puede estar deshabilitada."""
        from apps.nomina.infrastructure.models import ConfigNominaElectronica

        empresa = crear_empresa()
        config = ConfigNominaElectronica.objects.create(
            empresa=empresa,
            habilitado=False,
            ambiente='pruebas',
        )
        assert config.habilitado is False


# ---------------------------------------------------------------------------
# F4.8-I-04 a F4.8-I-07: ConsecutivoNominaElectronica
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestConsecutivoNominaElectronica:
    """Tests del consecutivo de documentos de nómina electrónica."""

    def test_get_or_create_primer_consecutivo(self):
        """get_or_create para empresa+tipo+prefijo+anio crea con consecutivo_actual=0."""
        from apps.nomina.infrastructure.models import ConsecutivoNominaElectronica

        empresa = crear_empresa()
        consecutivo, creado = ConsecutivoNominaElectronica.objects.get_or_create(
            empresa=empresa,
            tipo_documento='nomina',
            prefijo='NE',
            anio=2025,
            defaults={'consecutivo_actual': 0},
        )
        assert creado is True
        assert consecutivo.consecutivo_actual == 0

    def test_siguiente_incrementa_consecutivo(self):
        """siguiente() incrementa el consecutivo y retorna el nuevo valor."""
        from apps.nomina.infrastructure.models import ConsecutivoNominaElectronica

        empresa = crear_empresa()
        consecutivo = ConsecutivoNominaElectronica.objects.create(
            empresa=empresa,
            tipo_documento='nomina',
            prefijo='NE',
            anio=2025,
            consecutivo_actual=0,
        )
        primer = consecutivo.siguiente()
        assert primer == 1
        segundo = consecutivo.siguiente()
        assert segundo == 2

    def test_siguiente_persiste_en_bd(self):
        """El incremento de siguiente() se persiste en BD."""
        from apps.nomina.infrastructure.models import ConsecutivoNominaElectronica

        empresa = crear_empresa()
        consecutivo = ConsecutivoNominaElectronica.objects.create(
            empresa=empresa,
            tipo_documento='nomina',
            prefijo='NE2',
            anio=2025,
            consecutivo_actual=5,
        )
        consecutivo.siguiente()
        # Recargar desde BD
        desde_bd = ConsecutivoNominaElectronica.objects.get(pk=consecutivo.pk)
        assert desde_bd.consecutivo_actual == 6

    def test_unique_together_empresa_tipo_prefijo_anio(self):
        """No se pueden crear dos consecutivos con misma empresa+tipo+prefijo+anio."""
        from apps.nomina.infrastructure.models import ConsecutivoNominaElectronica
        from django.db import IntegrityError

        empresa = crear_empresa()
        ConsecutivoNominaElectronica.objects.create(
            empresa=empresa,
            tipo_documento='nomina',
            prefijo='NE',
            anio=2025,
            consecutivo_actual=0,
        )
        with pytest.raises(IntegrityError):
            ConsecutivoNominaElectronica.objects.create(
                empresa=empresa,
                tipo_documento='nomina',
                prefijo='NE',
                anio=2025,
                consecutivo_actual=0,
            )


# ---------------------------------------------------------------------------
# F4.8-I-08 a F4.8-I-12: DocumentoNominaElectronica
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestDocumentoNominaElectronicaModel:
    """Tests de creación y validación del DocumentoNominaElectronica."""

    def _crear_documento(self, empresa, numero: int = 1, vigencia=None):
        """Helper que crea un DocumentoNominaElectronica mínimo."""
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        if vigencia is None:
            vigencia = crear_vigencia_fiscal(empresa)
        bene = crear_beneficiario(empresa)
        emp = crear_empleado(empresa, beneficiario=bene)
        periodo = crear_periodo_nomina(empresa, anio=vigencia.anio)
        nomina = crear_nomina_empleado(empresa, periodo, emp)

        return DocumentoNominaElectronica.objects.create(
            empresa=empresa,
            nomina_empleado=nomina,
            empleado=emp,
            periodo=periodo,
            tipo_documento='nomina',
            numero=numero,
            prefijo='NE',
            numero_completo=f'NE{numero:04d}',
            fecha_generacion='2025-01-31 10:00:00',
            fecha_emision=date(vigencia.anio, 1, 31),
            fecha_inicio_pago=date(vigencia.anio, 1, 1),
            fecha_fin_pago=date(vigencia.anio, 1, 31),
        )

    def test_crear_documento_minimo(self):
        """Se puede crear DocumentoNominaElectronica con campos obligatorios."""
        empresa = crear_empresa()
        doc = self._crear_documento(empresa)
        assert doc.pk is not None
        assert doc.tipo_documento == 'nomina'

    def test_estado_dian_default_pendiente(self):
        """estado_dian por defecto es 'pendiente'."""
        empresa = crear_empresa()
        doc = self._crear_documento(empresa)
        assert doc.estado_dian == 'pendiente'

    def test_cune_acepta_null(self):
        """El campo cune puede ser null en la creación (se asigna tras generación XML)."""
        empresa = crear_empresa()
        doc = self._crear_documento(empresa)
        assert doc.cune is None

    def test_unique_together_empresa_prefijo_numero(self):
        """No se pueden crear dos documentos con misma empresa+prefijo+numero."""
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica
        from django.db import IntegrityError

        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa)
        self._crear_documento(empresa, numero=1, vigencia=vigencia)
        with pytest.raises(IntegrityError):
            self._crear_documento(empresa, numero=1, vigencia=vigencia)  # mismo numero → IntegrityError

    def test_actualizar_estado_dian(self):
        """Se puede actualizar estado_dian de 'pendiente' a 'aceptado'."""
        empresa = crear_empresa()
        doc = self._crear_documento(empresa)
        doc.estado_dian = 'aceptado'
        doc.cune = 'a' * 96
        doc.save(update_fields=['estado_dian', 'cune'])
        doc.refresh_from_db()
        assert doc.estado_dian == 'aceptado'
        assert doc.cune == 'a' * 96


# ---------------------------------------------------------------------------
# F4.8-I-13 a F4.8-I-15: Multi-tenant — aislamiento por empresa
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestMultiTenantNominaElectronica:
    """Documentos de empresa A no son visibles desde empresa B."""

    def test_documentos_empresa_a_no_visibles_desde_empresa_b(self):
        """DocumentoNominaElectronica se filtra por empresa."""
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        empresa_a = crear_empresa(tag='A')
        empresa_b = crear_empresa(tag='B')

        # Crear documento en empresa A
        vigencia = crear_vigencia_fiscal(empresa_a)
        bene = crear_beneficiario(empresa_a)
        emp = crear_empleado(empresa_a, beneficiario=bene)
        periodo = crear_periodo_nomina(empresa_a)
        nomina = crear_nomina_empleado(empresa_a, periodo, emp)

        doc_a = DocumentoNominaElectronica.objects.create(
            empresa=empresa_a,
            nomina_empleado=nomina,
            empleado=emp,
            periodo=periodo,
            tipo_documento='nomina',
            numero=1,
            prefijo='NEA',
            numero_completo='NEA0001',
            fecha_generacion='2025-01-31 10:00:00',
            fecha_emision=date(2025, 1, 31),
            fecha_inicio_pago=date(2025, 1, 1),
            fecha_fin_pago=date(2025, 1, 31),
        )

        # Empresa B no debe ver el documento de empresa A
        docs_empresa_b = DocumentoNominaElectronica.objects.filter(empresa=empresa_b)
        assert docs_empresa_b.count() == 0

        # Empresa A sí ve el suyo
        docs_empresa_a = DocumentoNominaElectronica.objects.filter(empresa=empresa_a)
        assert docs_empresa_a.count() == 1
        assert docs_empresa_a.first().id == doc_a.id

    def test_consecutivos_aislados_por_empresa(self):
        """ConsecutivoNominaElectronica con mismo tipo+prefijo+anio en empresas distintas no colisiona."""
        from apps.nomina.infrastructure.models import ConsecutivoNominaElectronica

        empresa_a = crear_empresa(tag='A2')
        empresa_b = crear_empresa(tag='B2')

        cons_a = ConsecutivoNominaElectronica.objects.create(
            empresa=empresa_a, tipo_documento='nomina', prefijo='NE', anio=2025,
            consecutivo_actual=10,
        )
        cons_b = ConsecutivoNominaElectronica.objects.create(
            empresa=empresa_b, tipo_documento='nomina', prefijo='NE', anio=2025,
            consecutivo_actual=20,
        )
        assert cons_a.pk != cons_b.pk
        assert cons_a.consecutivo_actual == 10
        assert cons_b.consecutivo_actual == 20

    def test_config_ne_aislada_por_empresa(self):
        """ConfigNominaElectronica es OneToOne por empresa — no hay cross-tenant."""
        from apps.nomina.infrastructure.models import ConfigNominaElectronica

        empresa_a = crear_empresa(tag='A3')
        empresa_b = crear_empresa(tag='B3')

        crear_config_ne(empresa_a)
        crear_config_ne(empresa_b)

        config_a = ConfigNominaElectronica.objects.get(empresa=empresa_a)
        config_b = ConfigNominaElectronica.objects.get(empresa=empresa_b)
        assert config_a.pk != config_b.pk


# ---------------------------------------------------------------------------
# F4.8-I-16 a F4.8-I-18: generar_documentos_periodo — exclusión de existentes
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestGenDocumentosPeriodoExclusion:
    """generar_documentos_periodo debe excluir nóminas que ya tienen documento."""

    def test_generar_documentos_periodo_excluye_ya_procesadas(self):
        """
        Service.generar_documentos_periodo omite nóminas que ya tienen
        DocumentoNominaElectronica asociado.

        El XML y DIAN client se mockean para evitar dependencias externas.
        """
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
            ResultadoGeneracion,
        )
        from apps.nomina.infrastructure.models import (
            ConsecutivoNominaElectronica,
            DocumentoNominaElectronica,
        )

        empresa = crear_empresa()
        usuario = crear_usuario(empresa)
        vigencia = crear_vigencia_fiscal(empresa)
        bene1 = crear_beneficiario(empresa)
        bene2 = crear_beneficiario(empresa)
        emp1 = crear_empleado(empresa, beneficiario=bene1)
        emp2 = crear_empleado(empresa, beneficiario=bene2)
        periodo = crear_periodo_nomina(empresa, anio=vigencia.anio)
        nomina1 = crear_nomina_empleado(empresa, periodo, emp1)
        nomina2 = crear_nomina_empleado(empresa, periodo, emp2)

        # Crear config NE y consecutivo
        crear_config_ne(empresa)
        ConsecutivoNominaElectronica.objects.create(
            empresa=empresa, tipo_documento='nomina', prefijo='NE', anio=vigencia.anio,
            consecutivo_actual=0,
        )

        # Marcar nomina1 como ya procesada (tiene documento)
        DocumentoNominaElectronica.objects.create(
            empresa=empresa,
            nomina_empleado=nomina1,
            empleado=emp1,
            periodo=periodo,
            tipo_documento='nomina',
            numero=1,
            prefijo='NE',
            numero_completo='NE0001',
            fecha_generacion='2025-01-31 10:00:00',
            fecha_emision=date(vigencia.anio, 1, 31),
            fecha_inicio_pago=date(vigencia.anio, 1, 1),
            fecha_fin_pago=date(vigencia.anio, 1, 31),
        )

        # Las nóminas deben estar en estado 'calculado' para ser procesadas
        # (generar_documentos_periodo filtra por estado__in=['calculado', 'revisado', 'aprobado', 'pagado'])
        nomina1.estado = 'calculado'
        nomina1.save(update_fields=['estado'])
        nomina2.estado = 'calculado'
        nomina2.save(update_fields=['estado'])

        # Mockear generar_documento para que siempre devuelva éxito
        resultado_ok = ResultadoGeneracion(
            exitoso=True,
            documento_id=99,
            numero_documento='NE0002',
            cune='b' * 96,
        )
        svc = NominaElectronicaService(empresa_id=empresa.id, anio_vigencia=vigencia.anio)

        with patch.object(svc, 'generar_documento', return_value=resultado_ok) as mock_gen:
            resumen = svc.generar_documentos_periodo(
                periodo_id=periodo.id,
                usuario=usuario,
            )

        # Solo nomina2 debe procesarse (nomina1 ya tiene documento)
        assert mock_gen.call_count == 1
        # El argumento pasado debe ser nomina2
        args, kwargs = mock_gen.call_args
        nomina_arg = args[0] if args else kwargs.get('nomina_empleado')
        assert nomina_arg.id == nomina2.id

    def test_generar_documentos_periodo_con_filtro_empleados(self):
        """empleados_ids limita las nóminas procesadas."""
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
            ResultadoGeneracion,
        )
        from apps.nomina.infrastructure.models import ConsecutivoNominaElectronica

        empresa = crear_empresa()
        usuario = crear_usuario(empresa)
        vigencia = crear_vigencia_fiscal(empresa)
        bene1 = crear_beneficiario(empresa)
        bene2 = crear_beneficiario(empresa)
        emp1 = crear_empleado(empresa, beneficiario=bene1)
        emp2 = crear_empleado(empresa, beneficiario=bene2)
        periodo = crear_periodo_nomina(empresa, anio=vigencia.anio)
        nomina1 = crear_nomina_empleado(empresa, periodo, emp1)
        _nomina2 = crear_nomina_empleado(empresa, periodo, emp2)

        crear_config_ne(empresa)
        ConsecutivoNominaElectronica.objects.create(
            empresa=empresa, tipo_documento='nomina', prefijo='NE', anio=vigencia.anio,
            consecutivo_actual=0,
        )

        # Las nóminas deben estar en estado procesable
        nomina1.estado = 'aprobado'
        nomina1.save(update_fields=['estado'])
        _nomina2.estado = 'aprobado'
        _nomina2.save(update_fields=['estado'])

        resultado_ok = ResultadoGeneracion(exitoso=True, documento_id=10, numero_documento='NE0001')
        svc = NominaElectronicaService(empresa_id=empresa.id, anio_vigencia=vigencia.anio)

        with patch.object(svc, 'generar_documento', return_value=resultado_ok) as mock_gen:
            resumen = svc.generar_documentos_periodo(
                periodo_id=periodo.id,
                usuario=usuario,
                empleados_ids=[emp1.id],  # Solo emp1
            )

        # Solo nomina1 (emp1) debe procesarse
        assert mock_gen.call_count == 1
        # generar_documento se llama con keyword args
        _, call_kwargs = mock_gen.call_args
        assert call_kwargs['nomina_empleado'].empleado_id == emp1.id


# ---------------------------------------------------------------------------
# F4.8-I-19 a F4.8-I-20: enviar_pendientes — estado_dian filtering
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestEnviarPendientesFilter:
    """enviar_pendientes filtra solo documentos con estado_dian='pendiente'."""

    def test_enviar_pendientes_solo_procesa_pendientes(self):
        """Solo documentos 'pendiente' se envían; 'aceptado' o 'enviado' se ignoran."""
        from apps.nomina.application.services.nomina_electronica_service import (
            NominaElectronicaService,
        )
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        empresa = crear_empresa()
        crear_config_ne(empresa)
        vigencia = crear_vigencia_fiscal(empresa)
        bene = crear_beneficiario(empresa)
        emp = crear_empleado(empresa, beneficiario=bene)
        periodo = crear_periodo_nomina(empresa, anio=vigencia.anio)
        nomina = crear_nomina_empleado(empresa, periodo, emp)

        # Crear doc ya aceptado (NO debe procesarse)
        DocumentoNominaElectronica.objects.create(
            empresa=empresa,
            nomina_empleado=nomina,
            empleado=emp,
            periodo=periodo,
            tipo_documento='nomina',
            numero=1,
            prefijo='NE',
            numero_completo='NE0001',
            estado_dian='aceptado',
            fecha_generacion='2025-01-31 10:00:00',
            fecha_emision=date(vigencia.anio, 1, 31),
            fecha_inicio_pago=date(vigencia.anio, 1, 1),
            fecha_fin_pago=date(vigencia.anio, 1, 31),
        )

        svc = NominaElectronicaService(empresa_id=empresa.id, anio_vigencia=vigencia.anio)

        with patch.object(svc, 'enviar_documento') as mock_enviar:
            resumen = svc.enviar_pendientes()

        # El documento 'aceptado' NO debe haberse enviado
        assert mock_enviar.call_count == 0
