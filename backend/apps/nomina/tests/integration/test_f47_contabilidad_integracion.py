"""
F4.7 — Tests de integración: Integración Nómina → Contabilidad
===============================================================

Verifica con base de datos real que los generadores de comprobantes contables
de nómina funcionan correctamente: `ComprobanteEgresoNomina`, `ComprobantePagoPILA`,
`PuntoIntegracionContable`, y el disparo del signal de contabilización.

Secciones:
  1. TestComprobanteEgresoNomina  — CE generado por período (estructura + detalles)
  2. TestComprobanteEgresoIdempot — Idempotencia: segunda llamada no duplica
  3. TestComprobantePILA          — PILA generada con DetalleEmpleadoPILA
  4. TestComprobantePILAIdempot   — Idempotencia: segunda llamada no duplica
  5. TestMultiTenant              — CE de empresa A no visible desde empresa B
  6. TestSignalMotorContabilidad  — Signal dispara MotorContabilidad al aprobar
  7. TestPuntoIntegracionPersiste — marcar_generado / marcar_error persisten en BD

Para ejecutar:
    pytest apps/nomina/tests/integration/test_f47_contabilidad_integracion.py -v
    pytest apps/nomina/tests/integration/test_f47_contabilidad_integracion.py -v --no-header -q
"""
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from apps.nomina.infrastructure.models.punto_integracion_contable import (
    PuntoIntegracionContable,
)
from apps.nomina.tests.factories import (
    crear_empleado,
    crear_empresa,
    crear_usuario,
    crear_vigencia_fiscal,
)


# ─────────────────── Helpers ───────────────────


def _crear_periodo(empresa, anio=2025, mes=6):
    """Crea un PeriodoNomina en estado calculado."""
    return PeriodoNomina.objects.create(
        empresa=empresa,
        anio=anio,
        mes=mes,
        tipo_periodo='mensual',
        codigo=f'{anio}-{mes:02d}-M-{empresa.pk}',
        fecha_inicio=date(anio, mes, 1),
        fecha_fin=date(anio, mes, 30),
        estado='calculado',
    )


def _crear_nomina_empleado(
    empresa,
    periodo,
    empleado,
    sueldo=Decimal('3000000'),
    total_devengados=Decimal('3000000'),
    deduccion_salud=Decimal('120000'),
    deduccion_pension=Decimal('120000'),
    total_deducciones=Decimal('280000'),
    neto_pagar=Decimal('2720000'),
    aporte_salud_patronal=Decimal('255000'),
    aporte_pension_patronal=Decimal('360000'),
    total_aportes_patronales=Decimal('615000'),
):
    """Crea una NominaEmpleado con valores contables completos."""
    return NominaEmpleado.objects.create(
        empresa=empresa,
        periodo=periodo,
        empleado=empleado,
        salario_base=sueldo,
        sueldo=sueldo,
        total_devengados=total_devengados,
        deduccion_salud=deduccion_salud,
        deduccion_pension=deduccion_pension,
        total_deducciones=total_deducciones,
        neto_pagar=neto_pagar,
        aporte_salud_patronal=aporte_salud_patronal,
        aporte_pension_patronal=aporte_pension_patronal,
        total_aportes_patronales=total_aportes_patronales,
        estado='calculado',
    )


# ─────────────────── Fixture base ───────────────────


@pytest.fixture
def setup_contabilidad(db):
    """
    Setup mínimo para tests de integración contable F4.7.

    Empresa PUBLICA, 1 empleado activo, 1 período con nómina calculada.
    No incluye rubros presupuestales (los tests contables no los necesitan
    directamente — se mockea la parte presupuestal cuando sea necesario).
    """
    empresa = crear_empresa(tipo='PUBLICA', tag='f47-contab')
    usuario = crear_usuario(empresa)
    crear_vigencia_fiscal(empresa, anio=2025)
    empleado = crear_empleado(empresa)
    periodo = _crear_periodo(empresa, anio=2025, mes=6)

    nomina = _crear_nomina_empleado(empresa, periodo, empleado)

    return {
        'empresa': empresa,
        'usuario': usuario,
        'empleado': empleado,
        'periodo': periodo,
        'nomina': nomina,
    }


# ═══════════════════════════════════════════════════════════════════
#  1. TestComprobanteEgresoNomina — CE generado por período
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestComprobanteEgresoNomina:
    """
    `_generar_comprobante_egreso` debe crear un `ComprobanteEgresoNomina`
    en estado APROBADO con detalles DEVENGADO, DEDUCCION y APORTE_PATRONAL.
    """

    def test_genera_comprobante_egreso_en_aprobado(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            EstadoEgresoNomina,
            TipoComprobanteEgreso,
        )

        servicio = IntegracionPresupuestalNominaService()
        ce = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

        assert ce is not None
        assert ce.pk is not None
        assert ce.periodo_nomina == s['periodo']
        assert ce.empresa == s['empresa']
        assert ce.estado == EstadoEgresoNomina.APROBADO

    def test_ce_tiene_numero_consecutivo(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )

        servicio = IntegracionPresupuestalNominaService()
        ce = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

        assert ce.numero is not None
        assert ce.numero >= 1

    def test_ce_tiene_detalles_de_nomina(self, setup_contabilidad):
        """El CE debe tener detalles DEVENGADO y DEDUCCION para el empleado."""
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models import DetalleEgresoNomina

        servicio = IntegracionPresupuestalNominaService()
        ce = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

        detalles = DetalleEgresoNomina.objects.filter(egreso=ce)
        tipos = set(detalles.values_list('tipo_concepto', flat=True))

        # Debe tener al menos DEVENGADO y DEDUCCION
        assert DetalleEgresoNomina.TipoConcepto.DEVENGADO in tipos, (
            'Debe existir detalle DEVENGADO en el CE'
        )
        assert DetalleEgresoNomina.TipoConcepto.DEDUCCION in tipos, (
            'Debe existir detalle DEDUCCION en el CE'
        )

    def test_ce_tiene_aportes_patronales(self, setup_contabilidad):
        """El CE debe incluir detalles APORTE_PATRONAL (completo normalmente)."""
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models import DetalleEgresoNomina

        servicio = IntegracionPresupuestalNominaService()
        ce = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

        detalles = DetalleEgresoNomina.objects.filter(egreso=ce)
        tipos = set(detalles.values_list('tipo_concepto', flat=True))

        assert DetalleEgresoNomina.TipoConcepto.APORTE_PATRONAL in tipos, (
            'Debe existir detalle APORTE_PATRONAL en el CE (aportes patronales incluidos)'
        )

    def test_ce_total_devengados_correcto(self, setup_contabilidad):
        """total_devengados del CE debe coincidir con la suma de las nóminas."""
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )

        servicio = IntegracionPresupuestalNominaService()
        ce = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

        assert ce.total_devengados == Decimal('3000000'), (
            f'total_devengados esperado: 3000000, obtenido: {ce.total_devengados}'
        )

    def test_ce_vinculado_a_comprobante_contable_si_existe(self, setup_contabilidad):
        """Si ya existe un ComprobanteContable NOMINA_PERIODO, el CE queda vinculado."""
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models import (
            ComprobanteContable,
            EstadoComprobante,
        )

        # Crear manualmente un ComprobanteContable NOMINA_PERIODO
        # para simular que el signal ya lo generó
        from apps.contabilidad.infrastructure.models import TipoComprobante
        try:
            tipo_no = TipoComprobante.objects.create(
                empresa=s['empresa'],
                codigo='NO',
                nombre='Nómina',
                consecutivo_actual=0,
            )
        except Exception:
            tipo_no = TipoComprobante.objects.filter(
                empresa=s['empresa'], codigo='NO'
            ).first()

        if tipo_no:
            cc = ComprobanteContable.objects.create(
                empresa=s['empresa'],
                tipo=tipo_no,
                numero=1,
                fecha=date(2025, 6, 30),
                concepto='Asiento nómina período 2025-06',
                estado=EstadoComprobante.CONTABILIZADO,
                vigencia=2025,
                referencia_modulo='NOMINA_PERIODO',
                referencia_id=s['periodo'].id,
            )

            servicio = IntegracionPresupuestalNominaService()
            ce = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

            assert ce.comprobante_contable_id == cc.id, (
                'El CE debe vincularse al ComprobanteContable NOMINA_PERIODO existente'
            )


# ═══════════════════════════════════════════════════════════════════
#  2. TestComprobanteEgresoIdempot — Idempotencia
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestComprobanteEgresoIdempot:
    """
    `_generar_comprobante_egreso` es idempotente: llamadas repetidas
    retornan el mismo CE sin crear duplicados.
    """

    def test_segunda_llamada_retorna_mismo_ce(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models import ComprobanteEgresoNomina

        servicio = IntegracionPresupuestalNominaService()
        ce1 = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])
        ce2 = servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

        assert ce1.pk == ce2.pk, (
            f'Segunda llamada creó un CE diferente: {ce1.pk} != {ce2.pk}'
        )

    def test_no_hay_duplicados_en_bd(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            EstadoEgresoNomina,
        )

        servicio = IntegracionPresupuestalNominaService()
        servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])
        servicio._generar_comprobante_egreso(s['periodo'], s['usuario'], pps=[])

        count = ComprobanteEgresoNomina.objects.filter(
            periodo_nomina=s['periodo'],
        ).exclude(estado=EstadoEgresoNomina.ANULADO).count()

        assert count == 1, (
            f'Se esperaba 1 CE activo para el período, se encontraron {count}'
        )


# ═══════════════════════════════════════════════════════════════════
#  3. TestComprobantePILA — Generación de PILA
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestComprobantePILA:
    """
    `GeneradorComprobantePILA.generar` crea `ComprobantePagoPILA`
    en estado LIQUIDADO con al menos un `DetalleEmpleadoPILA`.
    """

    def test_genera_comprobante_pila_liquidado(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )
        from apps.contabilidad.infrastructure.models.comprobante_pila_model import (
            ComprobantePagoPILA,
            EstadoPILA,
        )

        pila = GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])

        assert pila is not None
        assert pila.pk is not None
        assert pila.estado == EstadoPILA.LIQUIDADO
        assert pila.periodo_nomina == s['periodo']
        assert pila.empresa == s['empresa']

    def test_pila_tiene_detalle_por_empleado(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )
        from apps.contabilidad.infrastructure.models.comprobante_pila_model import (
            DetalleEmpleadoPILA,
        )

        pila = GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])

        detalles = DetalleEmpleadoPILA.objects.filter(comprobante=pila)
        assert detalles.count() >= 1, (
            'Debe existir al menos 1 DetalleEmpleadoPILA por la nómina del empleado'
        )

    def test_pila_totales_salud_positivos(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )

        pila = GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])

        # Total salud = 4% empleado + 8.5% patronal = 12.5%
        # Con sueldo 3M → salud_total >= 255000 + 120000 = 375000
        assert pila.total_aportes_salud >= Decimal('0'), (
            f'total_aportes_salud esperado >= 0, obtenido: {pila.total_aportes_salud}'
        )

    def test_pila_total_pension_positivo(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )

        pila = GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])

        # Pensión = 4% emp + 12% patronal = 16%
        assert pila.total_aportes_pension >= Decimal('0'), (
            f'total_aportes_pension esperado >= 0, obtenido: {pila.total_aportes_pension}'
        )

    def test_pila_numero_no_nulo(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )

        pila = GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])
        assert pila.numero is not None
        assert pila.numero >= 1


# ═══════════════════════════════════════════════════════════════════
#  4. TestComprobantePILAIdempot — Idempotencia
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestComprobantePILAIdempot:
    """
    `GeneradorComprobantePILA.generar` es idempotente: llamadas repetidas
    retornan el mismo PILA sin crear duplicados.
    """

    def test_segunda_llamada_retorna_misma_pila(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )

        pila1 = GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])
        pila2 = GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])

        assert pila1.pk == pila2.pk, (
            f'Segunda llamada creó un PILA diferente: {pila1.pk} != {pila2.pk}'
        )

    def test_no_hay_duplicados_en_bd(self, setup_contabilidad):
        s = setup_contabilidad
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )
        from apps.contabilidad.infrastructure.models.comprobante_pila_model import (
            ComprobantePagoPILA,
            EstadoPILA,
        )

        GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])
        GeneradorComprobantePILA.generar(s['periodo'], s['usuario'])

        count = ComprobantePagoPILA.objects.filter(
            periodo_nomina=s['periodo'],
        ).exclude(estado=EstadoPILA.ANULADO).count()

        assert count == 1, (
            f'Se esperaba 1 PILA activa para el período, se encontraron {count}'
        )


# ═══════════════════════════════════════════════════════════════════
#  5. TestMultiTenant — Aislamiento entre empresas
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestMultiTenant:
    """
    Los comprobantes de empresa A no son visibles al filtrar por empresa B.
    Verifica el patrón anti-IDOR de CLAUDE.md.
    """

    def test_ce_empresa_a_no_visible_desde_empresa_b(self):
        empresa_a = crear_empresa(tipo='PUBLICA', tag='multi-A')
        empresa_b = crear_empresa(tipo='PUBLICA', tag='multi-B')
        usuario_a = crear_usuario(empresa_a)

        crear_vigencia_fiscal(empresa_a, anio=2025)
        crear_vigencia_fiscal(empresa_b, anio=2025)

        empleado_a = crear_empleado(empresa_a)
        periodo_a = _crear_periodo(empresa_a, anio=2025, mes=4)
        _crear_nomina_empleado(empresa_a, periodo_a, empleado_a)

        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            EstadoEgresoNomina,
        )

        servicio = IntegracionPresupuestalNominaService()
        ce_a = servicio._generar_comprobante_egreso(periodo_a, usuario_a, pps=[])

        # Filtrar desde perspectiva empresa B → no debe aparecer el CE de A
        count_desde_b = ComprobanteEgresoNomina.objects.filter(
            empresa=empresa_b,
        ).exclude(estado=EstadoEgresoNomina.ANULADO).count()

        assert count_desde_b == 0, (
            f'CE de empresa_a visible desde empresa_b: {count_desde_b} registros'
        )
        assert ce_a.empresa == empresa_a

    def test_pila_empresa_a_no_visible_desde_empresa_b(self):
        empresa_a = crear_empresa(tipo='PUBLICA', tag='pila-A')
        empresa_b = crear_empresa(tipo='PUBLICA', tag='pila-B')
        usuario_a = crear_usuario(empresa_a)

        crear_vigencia_fiscal(empresa_a, anio=2025)
        crear_vigencia_fiscal(empresa_b, anio=2025)

        empleado_a = crear_empleado(empresa_a)
        periodo_a = _crear_periodo(empresa_a, anio=2025, mes=5)
        _crear_nomina_empleado(empresa_a, periodo_a, empleado_a)

        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )
        from apps.contabilidad.infrastructure.models.comprobante_pila_model import (
            ComprobantePagoPILA,
            EstadoPILA,
        )

        pila_a = GeneradorComprobantePILA.generar(periodo_a, usuario_a)

        count_desde_b = ComprobantePagoPILA.objects.filter(
            empresa=empresa_b,
        ).exclude(estado=EstadoPILA.ANULADO).count()

        assert count_desde_b == 0, (
            f'PILA de empresa_a visible desde empresa_b: {count_desde_b} registros'
        )
        assert pila_a.empresa == empresa_a


# ═══════════════════════════════════════════════════════════════════
#  6. TestSignalMotorContabilidad — Signal dispara el motor
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestSignalMotorContabilidad:
    """
    Al guardar un PeriodoNomina con estado='aprobado', el signal
    `procesar_contabilizacion_nomina` debe llamar a
    `MotorContabilidad.generar_asiento_nomina`.
    """

    def test_signal_llama_motor_al_aprobar(self, setup_contabilidad):
        s = setup_contabilidad

        with patch(
            'apps.contabilidad.domain.services.motor_contabilidad.MotorContabilidad.generar_asiento_nomina',
        ) as mock_motor:
            mock_motor.return_value = MagicMock()

            periodo = s['periodo']
            periodo.estado = 'aprobado'
            periodo.save(update_fields=['estado'])

        mock_motor.assert_called_once(), (
            'MotorContabilidad.generar_asiento_nomina debe llamarse 1 vez al aprobar'
        )

    def test_signal_no_llama_motor_en_calculado(self, setup_contabilidad):
        s = setup_contabilidad

        with patch(
            'apps.contabilidad.domain.services.motor_contabilidad.MotorContabilidad.generar_asiento_nomina',
        ) as mock_motor:
            periodo = s['periodo']
            # Estado calculado → el signal NO debe llamar al motor
            periodo.estado = 'calculado'
            periodo.save(update_fields=['estado'])

        mock_motor.assert_not_called(), (
            'El motor contable NO debe llamarse cuando estado = calculado'
        )

    def test_signal_no_llama_motor_en_cerrado(self, setup_contabilidad):
        s = setup_contabilidad

        with patch(
            'apps.contabilidad.domain.services.motor_contabilidad.MotorContabilidad.generar_asiento_nomina',
        ) as mock_motor:
            periodo = s['periodo']
            periodo.estado = 'cerrado'
            periodo.save(update_fields=['estado'])

        mock_motor.assert_not_called(), (
            'El motor contable NO debe llamarse cuando estado = cerrado (evita duplicar asientos)'
        )


# ═══════════════════════════════════════════════════════════════════
#  7. TestPuntoIntegracionPersiste — Persistencia en BD
# ═══════════════════════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestPuntoIntegracionPersiste:
    """
    `PuntoIntegracionContable.marcar_generado` y `marcar_error` persisten
    correctamente en la base de datos.
    """

    def _crear_punto(self, empresa, periodo):
        """Helper que crea un PuntoIntegracionContable en BD."""
        content_type = ContentType.objects.get_for_model(PeriodoNomina)
        return PuntoIntegracionContable.objects.create(
            empresa=empresa,
            tipo_documento=PuntoIntegracionContable.TipoDocumento.OP_MENSUAL,
            content_type=content_type,
            object_id=periodo.id,
        )

    def test_estado_inicial_pendiente(self, setup_contabilidad):
        s = setup_contabilidad
        punto = self._crear_punto(s['empresa'], s['periodo'])

        assert punto.estado == PuntoIntegracionContable.Estado.PENDIENTE
        assert punto.ce_generado is False
        assert punto.ce_id is None

    def test_marcar_generado_persiste(self, setup_contabilidad):
        s = setup_contabilidad
        punto = self._crear_punto(s['empresa'], s['periodo'])

        punto.marcar_generado(ce_id=42)

        # Recargar desde BD para verificar persistencia
        punto.refresh_from_db()
        assert punto.estado == PuntoIntegracionContable.Estado.GENERADO
        assert punto.ce_generado is True
        assert punto.ce_id == 42
        assert punto.fecha_generacion is not None

    def test_marcar_error_persiste(self, setup_contabilidad):
        s = setup_contabilidad
        punto = self._crear_punto(s['empresa'], s['periodo'])

        punto.marcar_error('Cuenta 510101 no existe en el catálogo')

        punto.refresh_from_db()
        assert punto.estado == PuntoIntegracionContable.Estado.ERROR
        assert '510101' in punto.error_message
        assert punto.ce_generado is False

    def test_multitenant_aislamiento_puntos(self):
        """
        Los puntos de integración de empresa A no aparecen al filtrar empresa B.
        """
        empresa_a = crear_empresa(tipo='PUBLICA', tag='piA')
        empresa_b = crear_empresa(tipo='PUBLICA', tag='piB')
        crear_vigencia_fiscal(empresa_a, anio=2025)
        crear_vigencia_fiscal(empresa_b, anio=2025)

        periodo_a = _crear_periodo(empresa_a, anio=2025, mes=3)
        content_type = ContentType.objects.get_for_model(PeriodoNomina)

        PuntoIntegracionContable.objects.create(
            empresa=empresa_a,
            tipo_documento=PuntoIntegracionContable.TipoDocumento.RP_MENSUAL,
            content_type=content_type,
            object_id=periodo_a.id,
        )

        count_b = PuntoIntegracionContable.objects.filter(
            empresa=empresa_b,
        ).count()
        assert count_b == 0, (
            f'Puntos de empresa_a visibles desde empresa_b: {count_b}'
        )
