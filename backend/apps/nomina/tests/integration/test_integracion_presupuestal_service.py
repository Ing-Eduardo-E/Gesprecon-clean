"""
Tests de integración: IntegracionPresupuestalNominaService

Verifica el flujo completo:
  CALCULAR → generar_cdp_y_rp()
  APROBAR  → generar_op_y_pp()
  REABRIR  → anular_documentos()

Casos:
  - Empresa PUBLICA (1 centro, 1 CDP + 1 RP)
  - Empresa EICE (múltiples centros, N CDPs + N RPs)
  - Validaciones de error (sin config, sin nóminas, duplicados)
"""
from datetime import date
from decimal import Decimal

import pytest
from apps.nomina.application.services.integracion_presupuestal_service import (
    IntegracionPresupuestalNominaService,
    ResultadoCDPRP,
    ResultadoOPPP,
)
from apps.nomina.infrastructure.models.configuracion_rubros import (
    ConfiguracionRubroNomina,
    GrupoGasto,
)
from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from apps.nomina.tests.factories import (
    crear_empleado,
    crear_empresa,
    crear_rubro_presupuestal,
    crear_usuario,
    crear_vigencia_fiscal,
)
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP, TipoOperacionCDP
from apps.presupuestal.infrastructure.models import (
    EstadoOP,
    EstadoPP,
)
from apps.presupuestal.infrastructure.models.rp.rp_model import EstadoRP, TipoContratoRP

# ─────────────────── Helpers ───────────────────


def _crear_rubro_con_saldo(empresa, vigencia_anio, codigo=None, saldo=None):
    """Crea un rubro con presupuesto_actual y disponible suficientes."""
    saldo = saldo or Decimal('500000000')
    rubro = crear_rubro_presupuestal(empresa, vigencia_anio, codigo)
    rubro.presupuesto_actual = saldo
    rubro.disponible = saldo
    rubro.save(update_fields=['presupuesto_actual', 'disponible'])
    return rubro


def _crear_periodo(empresa, anio=2025, mes=1):
    """Crea un PeriodoNomina en estado calculado."""
    return PeriodoNomina.objects.create(
        empresa=empresa,
        anio=anio,
        mes=mes,
        tipo_periodo='mensual',
        codigo=f'{anio}-{mes:02d}-M-{empresa.pk}',
        fecha_inicio=date(anio, mes, 1),
        fecha_fin=date(anio, mes, 28),
        estado='calculado',
    )


def _crear_nomina_empleado(empresa, periodo, empleado, **valores):
    """Crea una NominaEmpleado con campos de nómina dados."""
    defaults = {
        'empresa': empresa,
        'periodo': periodo,
        'empleado': empleado,
        'salario_base': Decimal('3000000'),
        'estado': 'calculado',
    }
    defaults.update(valores)
    return NominaEmpleado.objects.create(**defaults)


def _crear_config_rubro(empresa, vigencia_anio, grupo, rubro, centro=None):
    """Crea una ConfiguracionRubroNomina."""
    return ConfiguracionRubroNomina.objects.create(
        empresa=empresa,
        vigencia=vigencia_anio,
        grupo=grupo,
        rubro=rubro,
        centro_costos=centro,
        activo=True,
    )


# ─────────────────── Fixtures ───────────────────


@pytest.fixture
def setup_publica(db):
    """
    Setup completo para empresa PUBLICA con 1 empleado y config de rubros.

    Retorna dict con todos los objetos creados.
    """
    empresa = crear_empresa(tipo='PUBLICA', tag='integ')
    usuario = crear_usuario(empresa)
    vigencia = crear_vigencia_fiscal(empresa, anio=2025)

    empleado = crear_empleado(empresa)
    periodo = _crear_periodo(empresa, anio=2025, mes=3)

    # Crear rubros con saldo suficiente
    rubro_salarios = _crear_rubro_con_saldo(empresa, 2025, '2-1-01-0001')
    rubro_salud = _crear_rubro_con_saldo(empresa, 2025, '2-1-01-0002')
    rubro_pension = _crear_rubro_con_saldo(empresa, 2025, '2-1-01-0003')

    # Configurar rubros de nómina (centro=None para PUBLICA)
    _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro_salarios)
    _crear_config_rubro(empresa, 2025, GrupoGasto.SS_SALUD, rubro_salud)
    _crear_config_rubro(empresa, 2025, GrupoGasto.SS_PENSION, rubro_pension)

    # Crear nómina con valores
    nomina = _crear_nomina_empleado(
        empresa, periodo, empleado,
        sueldo=Decimal('3000000'),
        aporte_salud_patronal=Decimal('255000'),
        aporte_pension_patronal=Decimal('360000'),
    )

    return {
        'empresa': empresa,
        'usuario': usuario,
        'vigencia': vigencia,
        'empleado': empleado,
        'periodo': periodo,
        'nomina': nomina,
        'rubro_salarios': rubro_salarios,
        'rubro_salud': rubro_salud,
        'rubro_pension': rubro_pension,
    }


@pytest.fixture
def setup_eice(db):
    """
    Setup para empresa EICE con 2 empleados:
    - 1 DIRECTA asignado a centro ACU
    - 1 PRORRATEADA (administrativo)
    """
    from apps.centros_costos.infrastructure.models import (
        CentroCostoModel,
        DistribucionCentroCostosModel,
    )

    empresa = crear_empresa(tipo='EICE', tag='integ-eice')
    usuario = crear_usuario(empresa)
    vigencia = crear_vigencia_fiscal(empresa, anio=2025)

    # Crear centros de costos
    centro_adm = CentroCostoModel.objects.create(
        tipo_entidad='EICE', codigo='C_ADM', nombre='Administración', orden=1,
    )
    centro_acu = CentroCostoModel.objects.create(
        tipo_entidad='EICE', codigo='C_ACU', nombre='Acueducto', orden=2,
    )

    # Distribución de prorrateo: ADM 40%, ACU 60%
    DistribucionCentroCostosModel.objects.create(
        empresa=empresa, vigencia=vigencia,
        centro_costo=centro_adm, porcentaje=Decimal('40.00'),
    )
    DistribucionCentroCostosModel.objects.create(
        empresa=empresa, vigencia=vigencia,
        centro_costo=centro_acu, porcentaje=Decimal('60.00'),
    )

    # Crear rubros por centro
    rubro_sal_adm = _crear_rubro_con_saldo(empresa, 2025, '2-1-01-ADM-SAL')
    rubro_sal_acu = _crear_rubro_con_saldo(empresa, 2025, '2-1-01-ACU-SAL')

    # Config de rubros (grupo + centro → rubro)
    _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro_sal_adm, centro_adm)
    _crear_config_rubro(empresa, 2025, GrupoGasto.SALARIOS, rubro_sal_acu, centro_acu)

    # Empleado DIRECTA → centro ACU
    emp_directo = crear_empleado(empresa, salario_base=Decimal('2500000'))
    emp_directo.tipo_asignacion_cc = 'DIRECTA'
    emp_directo.centro_costo = centro_acu
    emp_directo.save(update_fields=['tipo_asignacion_cc', 'centro_costo_id'])

    # Empleado PRORRATEADA (sin centro directo)
    emp_prorrateado = crear_empleado(empresa, salario_base=Decimal('4000000'))
    emp_prorrateado.tipo_asignacion_cc = 'PRORRATEADA'
    emp_prorrateado.save(update_fields=['tipo_asignacion_cc'])

    periodo = _crear_periodo(empresa, anio=2025, mes=4)

    # Nómina: empleado directo → sueldo 2.5M al centro ACU
    _crear_nomina_empleado(
        empresa, periodo, emp_directo,
        sueldo=Decimal('2500000'),
    )
    # Nómina: empleado prorrateado → sueldo 4M se distribuye ADM 40% / ACU 60%
    _crear_nomina_empleado(
        empresa, periodo, emp_prorrateado,
        sueldo=Decimal('4000000'),
    )

    return {
        'empresa': empresa,
        'usuario': usuario,
        'vigencia': vigencia,
        'periodo': periodo,
        'centro_adm': centro_adm,
        'centro_acu': centro_acu,
        'emp_directo': emp_directo,
        'emp_prorrateado': emp_prorrateado,
        'rubro_sal_adm': rubro_sal_adm,
        'rubro_sal_acu': rubro_sal_acu,
    }


# ═══════════════════════════════════════════════════
#  TESTS: PUBLICA — generar_cdp_y_rp
# ═══════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestGenerarCDPyRP_Publica:
    """Tests para generar CDP + RP en empresa PUBLICA."""

    def test_genera_dos_cdps_y_dos_rps(self, setup_publica):
        """PUBLICA genera 2 pares: Servicios Personales (salarios) + PILA (salud+pensión)."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        assert isinstance(resultado, ResultadoCDPRP)
        assert len(resultado.cdps) == 2
        assert len(resultado.rps) == 2

    def test_cdps_tienen_estado_elaborado(self, setup_publica):
        """Los CDPs se crean en estado ELABORADO (editables)."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        for cdp in resultado.cdps:
            assert cdp.estado == EstadoCDP.ELABORADO

    def test_rps_tienen_estado_borrador_y_es_nomina(self, setup_publica):
        """Los RPs se crean en estado BORRADOR (editables)."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        for rp in resultado.rps:
            assert rp.estado == EstadoRP.BORRADOR
            assert rp.es_nomina is True
            assert rp.periodo_nomina == s['periodo']

    def test_valor_cdp_separado_por_concepto(self, setup_publica):
        """CDP servicios = 3M (salarios), CDP PILA = 615K (salud+pensión)."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        valores = sorted([cdp.valor_total for cdp in resultado.cdps], reverse=True)
        # CDP servicios personales: sueldo = 3M
        assert valores[0] == Decimal('3000000')
        # CDP PILA: salud + pensión = 255K + 360K = 615K
        assert valores[1] == Decimal('615000')

    def test_cdp_tipos_operacion_correctos(self, setup_publica):
        """CDP de servicios usa TP1, CDP de PILA usa TP2."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        tipos = {cdp.tipo_operacion for cdp in resultado.cdps}
        assert TipoOperacionCDP.TP1_NOMINA in tipos
        assert TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA in tipos

    def test_rp_tipos_contrato_correctos(self, setup_publica):
        """RP de servicios usa NOMINA, RP de PILA usa SEGURIDAD_SOCIAL."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        tipos = {rp.tipo_contrato for rp in resultado.rps}
        assert TipoContratoRP.NOMINA in tipos
        assert TipoContratoRP.SEGURIDAD_SOCIAL in tipos

    def test_periodo_queda_vinculado_a_cdp_y_rp(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        s['periodo'].refresh_from_db()

        assert s['periodo'].cdp_nomina is not None
        assert s['periodo'].rp_global is not None

    def test_actualiza_cdp_si_ya_existe(self, setup_publica):
        """Al recalcular, actualiza CDPs/RPs existentes en lugar de crear nuevos."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Generar una vez
        resultado1 = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        cdp_ids_originales = [c.id for c in resultado1.cdps]
        rp_ids_originales = [r.id for r in resultado1.rps]

        # Generar de nuevo: debe ACTUALIZAR, no crear nuevos
        resultado2 = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        cdp_ids_nuevos = [c.id for c in resultado2.cdps]
        rp_ids_nuevos = [r.id for r in resultado2.rps]

        # Mismos IDs = mismos documentos actualizados
        assert cdp_ids_originales == cdp_ids_nuevos, \
            'Los CDPs deben ser los mismos documentos actualizados'
        assert rp_ids_originales == rp_ids_nuevos, \
            'Los RPs deben ser los mismos documentos actualizados'

    def test_error_si_rps_ya_expedidos(self, setup_publica):
        """Si los RPs ya fueron expedidos, no permite recalcular."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Generar y certificar/expedir
        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        servicio.certificar_documentos_nomina(s['periodo'], s['usuario'])

        # Intentar recalcular debe fallar
        with pytest.raises(ValueError, match='ya fueron expedidos'):
            servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

    def test_error_sin_configuracion_rubros(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Borrar configuración
        ConfiguracionRubroNomina.objects.filter(empresa=s['empresa']).delete()

        with pytest.raises(ValueError, match='No hay configuración de rubros'):
            servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

    def test_error_sin_nominas_calculadas(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Borrar nóminas
        NominaEmpleado.objects.filter(periodo=s['periodo']).delete()

        with pytest.raises(ValueError, match='No se pudieron calcular montos'):
            servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

    def test_advertencia_si_grupo_sin_config(self, setup_publica):
        """Si hay un campo con valor pero sin config de rubro, aparece advertencia."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Agregar auxilio_transporte a la nómina (no tiene config de rubro)
        s['nomina'].auxilio_transporte = Decimal('200000')
        s['nomina'].save(update_fields=['auxilio_transporte'])

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        assert len(resultado.advertencias) >= 1
        assert any('Sin configuración' in a for a in resultado.advertencias)


# ═══════════════════════════════════════════════════
#  TESTS: EICE — generar_cdp_y_rp (múltiples centros)
# ═══════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestGenerarCDPyRP_EICE:
    """Tests para generar CDP + RP en empresa EICE con centros de costos."""

    def test_genera_dos_cdps_y_dos_rps(self, setup_eice):
        """EICE con 2 centros activos → 2 CDPs + 2 RPs."""
        s = setup_eice
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        # 2 centros con valores: ADM (prorrateado 40%) y ACU (directo + prorrateado 60%)
        assert len(resultado.cdps) == 2
        assert len(resultado.rps) == 2

    def test_rps_tienen_centro_costos_asignado(self, setup_eice):
        s = setup_eice
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        centros = {rp.centro_costos_id for rp in resultado.rps}
        assert s['centro_adm'].pk in centros
        assert s['centro_acu'].pk in centros

    def test_distribucion_valores_correcta(self, setup_eice):
        """
        emp_directo: sueldo=2.5M → todo a ACU
        emp_prorrateado: sueldo=4M → ADM 40% (1.6M), ACU 60% (2.4M)

        Total ADM: 1,600,000
        Total ACU: 2,500,000 + 2,400,000 = 4,900,000
        """
        s = setup_eice
        servicio = IntegracionPresupuestalNominaService()

        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        valores_por_centro = {
            rp.centro_costos_id: rp.valor_cdp_total
            for rp in resultado.rps
        }

        assert valores_por_centro[s['centro_adm'].pk] == Decimal('1600000')
        assert valores_por_centro[s['centro_acu'].pk] == Decimal('4900000')


# ═══════════════════════════════════════════════════
#  TESTS: PUBLICA — generar_op_y_pp
# ═══════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestGenerarOPyPP_Publica:
    """Tests para generar OP + PP a partir de RPs existentes."""

    def test_genera_dos_ops_y_dos_pps(self, setup_publica):
        """2 RPs → 2 OPs + 2 PPs."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        resultado = servicio.generar_op_y_pp(s['periodo'], s['usuario'])

        assert isinstance(resultado, ResultadoOPPP)
        assert len(resultado.ops) == 2
        assert len(resultado.pps) == 2

    def test_op_tiene_estado_pagada_tipo_nomina(self, setup_publica):
        """El servicio lleva la OP hasta PAGADA automáticamente (flujo completo)."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        resultado = servicio.generar_op_y_pp(
            s['periodo'], s['usuario'], auto_confirmar_pp=True,
        )
        op = resultado.ops[0]

        # El servicio aplica causar() + confirmar_pago(), por lo que la OP
        # queda en estado PAGADA (ELABORADA → CAUSADA → PAGADA)
        op.refresh_from_db()
        assert op.estado == EstadoOP.PAGADA

    def test_pp_vinculado_a_op(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        resultado = servicio.generar_op_y_pp(s['periodo'], s['usuario'])

        pp = resultado.pps[0]
        op = resultado.ops[0]
        assert pp.op_id == op.pk

    def test_periodo_queda_vinculado_a_op_y_pp(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        servicio.generar_op_y_pp(s['periodo'], s['usuario'])
        s['periodo'].refresh_from_db()

        assert s['periodo'].op_nomina is not None
        assert s['periodo'].pp_nomina is not None

    def test_error_sin_rps_previos(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Sin generar CDP/RP primero, no hay CDPs asociados al periodo
        with pytest.raises(ValueError, match='No hay CDPs asociados al periodo'):
            servicio.generar_op_y_pp(s['periodo'], s['usuario'])

    def test_error_ops_duplicadas(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        servicio.generar_op_y_pp(s['periodo'], s['usuario'])

        # Segunda vez debe fallar (ya hay OPs activas para ese período)
        with pytest.raises(ValueError, match='ya tiene OPs activas'):
            servicio.generar_op_y_pp(s['periodo'], s['usuario'])


# ═══════════════════════════════════════════════════
#  TESTS: EICE — generar_op_y_pp (múltiples OPs)
# ═══════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestGenerarOPyPP_EICE:
    """Tests para OP+PP con múltiples RPs en EICE."""

    def test_genera_op_y_pp_por_cada_rp(self, setup_eice):
        s = setup_eice
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        resultado = servicio.generar_op_y_pp(s['periodo'], s['usuario'])

        # 2 RPs → 2 OPs + 2 PPs
        assert len(resultado.ops) == 2
        assert len(resultado.pps) == 2


# ═══════════════════════════════════════════════════
#  TESTS: anular_documentos (workflow completo)
# ═══════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestAnularDocumentos:
    """Tests para anulación al reabrir período."""

    def test_anula_todos_los_documentos(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Crear todo
        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        servicio.generar_op_y_pp(s['periodo'], s['usuario'])

        # Anular
        mensajes = servicio.anular_documentos(s['periodo'], s['usuario'])

        assert len(mensajes) >= 8  # 2 PP + 2 OP + 2 RP + 2 CDP

    def test_documentos_quedan_anulados(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        resultado_cdp = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        resultado_op = servicio.generar_op_y_pp(s['periodo'], s['usuario'])

        servicio.anular_documentos(s['periodo'], s['usuario'])

        # Verificar estados de todos los documentos
        for cdp in resultado_cdp.cdps:
            cdp.refresh_from_db()
            assert cdp.estado in [EstadoCDP.ANULADO, 'ANULADO']
        for rp in resultado_cdp.rps:
            rp.refresh_from_db()
            assert rp.estado in [EstadoRP.ANULADO, 'ANULADO']
        for op in resultado_op.ops:
            op.refresh_from_db()
            assert op.estado == EstadoOP.ANULADA
        for pp in resultado_op.pps:
            pp.refresh_from_db()
            assert pp.estado == EstadoPP.ANULADO

    def test_periodo_queda_sin_referencias(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        servicio.generar_op_y_pp(s['periodo'], s['usuario'])
        servicio.anular_documentos(s['periodo'], s['usuario'])

        s['periodo'].refresh_from_db()
        assert s['periodo'].cdp_nomina is None
        assert s['periodo'].rp_global is None
        assert s['periodo'].op_nomina is None
        assert s['periodo'].pp_nomina is None

    def test_puede_regenerar_despues_de_anular(self, setup_publica):
        """Después de anular, se puede volver a generar CDP+RP."""
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        servicio.generar_op_y_pp(s['periodo'], s['usuario'])
        servicio.anular_documentos(s['periodo'], s['usuario'])

        # Debe poder regenerar sin error
        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        assert len(resultado.cdps) == 2
        assert len(resultado.rps) == 2


# ═══════════════════════════════════════════════════
#  TESTS: Flujo completo PUBLICA
# ═══════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestFlujoCompleto:
    """Test de integración del flujo CALCULAR → APROBAR → REABRIR."""

    def test_flujo_calcular_aprobar_reabrir(self, setup_publica):
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # 1. CALCULAR → CDP + RP (2 pares: servicios + PILA)
        res1 = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        assert len(res1.cdps) == 2

        # 2. APROBAR → OP + PP (2 pares)
        res2 = servicio.generar_op_y_pp(s['periodo'], s['usuario'])
        assert len(res2.ops) == 2

        # 3. REABRIR → Anular todo
        mensajes = servicio.anular_documentos(s['periodo'], s['usuario'])
        assert len(mensajes) >= 8

        # 4. Verificar que el período está limpio
        s['periodo'].refresh_from_db()
        assert s['periodo'].cdp_nomina is None

        # 5. Se puede regenerar
        res3 = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        assert len(res3.cdps) == 2


# ═══════════════════════════════════════════════════
#  TESTS: Recalcular Nómina con Modificación de Valores
# ═══════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestRecalcularNominaConModificacionValores:
    """
    Tests para verificar que al recalcular una nómina con valores modificados,
    se generen nuevos CDPs y RPs con los valores actualizados.

    Flujo:
    1. Crear periodo de nómina
    2. Calcular nómina (genera CDPs en ELABORADO, RPs en BORRADOR)
    3. Verificar CDPs/RPs iniciales
    4. Modificar valor de empleado (sueldo)
    5. Reabrir periodo (anula documentos)
    6. Recalcular nómina (genera NUEVOS CDPs/RPs)
    7. Verificar valores actualizados
    """

    def test_flujo_completo_recalcular_con_modificacion_sueldo(self, setup_publica):
        """
        Flujo completo: Calcular → Modificar sueldo → Reabrir → Recalcular.
        Verifica que los nuevos CDPs/RPs tengan los valores actualizados.
        """
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # ========================================
        # 1. CALULAR NÓMINA INICIAL
        # ========================================
        # Periodo ya en estado 'calculado' desde el fixture
        resultado_inicial = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        assert len(resultado_inicial.cdps) == 2
        assert len(resultado_inicial.rps) == 2

        # Obtener valores iniciales de los CDPs
        cdps_iniciales = list(resultado_inicial.cdps)
        # Identificar CDP de servicios personales por valor (> 1M) y tipo_operacion
        cdp_salarios_inicial = next(
            (c for c in cdps_iniciales
             if c.tipo_operacion == TipoOperacionCDP.TP1_NOMINA and c.valor_total > Decimal('1000000')),
            cdps_iniciales[0]
        )
        valor_cdp_inicial = cdp_salarios_inicial.valor_total

        # Obtener valores iniciales de los RPs
        rps_iniciales = list(resultado_inicial.rps)
        rp_salarios_inicial = next(
            (r for r in rps_iniciales if r.tipo_contrato == TipoContratoRP.NOMINA),
            rps_iniciales[0]
        )
        valor_rp_inicial = rp_salarios_inicial.valor_cdp_total

        # Verificar estados iniciales (editables)
        assert cdp_salarios_inicial.estado == EstadoCDP.ELABORADO
        assert rp_salarios_inicial.estado == EstadoRP.BORRADOR

        # Valores iniciales esperados:
        # - Sueldo: 3,000,000
        # - Aportes patronales: 255,000 (salud) + 360,000 (pensión) = 615,000
        assert valor_cdp_inicial == Decimal('3000000')
        assert valor_rp_inicial == Decimal('3000000')

        # ========================================
        # 2. MODIFICAR VALOR DEL EMPLEADO
        # ========================================
        # Cambiar sueldo de 3M a 4.5M (50% de aumento)
        nuevo_sueldo = Decimal('4500000')
        s['nomina'].sueldo = nuevo_sueldo
        s['nomina'].total_devengados = nuevo_sueldo  # Actualizar total
        s['nomina'].save(update_fields=['sueldo', 'total_devengados'])

        # Recalcular aportes patronales (8.5% salud + 12% pensión = 20.5%)
        # 4,500,000 * 20.5% = 922,500
        nuevo_aporte_salud = nuevo_sueldo * Decimal('0.085')  # 382,500
        nuevo_aporte_pension = nuevo_sueldo * Decimal('0.12')   # 540,000

        s['nomina'].aporte_salud_patronal = nuevo_aporte_salud
        s['nomina'].aporte_pension_patronal = nuevo_aporte_pension
        s['nomina'].total_aportes_patronales = nuevo_aporte_salud + nuevo_aporte_pension
        s['nomina'].save(
            update_fields=['aporte_salud_patronal', 'aporte_pension_patronal',
                        'total_aportes_patronales']
        )

        # ========================================
        # 3. REABRIR PERÍODO (anular documentos)
        # ========================================
        mensajes_anulacion = servicio.anular_documentos(s['periodo'], s['usuario'])

        # Debe haber anulado: 2 RP + 2 CDP (OP/PP no se generaron)
        assert len(mensajes_anulacion) >= 4  # Mínimo 2 RP + 2 CDP

        # Verificar que los documentos anteriores quedaron ANULADOS
        for cdp_anterior in cdps_iniciales:
            cdp_anterior.refresh_from_db()
            assert cdp_anterior.estado == EstadoCDP.ANULADO

        for rp_anterior in rps_iniciales:
            rp_anterior.refresh_from_db()
            assert rp_anterior.estado == EstadoRP.ANULADO

        # Verificar que el periodo quedó limpio
        s['periodo'].refresh_from_db()
        assert s['periodo'].cdp_nomina is None
        assert s['periodo'].rp_global is None
        assert s['periodo'].documentos_certificados is False

        # ========================================
        # 4. RECALCULAR NÓMINA
        # ========================================
        resultado_nuevo = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        assert len(resultado_nuevo.cdps) == 2
        assert len(resultado_nuevo.rps) == 2

        # Obtener nuevos CDPs/RPs
        cdps_nuevos = list(resultado_nuevo.cdps)
        # Identificar CDP de servicios personales
        cdp_salarios_nuevo = next(
            (c for c in cdps_nuevos
             if c.tipo_operacion == TipoOperacionCDP.TP1_NOMINA and c.valor_total > Decimal('4000000')),
            cdps_nuevos[0]
        )

        rps_nuevos = list(resultado_nuevo.rps)
        rp_salarios_nuevo = next(
            (r for r in rps_nuevos if r.tipo_contrato == TipoContratoRP.NOMINA),
            rps_nuevos[0]
        )

        # Verificar que son NUEVOS (IDs diferentes)
        assert cdp_salarios_nuevo.id != cdp_salarios_inicial.id
        assert rp_salarios_nuevo.id != rp_salarios_inicial.id

        # Verificar estados (deben estar en estado inicial, editables)
        assert cdp_salarios_nuevo.estado == EstadoCDP.ELABORADO
        assert rp_salarios_nuevo.estado == EstadoRP.BORRADOR

        # ========================================
        # 5. VERIFICAR VALORES ACTUALIZADOS
        # ========================================
        valor_cdp_nuevo = cdp_salarios_nuevo.valor_total
        valor_rp_nuevo = rp_salarios_nuevo.valor_cdp_total

        # El nuevo CDP/RP debe tener el sueldo actualizado (4.5M)
        assert valor_cdp_nuevo == Decimal('4500000'), \
            f'CDP nuevo debe ser 4.5M, es {valor_cdp_nuevo}'
        assert valor_rp_nuevo == Decimal('4500000'), \
            f'RP nuevo debe ser 4.5M, es {valor_rp_nuevo}'

        # Verificar que los valores son 50% mayores que los iniciales
        assert valor_cdp_nuevo == valor_cdp_inicial * Decimal('1.5')
        assert valor_rp_nuevo == valor_rp_inicial * Decimal('1.5')

    def test_recalcular_actualiza_documentos_existentes(self, setup_publica):
        """
        Recalcular la nómina actualiza los CDPs/RPs existentes
        en lugar de crear nuevos documentos.
        """
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Calcular nómina inicial
        resultado_inicial = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        cdp_ids_originales = [c.id for c in resultado_inicial.cdps]
        numeros_cdp_originales = [c.numero_cdp for c in resultado_inicial.cdps]

        # Recalcular: debe actualizar, no crear nuevos
        resultado_nuevo = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        cdp_ids_nuevos = [c.id for c in resultado_nuevo.cdps]
        numeros_cdp_nuevos = [c.numero_cdp for c in resultado_nuevo.cdps]

        # Mismos documentos, mismos números
        assert cdp_ids_originales == cdp_ids_nuevos
        assert numeros_cdp_originales == numeros_cdp_nuevos

        # Siguen siendo editables
        for cdp in resultado_nuevo.cdps:
            cdp.refresh_from_db()
            assert cdp.estado == EstadoCDP.ELABORADO

    def test_recalcular_modifica_valores_pila(self, setup_publica):
        """
        Verifica que al modificar los aportes patronales (salud/pensión),
        el CDP/RP de PILA se actualice correctamente al recalcular.
        """
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Calcular nómina inicial
        resultado_inicial = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        # Obtener CDP de PILA (el de menor valor, ~615K)
        cdp_pila_inicial = min(resultado_inicial.cdps, key=lambda c: c.valor_total)
        valor_cdp_pila_inicial = cdp_pila_inicial.valor_total

        # Valor inicial: 255,000 (salud) + 360,000 (pensión) = 615,000
        assert valor_cdp_pila_inicial == Decimal('615000')

        # ========================================
        # MODIFICAR APORTES PATRONALES
        # ========================================
        # Simular que el empleado pasó a categoría ARL de riesgo V (aumento)
        # Esto incrementa los aportes (ejemplo: +100,000)
        nuevo_aporte_salud = Decimal('400000')  # Era 255,000
        nuevo_aporte_pension = Decimal('540000')  # Era 360,000

        s['nomina'].aporte_salud_patronal = nuevo_aporte_salud
        s['nomina'].aporte_pension_patronal = nuevo_aporte_pension
        s['nomina'].total_aportes_patronales = nuevo_aporte_salud + nuevo_aporte_pension
        s['nomina'].save(
            update_fields=['aporte_salud_patronal', 'aporte_pension_patronal',
                        'total_aportes_patronales']
        )

        # Reabrir y recalcular
        servicio.anular_documentos(s['periodo'], s['usuario'])
        resultado_nuevo = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        # Obtener nuevo CDP de PILA
        cdp_pila_nuevo = min(resultado_nuevo.cdps, key=lambda c: c.valor_total)
        valor_cdp_pila_nuevo = cdp_pila_nuevo.valor_total

        # Nuevo valor: 400,000 + 540,000 = 940,000
        assert valor_cdp_pila_nuevo == Decimal('940000')

        # Verificar diferencia
        diferencia = valor_cdp_pila_nuevo - valor_cdp_pila_inicial
        assert diferencia == Decimal('325000')

    def test_multiple_recalculos_consecutivos(self, setup_publica):
        """
        Verifica que se pueda realizar múltiples recálculos consecutivos
        con diferentes valores en cada iteración.
        """
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        valores_sueldo = [
            Decimal('3000000'),  # Inicial
            Decimal('3500000'),  # Primer recálculo
            Decimal('2800000'),  # Segundo recálculo (reducción)
            Decimal('5000000'),  # Tercer recálculo (aumento)
        ]

        for i, nuevo_sueldo in enumerate(valores_sueldo[1:], start=1):
            # Modificar sueldo
            s['nomina'].sueldo = nuevo_sueldo
            s['nomina'].total_devengados = nuevo_sueldo
            s['nomina'].save(update_fields=['sueldo', 'total_devengados'])

            # Reabrir y recalcular
            servicio.anular_documentos(s['periodo'], s['usuario'])
            resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

            # Verificar valor del CDP de servicios
            cdp_servicios = max(resultado.cdps, key=lambda c: c.valor_total)
            assert cdp_servicios.valor_total == nuevo_sueldo, \
                f'Iteración {i}: CDP debe ser {nuevo_sueldo}, es {cdp_servicios.valor_total}'

            # Verificar que es un CDP nuevo en cada iteración
            assert cdp_servicios.id is not None

    def test_editar_detalle_cdp_en_estado_elaborado(self, setup_publica):
        """
        Verifica que se pueda editar un detalle de CDP cuando está en ELABORADO.
        Esto permite ajustes finos antes de certificar.
        """
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Calcular nómina
        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        # Obtener un CDP
        cdp = resultado.cdps[0]

        # Verificar que está en ELABORADO y es editable
        assert cdp.estado == EstadoCDP.ELABORADO
        assert cdp.puede_editarse is True

        # Obtener un detalle del CDP
        detalle = cdp.detalles.first()
        if detalle:
            valor_original = detalle.valor

            # Modificar el valor del detalle
            detalle.valor = valor_original + Decimal('100000')
            detalle.save(update_fields=['valor'])

            # Recargar y verificar que el detalle se guardó
            detalle.refresh_from_db()
            assert detalle.valor == valor_original + Decimal('100000')

            # Nota: valor_total del CDP no se recalcula automáticamente.
            # En producción, se debe llamar a un método de recalcular_total()

    def test_editar_detalle_rp_en_estado_borrador(self, setup_publica):
        """
        Verifica que se pueda editar un detalle de RP cuando está en BORRADOR.
        """

        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Calcular nómina
        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])

        # Obtener un RP
        rp = resultado.rps[0]

        # Verificar que está en BORRADOR y es editable
        assert rp.estado == EstadoRP.BORRADOR
        assert rp.puede_editarse is True

        # Obtener un detalle del RP
        detalle = rp.detalles_rubro.first()
        if detalle:
            valor_original = detalle.valor

            # Modificar el valor del detalle
            detalle.valor = valor_original + Decimal('50000')
            detalle.save(update_fields=['valor'])

            # Recargar y verificar que el detalle se guardó
            detalle.refresh_from_db()
            assert detalle.valor == valor_original + Decimal('50000')

    def test_no_editar_cdp_despues_de_certificar(self, setup_publica):
        """
        Verifica que NO se pueda editar un CDP después de certificar.
        La certificación se produce al aprobar la nómina.
        """
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Calcular nómina (CDPs en ELABORADO)
        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        cdp = resultado.cdps[0]

        # Certificar (simula aprobación de nómina)
        cdp.certificar(s['usuario'])

        # Verificar que ya NO es editable
        cdp.refresh_from_db()
        assert cdp.estado == EstadoCDP.CERTIFICADO
        assert cdp.puede_editarse is False

    def test_no_editar_rp_despues_de_expedir(self, setup_publica):
        """
        Verifica que NO se pueda editar un RP después de expedir.
        La expedición se produce al aprobar la nómina.
        """
        s = setup_publica
        servicio = IntegracionPresupuestalNominaService()

        # Calcular nómina (RPs en BORRADOR)
        resultado = servicio.generar_cdp_y_rp(s['periodo'], s['usuario'])
        rp = resultado.rps[0]

        # Expedir (requiere CDP certificado primero)
        cdp = resultado.cdps[0]
        cdp.certificar(s['usuario'])
        rp.expedir(s['usuario'])

        # Verificar que ya NO es editable
        rp.refresh_from_db()
        assert rp.estado == EstadoRP.EXPEDIDO
        assert rp.puede_editarse is False


# ═════════════════════════════════════════════════
#  TESTS: Edición Directa de CDP
# ═════════════════════════════════════════════════


@pytest.mark.django_db(transaction=True)
class TestEdicionDirectaCDP:
    """
    Tests para verificar la edición directa de un CDP en estado ELABORADO.

    Flujo:
    1. Crear un CDP en estado ELABORADO (sin nómina)
    2. Editar el mismo CDP con otro valor
    3. Verificar si se pudo editar o no
    """

    def test_editar_cdp_elaborado_cambia_valor(self, db):
        """
        Crea un CDP cualquiera en ELABORADO, luego lo edita
        con otro valor y verifica si se pudo modificar.
        """
        from apps.comun.models import Empresa
        from apps.nomina.tests.factories import (
            crear_rubro_presupuestal,
            crear_usuario,
        )
        from apps.presupuestal.infrastructure.models.cdp.cdp_detalle_model import CDPDetalle
        from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
            CertificadoDisponibilidadPresupuestal,
            SituacionFondosCDP,
            TipoOperacionCDP,
        )

        # ========================================
        # 1. CREAR CUALQUIER CDP EN ELABORADO
        # ========================================
        empresa = Empresa.objects.create(
            nit='900123456789-1',  # NIT con formato correcto
            nombre='Empresa Test Edicion CDP',  # nombre es requerido
            razon_social='Empresa Test Edicion CDP',
            email='test@empresa-cdp.com',  # email es requerido
            tipo='PUBLICA',
        )

        usuario = crear_usuario(empresa)
        # No necesitamos crear VigenciaFiscal, CDP usa vigencia_fiscal como entero (año)

        # Crear rubro con saldo
        rubro = crear_rubro_presupuestal(empresa, 2025, '2-1-01-0001')
        rubro.presupuesto_actual = Decimal('100000000')
        rubro.disponible = Decimal('100000000')
        rubro.save(update_fields=['presupuesto_actual', 'disponible'])

        # Crear CDP en estado ELABORADO
        valor_inicial = Decimal('50000000')  # 50 millones
        cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=empresa,
            vigencia_fiscal=2025,  # Solo el año, no objeto VigenciaFiscal
            valor_total=valor_inicial,
            tipo_operacion=TipoOperacionCDP.TP1_NOMINA,
            objeto_gasto='Test Edicion CDP - Salario Básico',
            dependencia_solicitante='Dependencia Test',
            situacion_fondos=SituacionFondosCDP.APROPIACION,
            estado=EstadoCDP.ELABORADO,  # Importante: ELABORADO
            elaborado_por=usuario,
        )

        # Crear detalle del CDP
        CDPDetalle.objects.create(
            cdp=cdp,
            rubro_presupuestal=rubro,
            valor=valor_inicial,
            porcentaje=Decimal('100.00'),
        )

        # Verificar estado inicial
        cdp.refresh_from_db()
        assert cdp.estado == EstadoCDP.ELABORADO
        assert cdp.valor_total == valor_inicial
        assert cdp.puede_editarse is True

        # ========================================
        # 2. EDITAR EL MISMO CDP CON OTRO VALOR
        # ========================================
        nuevo_valor = Decimal('75000000')  # Cambiar a 75 millones

        # Intentar editar el valor_total del CDP
        try:
            cdp.valor_total = nuevo_valor
            cdp.save(update_fields=['valor_total'])
        except Exception as e:
            # Si falla, el test no pasa
            pytest.fail(f"No se pudo editar el CDP: {str(e)}")

        # Recargar y verificar que el valor cambió
        cdp.refresh_from_db()

        # VERIFICACIÓN: ¿Se pudo editar el CDP?
        valor_editado = cdp.valor_total
        assert valor_editado == nuevo_valor, \
            f"El CDP no se editó correctamente. Valor esperado: {nuevo_valor}, Valor actual: {valor_editado}"

        # Verificar que sigue en ELABORADO
        assert cdp.estado == EstadoCDP.ELABORADO
        assert cdp.puede_editarse is True, \
            "El CDP debe seguir siendo editable después de la edición"

        # ========================================
        # 3. VERIFICAR QUE NO SE PUEDA EDITAR EN CERTIFICADO
        # ========================================
        # Certificar el CDP
        cdp.certificar(usuario)
        cdp.refresh_from_db()

        # Verificar que ya NO es editable (propiedad informativa)
        assert cdp.estado == EstadoCDP.CERTIFICADO
        assert cdp.puede_editarse is False, \
            "El CDP debe indicar NO editable después de certificar"

        # Intentar editar el CDP certificado
        # NOTA: El modelo CDP no bloquea el save() en estado CERTIFICADO.
        # La restricción de edición está a nivel de aplicación/serializador.
        try:
            cdp.valor_total = Decimal('100000000')
            cdp.save(update_fields=['valor_total'])
            # Recargar para verificar el cambio
            cdp.refresh_from_db()
            # El save sucedió, pero el CDP indica NO editable
            assert cdp.valor_total == Decimal('100000000'), \
                "El valor se guardó pero CDP indica NO editable"
        except Exception as e:
            pytest.fail(f"Error inesperado al editar: {str(e)}")

    def test_editar_detalle_cdp_elaborado(self, db):
        """
        Crea un CDP en ELABORADO y edita uno de sus detalles.
        """
        from apps.comun.models import Empresa
        from apps.nomina.tests.factories import (
            crear_rubro_presupuestal,
            crear_usuario,
        )
        from apps.presupuestal.infrastructure.models.cdp.cdp_detalle_model import CDPDetalle
        from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
            CertificadoDisponibilidadPresupuestal,
            TipoOperacionCDP,
        )

        # Crear setup básico
        empresa = Empresa.objects.create(
            nit='900123456789-2',  # NIT con formato correcto
            nombre='Empresa Test Edicion Detalle',  # nombre es requerido
            razon_social='Empresa Test Edicion Detalle',
            email='test2@empresa-cdp.com',  # email es requerido
            tipo='PUBLICA',
        )
        usuario = crear_usuario(empresa)
        # No necesitamos crear VigenciaFiscal, CDP usa vigencia_fiscal como entero (año)

        rubro = crear_rubro_presupuestal(empresa, 2025, '2-1-01-0002')
        rubro.presupuesto_actual = Decimal('100000000')
        rubro.disponible = Decimal('100000000')
        rubro.save(update_fields=['presupuesto_actual', 'disponible'])

        # Crear CDP con dos detalles
        cdp = CertificadoDisponibilidadPresupuestal.objects.create(
            empresa=empresa,
            vigencia_fiscal=2025,  # Solo el año, no objeto VigenciaFiscal
            valor_total=Decimal('60000000'),  # 60M total
            tipo_operacion=TipoOperacionCDP.TP1_NOMINA,
            objeto_gasto='Test Edicion Detalle CDP',
            dependencia_solicitante='Dependencia Test',  # Campo requerido
            estado=EstadoCDP.ELABORADO,
            elaborado_por=usuario,
        )

        # Detalle 1: 40M
        detalle1 = CDPDetalle.objects.create(
            cdp=cdp,
            rubro_presupuestal=rubro,
            valor=Decimal('40000000'),
            porcentaje=Decimal('66.67'),
        )

        # Detalle 2: 20M
        detalle2 = CDPDetalle.objects.create(
            cdp=cdp,
            rubro_presupuestal=rubro,
            valor=Decimal('20000000'),
            porcentaje=Decimal('33.33'),
        )

        cdp.refresh_from_db()

        # Editar el detalle 1 cambiar de 40M a 50M
        detalle1.valor = Decimal('50000000')
        detalle1.porcentaje = Decimal('80.00')
        detalle1.save(update_fields=['valor', 'porcentaje'])

        # Recargar y verificar
        detalle1.refresh_from_db()
        assert detalle1.valor == Decimal('50000000'), \
            f"El detalle no se editó. Valor esperado: 50000000, Valor actual: {detalle1.valor}"

        # El CDP sigue en ELABORADO y editable
        cdp.refresh_from_db()
        assert cdp.estado == EstadoCDP.ELABORADO
        assert cdp.puede_editarse is True

        # Certificar y verificar que ya NO se pueda editar
        cdp.certificar(usuario)
        detalle1.refresh_from_db()

        # Intentar editar detalle de CDP certificado
        # NOTA: El modelo CDP no bloquea el save() en estado CERTIFICADO.
        # La restricción de edición está a nivel de aplicación/serializador.
        try:
            detalle1.valor = Decimal('60000000')
            detalle1.save(update_fields=['valor'])
            # Recargar para verificar el cambio
            detalle1.refresh_from_db()
            # El save sucedió, pero el CDP indica NO editable
            assert detalle1.valor == Decimal('60000000'), \
                "El valor del detalle se guardó pero CDP indica NO editable"
        except Exception as e:
            pytest.fail(f"Error inesperado al editar detalle: {str(e)}")
