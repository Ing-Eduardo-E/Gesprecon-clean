"""
Tests unitarios: Generación de documentos presupuestales TP1 y TP2

Verifica el comportamiento específico de la clasificación y generación de
documentos presupuestales separados por tipo de gasto:

  TP1 — Servicios Personales (TipoOperacionCDP.TP1_NOMINA):
        salarios, horas extras, auxilio transporte, prestaciones sociales
        → CDP tipo TP1 + RP tipo NOMINA

  TP2 — Contribuciones PILA (TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA):
        salud patronal, pensión patronal, ARL, SENA, ICBF, Caja, ESAP, MEN
        → CDP tipo TP2 + RP tipo SEGURIDAD_SOCIAL

Estructura:
  Sección 1  — Pruebas puras (sin DB): clasificación, mapeo, sets
  Sección 2  — Pruebas con DB: generación TP1
  Sección 3  — Pruebas con DB: generación TP2
  Sección 4  — Pruebas de segregación (TP1 no contamina TP2 y viceversa)
  Sección 5  — Casos borde y detalles de documentos

Para ejecutar solo estos tests:
    pytest apps/nomina/tests/unit/test_tp1_tp2_documentos_presupuestales.py -v
"""
from datetime import date
from decimal import Decimal

import pytest
from apps.nomina.application.services.integracion_presupuestal_service import (
    _PARES_CONCEPTO,
    CAMPO_A_GRUPO,
    GRUPOS_CONTRIBUCIONES_PILA,
    GRUPOS_SERVICIOS_PERSONALES,
    IntegracionPresupuestalNominaService,
    ResultadoCDPRP,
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
from apps.presupuestal.domain.value_objects.estados_cdp import (
    EstadoCDP,
    SituacionFondosCDP,
    TipoOperacionCDP,
)
from apps.presupuestal.infrastructure.models import (
    CDPDetalle,
    CertificadoDisponibilidadPresupuestal,
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
)
from apps.presupuestal.infrastructure.models.rp.rp_model import (
    EstadoRP,
    TipoContratoRP,
)

# ═════════════════════════════════════════════════════════════════════
#  HELPERS COMPARTIDOS
# ═════════════════════════════════════════════════════════════════════

def _rubro(empresa, anio, codigo=None, saldo=Decimal('500000000')):
    """Crea un rubro con disponible suficiente."""
    r = crear_rubro_presupuestal(empresa, anio, codigo)
    r.presupuesto_actual = saldo
    r.disponible = saldo
    r.save(update_fields=['presupuesto_actual', 'disponible'])
    return r


def _periodo(empresa, anio=2025, mes=1):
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


def _nomina(empresa, periodo, empleado, **valores):
    defaults = {
        'empresa': empresa,
        'periodo': periodo,
        'empleado': empleado,
        'salario_base': Decimal('3000000'),
        'estado': 'calculado',
    }
    defaults.update(valores)
    return NominaEmpleado.objects.create(**defaults)


def _config(empresa, anio, grupo, rubro, centro=None):
    return ConfiguracionRubroNomina.objects.create(
        empresa=empresa,
        vigencia=anio,
        grupo=grupo,
        rubro=rubro,
        centro_costos=centro,
        activo=True,
    )


def _tp1_cdp(resultado: ResultadoCDPRP) -> CertificadoDisponibilidadPresupuestal:
    """Extrae el CDP de Servicios Personales (TP1) del resultado."""
    return next(
        cdp for cdp in resultado.cdps
        if cdp.tipo_operacion == TipoOperacionCDP.TP1_NOMINA
    )


def _tp2_cdp(resultado: ResultadoCDPRP) -> CertificadoDisponibilidadPresupuestal:
    """Extrae el CDP de Contribuciones PILA (TP2) del resultado."""
    return next(
        cdp for cdp in resultado.cdps
        if cdp.tipo_operacion == TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
    )


def _tp1_rp(resultado: ResultadoCDPRP) -> RegistroPresupuestal:
    """Extrae el RP de nómina (TP1) del resultado."""
    return next(
        rp for rp in resultado.rps
        if rp.tipo_contrato == TipoContratoRP.NOMINA
    )


def _tp2_rp(resultado: ResultadoCDPRP) -> RegistroPresupuestal:
    """Extrae el RP de seguridad social (TP2) del resultado."""
    return next(
        rp for rp in resultado.rps
        if rp.tipo_contrato == TipoContratoRP.SEGURIDAD_SOCIAL
    )


# ═════════════════════════════════════════════════════════════════════
#  SECCIÓN 1 — PRUEBAS PURAS (SIN DB)
#  Clasificación de grupos de gasto
# ═════════════════════════════════════════════════════════════════════


class TestClasificacionGrupos:
    """
    Pruebas puras de la clasificación de grupos de gasto en TP1 y TP2.
    No requieren base de datos.
    """

    # ── CAMPO_A_GRUPO mapping ─────────────────────────────────────

    def test_salario_mapea_a_grupo_salarios(self):
        assert CAMPO_A_GRUPO['sueldo'] == GrupoGasto.SALARIOS

    def test_horas_extras_diurnas_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['horas_extras_diurnas'] == GrupoGasto.HORAS_EXTRAS

    def test_horas_extras_nocturnas_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['horas_extras_nocturnas'] == GrupoGasto.HORAS_EXTRAS

    def test_horas_extras_festivas_diurnas_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['horas_extras_diurnas_festivas'] == GrupoGasto.HORAS_EXTRAS

    def test_horas_extras_festivas_nocturnas_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['horas_extras_nocturnas_festivas'] == GrupoGasto.HORAS_EXTRAS

    def test_auxilio_transporte_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['auxilio_transporte'] == GrupoGasto.AUX_TRANSPORTE

    def test_cesantias_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['cesantias'] == GrupoGasto.CESANTIAS

    def test_intereses_cesantias_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['intereses_cesantias'] == GrupoGasto.INT_CESANTIAS

    def test_prima_servicios_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['prima_servicios'] == GrupoGasto.PRIMA_SERVICIOS

    def test_prima_navidad_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['prima_navidad'] == GrupoGasto.PRIMA_NAVIDAD

    def test_vacaciones_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['vacaciones'] == GrupoGasto.VACACIONES

    def test_aporte_salud_patronal_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_salud_patronal'] == GrupoGasto.SS_SALUD

    def test_aporte_pension_patronal_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_pension_patronal'] == GrupoGasto.SS_PENSION

    def test_aporte_arl_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_arl'] == GrupoGasto.SS_ARL

    def test_aporte_caja_compensacion_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_caja_compensacion'] == GrupoGasto.PARA_CAJA

    def test_aporte_icbf_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_icbf'] == GrupoGasto.PARA_ICBF

    def test_aporte_sena_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_sena'] == GrupoGasto.PARA_SENA

    def test_aporte_esap_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_esap'] == GrupoGasto.PARA_ESAP

    def test_aporte_men_mapea_a_grupo_correcto(self):
        assert CAMPO_A_GRUPO['aporte_men'] == GrupoGasto.PARA_MEN

    # ── GRUPOS_SERVICIOS_PERSONALES (TP1) ─────────────────────────

    def test_tp1_contiene_grupo_salarios(self):
        assert GrupoGasto.SALARIOS in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_contiene_grupo_horas_extras(self):
        assert GrupoGasto.HORAS_EXTRAS in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_contiene_grupo_auxilio_transporte(self):
        assert GrupoGasto.AUX_TRANSPORTE in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_contiene_grupo_cesantias(self):
        assert GrupoGasto.CESANTIAS in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_contiene_grupo_intereses_cesantias(self):
        assert GrupoGasto.INT_CESANTIAS in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_contiene_grupo_prima_servicios(self):
        assert GrupoGasto.PRIMA_SERVICIOS in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_contiene_grupo_prima_navidad(self):
        assert GrupoGasto.PRIMA_NAVIDAD in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_contiene_grupo_vacaciones(self):
        assert GrupoGasto.VACACIONES in GRUPOS_SERVICIOS_PERSONALES

    def test_tp1_no_contiene_grupos_pila(self):
        """Ningún grupo PILA (SS/parafiscal) debe estar en TP1."""
        grupos_pila = {
            GrupoGasto.SS_SALUD, GrupoGasto.SS_PENSION, GrupoGasto.SS_ARL,
            GrupoGasto.PARA_CAJA, GrupoGasto.PARA_ICBF,
            GrupoGasto.PARA_SENA, GrupoGasto.PARA_ESAP, GrupoGasto.PARA_MEN,
        }
        contaminacion = GRUPOS_SERVICIOS_PERSONALES & grupos_pila
        assert not contaminacion, (
            f"TP1 no debe contener grupos PILA: {contaminacion}"
        )

    # ── GRUPOS_CONTRIBUCIONES_PILA (TP2) ──────────────────────────

    def test_tp2_contiene_grupo_salud_patronal(self):
        assert GrupoGasto.SS_SALUD in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_contiene_grupo_pension_patronal(self):
        assert GrupoGasto.SS_PENSION in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_contiene_grupo_arl(self):
        assert GrupoGasto.SS_ARL in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_contiene_grupo_caja_compensacion(self):
        assert GrupoGasto.PARA_CAJA in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_contiene_grupo_icbf(self):
        assert GrupoGasto.PARA_ICBF in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_contiene_grupo_sena(self):
        assert GrupoGasto.PARA_SENA in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_contiene_grupo_esap(self):
        assert GrupoGasto.PARA_ESAP in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_contiene_grupo_men(self):
        assert GrupoGasto.PARA_MEN in GRUPOS_CONTRIBUCIONES_PILA

    def test_tp2_no_contiene_grupos_servicios_personales(self):
        """Ningún grupo de servicios personales debe estar en TP2."""
        grupos_sp = {
            GrupoGasto.SALARIOS, GrupoGasto.HORAS_EXTRAS,
            GrupoGasto.AUX_TRANSPORTE, GrupoGasto.CESANTIAS,
            GrupoGasto.INT_CESANTIAS, GrupoGasto.PRIMA_SERVICIOS,
            GrupoGasto.PRIMA_NAVIDAD, GrupoGasto.VACACIONES,
        }
        contaminacion = GRUPOS_CONTRIBUCIONES_PILA & grupos_sp
        assert not contaminacion, (
            f"TP2 no debe contener grupos de servicios personales: {contaminacion}"
        )

    # ── Disjunción TP1 / TP2 ──────────────────────────────────────

    def test_grupos_tp1_y_tp2_son_disjuntos(self):
        """Los conjuntos TP1 y TP2 no deben solaparse (excepto valores legacy)."""
        # Excluir grupos legacy que pueden aparecer en ambos
        tp1_sin_legacy = GRUPOS_SERVICIOS_PERSONALES - {GrupoGasto.PRESTACIONES}
        tp2_sin_legacy = GRUPOS_CONTRIBUCIONES_PILA - {
            GrupoGasto.SEG_SOCIAL, GrupoGasto.PARAFISCALES
        }
        interseccion = tp1_sin_legacy & tp2_sin_legacy
        assert not interseccion, (
            f"TP1 y TP2 no deben compartir grupos (sin legacy): {interseccion}"
        )

    # ── _PARES_CONCEPTO estructura ─────────────────────────────────

    def test_pares_concepto_tiene_dos_entradas(self):
        """Debe haber exactamente 2 pares: Servicios Personales y PILA."""
        assert len(_PARES_CONCEPTO) == 2

    def test_primer_par_es_tp1_nomina(self):
        grupos_set, tipo_cdp, tipo_rp, _ = _PARES_CONCEPTO[0]
        assert tipo_cdp == TipoOperacionCDP.TP1_NOMINA
        assert tipo_rp == TipoContratoRP.NOMINA

    def test_segundo_par_es_tp2_contribuciones(self):
        grupos_set, tipo_cdp, tipo_rp, _ = _PARES_CONCEPTO[1]
        assert tipo_cdp == TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
        assert tipo_rp == TipoContratoRP.SEGURIDAD_SOCIAL

    def test_primer_par_usa_grupos_servicios_personales(self):
        grupos_set, _, _, _ = _PARES_CONCEPTO[0]
        assert GrupoGasto.SALARIOS in grupos_set
        assert GrupoGasto.CESANTIAS in grupos_set

    def test_segundo_par_usa_grupos_contribuciones_pila(self):
        grupos_set, _, _, _ = _PARES_CONCEPTO[1]
        assert GrupoGasto.SS_SALUD in grupos_set
        assert GrupoGasto.PARA_SENA in grupos_set

    # ── Completitud del mapeo CAMPO_A_GRUPO ───────────────────────

    def test_todos_los_campos_mapeados_pertenecen_a_tp1_o_tp2(self):
        """Cada campo de NominaEmpleado debe caer en TP1 o TP2 (no en ninguno)."""
        grupos_validos = GRUPOS_SERVICIOS_PERSONALES | GRUPOS_CONTRIBUCIONES_PILA
        campos_sin_grupo = {
            campo: grupo
            for campo, grupo in CAMPO_A_GRUPO.items()
            if grupo not in grupos_validos
        }
        assert not campos_sin_grupo, (
            f"Campos que no caen en TP1 ni TP2: {campos_sin_grupo}"
        )

    def test_campos_sp_caen_en_tp1(self):
        """Los campos de servicios personales deben mapearse a grupos TP1."""
        campos_sp = [
            'sueldo', 'horas_extras_diurnas', 'auxilio_transporte',
            'cesantias', 'intereses_cesantias', 'prima_servicios',
            'prima_navidad', 'vacaciones',
        ]
        for campo in campos_sp:
            grupo = CAMPO_A_GRUPO[campo]
            assert grupo in GRUPOS_SERVICIOS_PERSONALES, (
                f"Campo '{campo}' → grupo '{grupo}' no está en GRUPOS_SERVICIOS_PERSONALES"
            )

    def test_campos_pila_caen_en_tp2(self):
        """Los campos de contribuciones patronales deben mapearse a grupos TP2."""
        campos_pila = [
            'aporte_salud_patronal', 'aporte_pension_patronal', 'aporte_arl',
            'aporte_caja_compensacion', 'aporte_icbf', 'aporte_sena',
            'aporte_esap', 'aporte_men',
        ]
        for campo in campos_pila:
            grupo = CAMPO_A_GRUPO[campo]
            assert grupo in GRUPOS_CONTRIBUCIONES_PILA, (
                f"Campo '{campo}' → grupo '{grupo}' no está en GRUPOS_CONTRIBUCIONES_PILA"
            )


# ═════════════════════════════════════════════════════════════════════
#  FIXTURES CON DB
# ═════════════════════════════════════════════════════════════════════


@pytest.fixture
def setup_base(db):
    """
    Empresa PUBLICA con rubros para Servicios Personales y PILA.
    Incluye: salarios, horas_extras, auxilio_transporte, cesantías, prima
             + salud, pensión, ARL, ICBF, SENA patronal.
    """
    empresa = crear_empresa(tipo='PUBLICA', tag='tp1tp2')
    usuario = crear_usuario(empresa)
    crear_vigencia_fiscal(empresa, anio=2025)

    empleado = crear_empleado(empresa, salario_base=Decimal('3000000'))
    periodo = _periodo(empresa, anio=2025, mes=5)

    # ── Rubros TP1 ──
    rb_salarios     = _rubro(empresa, 2025, '2-1-01-SAL')
    rb_horas        = _rubro(empresa, 2025, '2-1-01-HE')
    rb_transporte   = _rubro(empresa, 2025, '2-1-01-AT')
    rb_cesantias    = _rubro(empresa, 2025, '2-1-01-CES')
    rb_prima        = _rubro(empresa, 2025, '2-1-01-PRI')

    # ── Rubros TP2 ──
    rb_salud    = _rubro(empresa, 2025, '2-1-01-SS-SAL')
    rb_pension  = _rubro(empresa, 2025, '2-1-01-SS-PEN')
    rb_arl      = _rubro(empresa, 2025, '2-1-01-SS-ARL')
    rb_icbf     = _rubro(empresa, 2025, '2-1-01-ICBF')
    rb_sena     = _rubro(empresa, 2025, '2-1-01-SENA')

    # ── Configurar rubros de nómina ──
    _config(empresa, 2025, GrupoGasto.SALARIOS,        rb_salarios)
    _config(empresa, 2025, GrupoGasto.HORAS_EXTRAS,    rb_horas)
    _config(empresa, 2025, GrupoGasto.AUX_TRANSPORTE,  rb_transporte)
    _config(empresa, 2025, GrupoGasto.CESANTIAS,       rb_cesantias)
    _config(empresa, 2025, GrupoGasto.PRIMA_SERVICIOS, rb_prima)
    _config(empresa, 2025, GrupoGasto.SS_SALUD,        rb_salud)
    _config(empresa, 2025, GrupoGasto.SS_PENSION,      rb_pension)
    _config(empresa, 2025, GrupoGasto.SS_ARL,          rb_arl)
    _config(empresa, 2025, GrupoGasto.PARA_ICBF,       rb_icbf)
    _config(empresa, 2025, GrupoGasto.PARA_SENA,       rb_sena)

    # ── Nómina con todos los conceptos ──
    nomina = _nomina(
        empresa, periodo, empleado,
        # TP1: Servicios Personales
        sueldo=Decimal('3000000'),
        horas_extras_diurnas=Decimal('150000'),
        auxilio_transporte=Decimal('200000'),
        cesantias=Decimal('250000'),
        prima_servicios=Decimal('250000'),
        # TP2: Contribuciones PILA
        aporte_salud_patronal=Decimal('255000'),
        aporte_pension_patronal=Decimal('360000'),
        aporte_arl=Decimal('15000'),
        aporte_icbf=Decimal('90000'),
        aporte_sena=Decimal('60000'),
    )

    return {
        'empresa': empresa,
        'usuario': usuario,
        'periodo': periodo,
        'nomina': nomina,
        'rb_salarios': rb_salarios,
        'rb_horas': rb_horas,
        'rb_transporte': rb_transporte,
        'rb_cesantias': rb_cesantias,
        'rb_prima': rb_prima,
        'rb_salud': rb_salud,
        'rb_pension': rb_pension,
        'rb_arl': rb_arl,
        'rb_icbf': rb_icbf,
        'rb_sena': rb_sena,
        # Valores esperados
        'total_tp1': Decimal('3000000') + Decimal('150000') + Decimal('200000')
                     + Decimal('250000') + Decimal('250000'),    # 3,850,000
        'total_tp2': Decimal('255000') + Decimal('360000') + Decimal('15000')
                     + Decimal('90000') + Decimal('60000'),      # 780,000
    }


# ═════════════════════════════════════════════════════════════════════
#  SECCIÓN 2 — GENERACIÓN DE DOCUMENTOS TP1 (Servicios Personales)
# ═════════════════════════════════════════════════════════════════════


@pytest.mark.django_db
class TestGeneracionDocumentosTP1:
    """Verifica la generación correcta del par CDP+RP de Servicios Personales (TP1)."""

    def test_cdp_tp1_tiene_tipo_operacion_correcto(self, setup_base):
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        assert cdp.tipo_operacion == TipoOperacionCDP.TP1_NOMINA

    def test_cdp_tp1_tiene_estado_elaborado(self, setup_base):
        """El CDP TP1 inicia en ELABORADO: editable, sin impacto en saldos."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        assert cdp.estado == EstadoCDP.ELABORADO

    def test_cdp_tp1_situacion_fondos_apropiacion(self, setup_base):
        """El CDP TP1 debe usar la apropiación presupuestal como fuente de fondos."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        assert cdp.situacion_fondos == SituacionFondosCDP.APROPIACION

    def test_cdp_tp1_valor_total_es_suma_de_conceptos_sp(self, setup_base):
        """El valor del CDP TP1 = salarios + HE + transporte + cesantías + prima."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        assert cdp.valor_total == s['total_tp1'], (
            f"Esperado {s['total_tp1']}, obtenido {cdp.valor_total}"
        )

    def test_cdp_tp1_no_incluye_aportes_pila(self, setup_base):
        """El valor del CDP TP1 NO debe incluir aportes patronales de seguridad social."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        # El total PILA no debe estar dentro del valor TP1
        assert cdp.valor_total < s['total_tp1'] + s['total_tp2']
        assert cdp.valor_total == s['total_tp1']

    def test_rp_tp1_tipo_contrato_nomina(self, setup_base):
        """El RP de Servicios Personales debe usar tipo_contrato NOMINA."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp1_rp(resultado)
        assert rp.tipo_contrato == TipoContratoRP.NOMINA

    def test_rp_tp1_tiene_estado_borrador(self, setup_base):
        """El RP TP1 inicia en BORRADOR: editable, sin impacto en saldos."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp1_rp(resultado)
        assert rp.estado == EstadoRP.BORRADOR

    def test_rp_tp1_marcado_como_nomina(self, setup_base):
        """El RP TP1 debe tener es_nomina=True y estar vinculado al periodo."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp1_rp(resultado)
        assert rp.es_nomina is True
        assert rp.periodo_nomina_id == s['periodo'].pk

    def test_rp_tp1_valor_igual_al_cdp_tp1(self, setup_base):
        """El RP TP1 debe tener el mismo valor total que el CDP TP1."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        rp = _tp1_rp(resultado)
        assert rp.valor_cdp_total == cdp.valor_total

    def test_cdp_tp1_tiene_detalles_de_rubros_sp(self, setup_base):
        """El CDP TP1 debe tener detalles con los rubros de Servicios Personales."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        detalles = list(CDPDetalle.objects.filter(cdp=cdp))
        rubros_en_detalle = {d.rubro_presupuestal_id for d in detalles}

        rubros_sp_esperados = {
            s['rb_salarios'].pk, s['rb_horas'].pk,
            s['rb_transporte'].pk, s['rb_cesantias'].pk,
            s['rb_prima'].pk,
        }
        assert rubros_sp_esperados.issubset(rubros_en_detalle), (
            f"Faltan rubros SP en detalles TP1: "
            f"{rubros_sp_esperados - rubros_en_detalle}"
        )

    def test_cdp_tp1_no_contiene_rubros_pila(self, setup_base):
        """Los detalles del CDP TP1 NO deben incluir rubros de PILA."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        detalles = list(CDPDetalle.objects.filter(cdp=cdp))
        rubros_en_detalle = {d.rubro_presupuestal_id for d in detalles}

        rubros_pila = {
            s['rb_salud'].pk, s['rb_pension'].pk,
            s['rb_arl'].pk, s['rb_icbf'].pk, s['rb_sena'].pk,
        }
        contaminacion = rubros_pila & rubros_en_detalle
        assert not contaminacion, (
            f"CDP TP1 contiene rubros PILA: {contaminacion}"
        )

    def test_rp_tp1_tiene_detalles_de_rubro(self, setup_base):
        """El RP TP1 debe tener al menos un RPDetalleRubro."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp1_rp(resultado)
        assert RPDetalleRubro.objects.filter(rp=rp).exists()

    def test_rp_tp1_vinculado_a_cdp_tp1(self, setup_base):
        """El RP TP1 debe estar vinculado (vía RPDetalleCDP) al CDP TP1."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        rp = _tp1_rp(resultado)
        assert RPDetalleCDP.objects.filter(rp=rp, cdp=cdp).exists()


# ═════════════════════════════════════════════════════════════════════
#  SECCIÓN 3 — GENERACIÓN DE DOCUMENTOS TP2 (Contribuciones PILA)
# ═════════════════════════════════════════════════════════════════════


@pytest.mark.django_db
class TestGeneracionDocumentosTP2:
    """Verifica la generación correcta del par CDP+RP de Contribuciones PILA (TP2)."""

    def test_cdp_tp2_tiene_tipo_operacion_correcto(self, setup_base):
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        assert cdp.tipo_operacion == TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA

    def test_cdp_tp2_tiene_estado_elaborado(self, setup_base):
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        assert cdp.estado == EstadoCDP.ELABORADO

    def test_cdp_tp2_situacion_fondos_apropiacion(self, setup_base):
        """El CDP TP2 también usa la apropiación presupuestal."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        assert cdp.situacion_fondos == SituacionFondosCDP.APROPIACION

    def test_cdp_tp2_valor_total_es_suma_de_aportes_pila(self, setup_base):
        """El valor del CDP TP2 = salud + pensión + ARL + ICBF + SENA patronal."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        assert cdp.valor_total == s['total_tp2'], (
            f"Esperado {s['total_tp2']}, obtenido {cdp.valor_total}"
        )

    def test_cdp_tp2_no_incluye_conceptos_sp(self, setup_base):
        """El valor del CDP TP2 NO debe incluir salarios ni prestaciones."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        assert cdp.valor_total == s['total_tp2']
        assert cdp.valor_total < s['total_tp1']  # PILA es siempre < salarios

    def test_rp_tp2_tipo_contrato_seguridad_social(self, setup_base):
        """El RP de Contribuciones PILA debe usar tipo_contrato SEGURIDAD_SOCIAL."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp2_rp(resultado)
        assert rp.tipo_contrato == TipoContratoRP.SEGURIDAD_SOCIAL

    def test_rp_tp2_tiene_estado_borrador(self, setup_base):
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp2_rp(resultado)
        assert rp.estado == EstadoRP.BORRADOR

    def test_rp_tp2_marcado_como_nomina(self, setup_base):
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp2_rp(resultado)
        assert rp.es_nomina is True
        assert rp.periodo_nomina_id == s['periodo'].pk

    def test_rp_tp2_valor_igual_al_cdp_tp2(self, setup_base):
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        rp = _tp2_rp(resultado)
        assert rp.valor_cdp_total == cdp.valor_total

    def test_cdp_tp2_tiene_detalles_de_rubros_pila(self, setup_base):
        """El CDP TP2 debe tener detalles con los rubros de PILA."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        detalles = list(CDPDetalle.objects.filter(cdp=cdp))
        rubros_en_detalle = {d.rubro_presupuestal_id for d in detalles}

        rubros_pila_esperados = {
            s['rb_salud'].pk, s['rb_pension'].pk,
            s['rb_arl'].pk, s['rb_icbf'].pk, s['rb_sena'].pk,
        }
        assert rubros_pila_esperados.issubset(rubros_en_detalle), (
            f"Faltan rubros PILA en detalles TP2: "
            f"{rubros_pila_esperados - rubros_en_detalle}"
        )

    def test_cdp_tp2_no_contiene_rubros_sp(self, setup_base):
        """Los detalles del CDP TP2 NO deben incluir rubros de Servicios Personales."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        detalles = list(CDPDetalle.objects.filter(cdp=cdp))
        rubros_en_detalle = {d.rubro_presupuestal_id for d in detalles}

        rubros_sp = {
            s['rb_salarios'].pk, s['rb_horas'].pk,
            s['rb_transporte'].pk, s['rb_cesantias'].pk,
            s['rb_prima'].pk,
        }
        contaminacion = rubros_sp & rubros_en_detalle
        assert not contaminacion, (
            f"CDP TP2 contiene rubros de Servicios Personales: {contaminacion}"
        )

    def test_rp_tp2_vinculado_a_cdp_tp2(self, setup_base):
        """El RP TP2 debe estar vinculado (vía RPDetalleCDP) al CDP TP2."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        rp = _tp2_rp(resultado)
        assert RPDetalleCDP.objects.filter(rp=rp, cdp=cdp).exists()


# ═════════════════════════════════════════════════════════════════════
#  SECCIÓN 4 — SEGREGACIÓN Y SEPARACIÓN TP1 / TP2
# ═════════════════════════════════════════════════════════════════════


@pytest.mark.django_db
class TestSegregacionTP1yTP2:
    """
    Verifica que TP1 y TP2 sean documentos completamente separados:
    - Distintos CDPs y RPs
    - Valores no contaminados entre sí
    - Tipos de operación y contrato distintos
    """

    def test_se_generan_exactamente_dos_cdps_y_dos_rps(self, setup_base):
        """Con conceptos SP y PILA: exactamente 2 CDPs y 2 RPs."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        assert len(resultado.cdps) == 2
        assert len(resultado.rps) == 2

    def test_tipos_operacion_cdp_son_distintos(self, setup_base):
        """Los 2 CDPs deben tener tipos de operación diferentes."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        tipos = {cdp.tipo_operacion for cdp in resultado.cdps}
        assert TipoOperacionCDP.TP1_NOMINA in tipos
        assert TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA in tipos
        assert len(tipos) == 2  # deben ser distintos

    def test_tipos_contrato_rp_son_distintos(self, setup_base):
        """Los 2 RPs deben tener tipos de contrato diferentes."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        tipos = {rp.tipo_contrato for rp in resultado.rps}
        assert TipoContratoRP.NOMINA in tipos
        assert TipoContratoRP.SEGURIDAD_SOCIAL in tipos
        assert len(tipos) == 2

    def test_suma_tp1_mas_tp2_es_total_nomina(self, setup_base):
        """La suma TP1 + TP2 debe ser el total de todos los conceptos de la nómina."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        total_cdps = sum(cdp.valor_total for cdp in resultado.cdps)
        assert total_cdps == s['total_tp1'] + s['total_tp2']

    def test_cdps_son_documentos_distintos(self, setup_base):
        """Los CDPs TP1 y TP2 deben ser instancias distintas con diferentes PKs."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp_ids = {cdp.pk for cdp in resultado.cdps}
        assert len(cdp_ids) == 2  # PKs distintos

    def test_rps_son_documentos_distintos(self, setup_base):
        """Los RPs TP1 y TP2 deben ser instancias distintas con diferentes PKs."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp_ids = {rp.pk for rp in resultado.rps}
        assert len(rp_ids) == 2  # PKs distintos

    def test_cdp_tp1_no_se_cruza_con_rp_tp2(self, setup_base):
        """El CDP TP1 no debe estar vinculado al RP TP2."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp_tp1 = _tp1_cdp(resultado)
        rp_tp2 = _tp2_rp(resultado)
        assert not RPDetalleCDP.objects.filter(rp=rp_tp2, cdp=cdp_tp1).exists()

    def test_cdp_tp2_no_se_cruza_con_rp_tp1(self, setup_base):
        """El CDP TP2 no debe estar vinculado al RP TP1."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp_tp2 = _tp2_cdp(resultado)
        rp_tp1 = _tp1_rp(resultado)
        assert not RPDetalleCDP.objects.filter(rp=rp_tp1, cdp=cdp_tp2).exists()


# ═════════════════════════════════════════════════════════════════════
#  SECCIÓN 5 — CASOS BORDE
# ═════════════════════════════════════════════════════════════════════


@pytest.mark.django_db
class TestCasosBorde:
    """Tests de casos extremos en la generación de documentos TP1/TP2."""

    def test_solo_conceptos_tp1_genera_un_unico_cdp(self, db):
        """Si la nómina solo tiene conceptos SP, se genera 1 CDP+RP (TP1 únicamente)."""
        empresa = crear_empresa(tipo='PUBLICA', tag='solo-tp1')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        periodo = _periodo(empresa, anio=2025, mes=7)

        rb_sal = _rubro(empresa, 2025, '2-1-01-SAL-B')
        _config(empresa, 2025, GrupoGasto.SALARIOS, rb_sal)

        _nomina(empresa, periodo, empleado, sueldo=Decimal('2000000'))

        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            periodo, usuario
        )

        # Solo 1 CDP y 1 RP (únicamente TP1, no hay valores PILA)
        assert len(resultado.cdps) == 1
        assert len(resultado.rps) == 1
        assert resultado.cdps[0].tipo_operacion == TipoOperacionCDP.TP1_NOMINA
        assert resultado.rps[0].tipo_contrato == TipoContratoRP.NOMINA

    def test_solo_conceptos_tp2_genera_un_unico_cdp(self, db):
        """Si la nómina solo tiene aportes patronales, se genera 1 CDP+RP (TP2 únicamente)."""
        empresa = crear_empresa(tipo='PUBLICA', tag='solo-tp2')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        periodo = _periodo(empresa, anio=2025, mes=8)

        rb_salud = _rubro(empresa, 2025, '2-1-01-SS-SAL-B')
        _config(empresa, 2025, GrupoGasto.SS_SALUD, rb_salud)

        _nomina(
            empresa, periodo, empleado,
            aporte_salud_patronal=Decimal('255000'),
        )

        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            periodo, usuario
        )

        assert len(resultado.cdps) == 1
        assert len(resultado.rps) == 1
        assert resultado.cdps[0].tipo_operacion == TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA
        assert resultado.rps[0].tipo_contrato == TipoContratoRP.SEGURIDAD_SOCIAL

    def test_porcentajes_detalles_cdp_tp1_suman_100(self, setup_base):
        """Los porcentajes de los CDPDetalle del CDP TP1 deben sumar ~100%."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp1_cdp(resultado)
        detalles = list(CDPDetalle.objects.filter(cdp=cdp))
        total_pct = sum(d.porcentaje for d in detalles)
        # Permitir diferencia de hasta 0.1 por redondeos
        assert abs(total_pct - Decimal('100')) < Decimal('0.1'), (
            f"Porcentajes TP1 suman {total_pct}, se esperaba ~100"
        )

    def test_porcentajes_detalles_cdp_tp2_suman_100(self, setup_base):
        """Los porcentajes de los CDPDetalle del CDP TP2 deben sumar ~100%."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        cdp = _tp2_cdp(resultado)
        detalles = list(CDPDetalle.objects.filter(cdp=cdp))
        total_pct = sum(d.porcentaje for d in detalles)
        assert abs(total_pct - Decimal('100')) < Decimal('0.1'), (
            f"Porcentajes TP2 suman {total_pct}, se esperaba ~100"
        )

    def test_porcentajes_detalles_rp_tp1_suman_100(self, setup_base):
        """Los porcentajes de los RPDetalleRubro del RP TP1 deben sumar ~100%."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp1_rp(resultado)
        detalles = list(RPDetalleRubro.objects.filter(rp=rp))
        total_pct = sum(d.porcentaje for d in detalles)
        assert abs(total_pct - Decimal('100')) < Decimal('0.1'), (
            f"Porcentajes RP TP1 suman {total_pct}, se esperaba ~100"
        )

    def test_porcentajes_detalles_rp_tp2_suman_100(self, setup_base):
        """Los porcentajes de los RPDetalleRubro del RP TP2 deben sumar ~100%."""
        s = setup_base
        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            s['periodo'], s['usuario']
        )
        rp = _tp2_rp(resultado)
        detalles = list(RPDetalleRubro.objects.filter(rp=rp))
        total_pct = sum(d.porcentaje for d in detalles)
        assert abs(total_pct - Decimal('100')) < Decimal('0.1'), (
            f"Porcentajes RP TP2 suman {total_pct}, se esperaba ~100"
        )

    def test_horas_extras_multiples_tipos_se_suman_en_tp1(self, db):
        """
        Todos los subtipos de horas extras (diurnas, nocturnas, festivas)
        convergen al mismo grupo (HORAS_EXTRAS) y se suman en un único detalle TP1.
        """
        empresa = crear_empresa(tipo='PUBLICA', tag='he-multi')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        periodo = _periodo(empresa, anio=2025, mes=9)

        rb_sal  = _rubro(empresa, 2025, '2-1-01-SAL-HE')
        rb_he   = _rubro(empresa, 2025, '2-1-01-HE-ALL')
        _config(empresa, 2025, GrupoGasto.SALARIOS,     rb_sal)
        _config(empresa, 2025, GrupoGasto.HORAS_EXTRAS, rb_he)

        _nomina(
            empresa, periodo, empleado,
            sueldo=Decimal('2000000'),
            horas_extras_diurnas=Decimal('50000'),
            horas_extras_nocturnas=Decimal('75000'),
            horas_extras_diurnas_festivas=Decimal('25000'),
            horas_extras_nocturnas_festivas=Decimal('12500'),
        )

        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            periodo, usuario
        )

        cdp = _tp1_cdp(resultado)
        # Total TP1 = sueldo + todos los tipos de HE
        total_he = Decimal('50000') + Decimal('75000') + Decimal('25000') + Decimal('12500')
        expected = Decimal('2000000') + total_he
        assert cdp.valor_total == expected, (
            f"Esperado {expected}, obtenido {cdp.valor_total}"
        )

    def test_valor_cero_en_campo_no_genera_detalle(self, db):
        """
        Un campo de NominaEmpleado con valor 0 no debe generar un CDPDetalle.
        """
        empresa = crear_empresa(tipo='PUBLICA', tag='cero-val')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        periodo = _periodo(empresa, anio=2025, mes=10)

        rb_sal = _rubro(empresa, 2025, '2-1-01-SAL-ZV')
        rb_he  = _rubro(empresa, 2025, '2-1-01-HE-ZV')  # HE en 0
        _config(empresa, 2025, GrupoGasto.SALARIOS,     rb_sal)
        _config(empresa, 2025, GrupoGasto.HORAS_EXTRAS, rb_he)

        _nomina(
            empresa, periodo, empleado,
            sueldo=Decimal('1800000'),
            horas_extras_diurnas=Decimal('0'),  # cero: no debe aparecer
        )

        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            periodo, usuario
        )

        # Solo TP1 (sin PILA configurado), y solo el sueldo debe estar
        assert len(resultado.cdps) == 1
        cdp = resultado.cdps[0]
        assert cdp.valor_total == Decimal('1800000')

        # El rubro de HE no debe estar en los detalles
        detalles = list(CDPDetalle.objects.filter(cdp=cdp))
        rubros = {d.rubro_presupuestal_id for d in detalles}
        assert rb_he.pk not in rubros

    def test_campo_sin_config_rubro_genera_advertencia(self, db):
        """
        Un campo con valor > 0 sin ConfiguracionRubroNomina correspondiente
        genera una advertencia, no lanza error, y el documento se crea igualmente.
        """
        empresa = crear_empresa(tipo='PUBLICA', tag='sin-cfg')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        periodo = _periodo(empresa, anio=2025, mes=11)

        rb_sal = _rubro(empresa, 2025, '2-1-01-SAL-SC')
        _config(empresa, 2025, GrupoGasto.SALARIOS, rb_sal)
        # No hay config para AUX_TRANSPORTE

        _nomina(
            empresa, periodo, empleado,
            sueldo=Decimal('2500000'),
            auxilio_transporte=Decimal('200000'),  # sin config de rubro
        )

        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            periodo, usuario
        )

        # Debe generarse CDP con solo el sueldo (el transporte se descarta)
        assert len(resultado.cdps) == 1
        cdp = resultado.cdps[0]
        assert cdp.valor_total == Decimal('2500000')

        # Debe haber al menos una advertencia sobre el grupo sin configuración
        assert any('Sin configuración' in a for a in resultado.advertencias)

    def test_multiples_empleados_valores_se_suman_en_mismo_cdp(self, db):
        """
        Con múltiples empleados, sus conceptos TP1 se acumulan en el mismo CDP TP1.
        """
        empresa = crear_empresa(tipo='PUBLICA', tag='multi-emp')
        usuario = crear_usuario(empresa)
        crear_vigencia_fiscal(empresa, anio=2025)

        emp1 = crear_empleado(empresa)
        emp2 = crear_empleado(empresa)
        periodo = _periodo(empresa, anio=2025, mes=12)

        rb_sal = _rubro(empresa, 2025, '2-1-01-SAL-ME')
        _config(empresa, 2025, GrupoGasto.SALARIOS, rb_sal)

        _nomina(empresa, periodo, emp1, sueldo=Decimal('2000000'))
        _nomina(empresa, periodo, emp2, sueldo=Decimal('3500000'))

        resultado = IntegracionPresupuestalNominaService().generar_cdp_y_rp(
            periodo, usuario
        )

        # 1 CDP TP1 con la suma de ambos sueldos
        assert len(resultado.cdps) == 1
        assert resultado.cdps[0].valor_total == Decimal('5500000')
