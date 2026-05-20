"""
Tests puros F4.6 — Integración Nómina → Presupuestal
=====================================================

Verifica la lógica de clasificación, mapeo y cálculo del servicio
`IntegracionPresupuestalNominaService` **sin acceso a base de datos**.

Secciones:
  1. TestMapeoConceptos       — CAMPO_A_GRUPO: claves y valores correctos
  2. TestGruposClasificacion  — TP1 y TP2 son disjuntos y sin huérfanos
  3. TestParesConcepTo        — _PARES_CONCEPTO: estructura y tipos correctos
  4. TestConstantesNegocio    — TIPOS_CUENTA_POR_PAGAR y TIPOS_PRESTACIONES_COLECTIVAS
  5. TestAcumularPorCentro    — _acumular_nomina_en_centro con mock
  6. TestProrrateo             — _prorratear_en_centros con mock
  7. TestGeneradoresNumero    — Formato y numeración OP/PP

Para ejecutar solo estos tests:
    pytest apps/nomina/tests/unit/test_f46_presupuesto_puros.py -v
"""
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from apps.nomina.application.services.integracion_presupuestal_service import (
    CAMPO_A_GRUPO,
    GRUPOS_CONTRIBUCIONES_PILA,
    GRUPOS_SERVICIOS_PERSONALES,
    IntegracionPresupuestalNominaService,
    _PARES_CONCEPTO,
)
from apps.nomina.infrastructure.models.configuracion_rubros import GrupoGasto
from apps.presupuestal.domain.value_objects.estados_cdp import TipoOperacionCDP
from apps.presupuestal.infrastructure.models.rp.rp_model import TipoContratoRP


# ═══════════════════════════════════════════════════════════════════
#  1. TestMapeoConceptos — CAMPO_A_GRUPO
# ═══════════════════════════════════════════════════════════════════

class TestMapeoConceptos:
    """Verifica que CAMPO_A_GRUPO mapea correctamente los campos de NominaEmpleado."""

    # Campos de Servicios Personales que deben estar en el mapeo
    CAMPOS_SERVICIOS = [
        'sueldo',
        'horas_extras_diurnas',
        'horas_extras_nocturnas',
        'horas_extras_diurnas_festivas',
        'horas_extras_nocturnas_festivas',
        'auxilio_transporte',
        'auxilio_alimentacion',
    ]

    # Campos de prestaciones sociales
    CAMPOS_PRESTACIONES = [
        'prima_servicios',
        'prima_navidad',
        'vacaciones',
        'prima_vacaciones',
        'cesantias',
        'intereses_cesantias',
    ]

    # Campos de seguridad social patronal
    CAMPOS_SS_PATRONAL = [
        'aporte_salud_patronal',
        'aporte_pension_patronal',
        'aporte_arl',
    ]

    # Campos de parafiscales
    CAMPOS_PARAFISCALES = [
        'aporte_caja_compensacion',
        'aporte_icbf',
        'aporte_sena',
        'aporte_esap',
        'aporte_men',
    ]

    def test_campos_servicios_personales_en_mapeo(self):
        """Todos los campos de servicios personales tienen entrada en CAMPO_A_GRUPO."""
        for campo in self.CAMPOS_SERVICIOS:
            assert campo in CAMPO_A_GRUPO, (
                f"Campo '{campo}' (servicios personales) no encontrado en CAMPO_A_GRUPO"
            )

    def test_campos_prestaciones_en_mapeo(self):
        """Todos los campos de prestaciones sociales tienen entrada en CAMPO_A_GRUPO."""
        for campo in self.CAMPOS_PRESTACIONES:
            assert campo in CAMPO_A_GRUPO, (
                f"Campo '{campo}' (prestaciones) no encontrado en CAMPO_A_GRUPO"
            )

    def test_campos_ss_patronal_en_mapeo(self):
        """Todos los campos de SS patronal tienen entrada en CAMPO_A_GRUPO."""
        for campo in self.CAMPOS_SS_PATRONAL:
            assert campo in CAMPO_A_GRUPO, (
                f"Campo '{campo}' (SS patronal) no encontrado en CAMPO_A_GRUPO"
            )

    def test_campos_parafiscales_en_mapeo(self):
        """Todos los campos de parafiscales tienen entrada en CAMPO_A_GRUPO."""
        for campo in self.CAMPOS_PARAFISCALES:
            assert campo in CAMPO_A_GRUPO, (
                f"Campo '{campo}' (parafiscales) no encontrado en CAMPO_A_GRUPO"
            )

    def test_sueldo_mapea_a_salarios(self):
        assert CAMPO_A_GRUPO['sueldo'] == GrupoGasto.SALARIOS

    def test_horas_extras_diurnas_mapean_a_horas_extras(self):
        assert CAMPO_A_GRUPO['horas_extras_diurnas'] == GrupoGasto.HORAS_EXTRAS

    def test_horas_extras_nocturnas_mapean_a_horas_extras(self):
        assert CAMPO_A_GRUPO['horas_extras_nocturnas'] == GrupoGasto.HORAS_EXTRAS

    def test_auxilio_transporte_mapea_a_aux_transporte(self):
        assert CAMPO_A_GRUPO['auxilio_transporte'] == GrupoGasto.AUX_TRANSPORTE

    def test_prima_servicios_mapea_a_prima_servicios(self):
        assert CAMPO_A_GRUPO['prima_servicios'] == GrupoGasto.PRIMA_SERVICIOS

    def test_cesantias_mapean_a_cesantias(self):
        assert CAMPO_A_GRUPO['cesantias'] == GrupoGasto.CESANTIAS

    def test_intereses_cesantias_mapean_a_int_cesantias(self):
        assert CAMPO_A_GRUPO['intereses_cesantias'] == GrupoGasto.INT_CESANTIAS

    def test_aporte_salud_patronal_mapea_a_ss_salud(self):
        assert CAMPO_A_GRUPO['aporte_salud_patronal'] == GrupoGasto.SS_SALUD

    def test_aporte_pension_patronal_mapea_a_ss_pension(self):
        assert CAMPO_A_GRUPO['aporte_pension_patronal'] == GrupoGasto.SS_PENSION

    def test_aporte_arl_mapea_a_ss_arl(self):
        assert CAMPO_A_GRUPO['aporte_arl'] == GrupoGasto.SS_ARL

    def test_aporte_sena_mapea_a_para_sena(self):
        assert CAMPO_A_GRUPO['aporte_sena'] == GrupoGasto.PARA_SENA

    def test_aporte_icbf_mapea_a_para_icbf(self):
        assert CAMPO_A_GRUPO['aporte_icbf'] == GrupoGasto.PARA_ICBF

    def test_total_campos_mapeados_es_21(self):
        """El mapeo tiene exactamente 21 campos (los esperados según documentación)."""
        assert len(CAMPO_A_GRUPO) == 21, (
            f"Se esperaban 21 campos en CAMPO_A_GRUPO, se encontraron {len(CAMPO_A_GRUPO)}"
        )


# ═══════════════════════════════════════════════════════════════════
#  2. TestGruposClasificacion — TP1 vs TP2
# ═══════════════════════════════════════════════════════════════════

class TestGruposClasificacion:
    """Verifica que GRUPOS_SERVICIOS_PERSONALES y GRUPOS_CONTRIBUCIONES_PILA son correctos."""

    def test_grupos_tp1_y_tp2_son_disjuntos(self):
        """Ningún grupo puede pertenecer a TP1 y TP2 simultáneamente."""
        intersection = GRUPOS_SERVICIOS_PERSONALES & GRUPOS_CONTRIBUCIONES_PILA
        assert len(intersection) == 0, (
            f"Grupos en ambos sets (TP1 y TP2): {intersection}"
        )

    def test_todo_campo_del_mapeo_pertenece_a_tp1_o_tp2(self):
        """Cada grupo en CAMPO_A_GRUPO debe pertenecer a TP1 o TP2 (sin huérfanos).

        Excepción aceptable: grupos legacy (PRESTACIONES, SEG_SOCIAL, PARAFISCALES)
        que están en los frozensets pero podrían no tener campos actuales.
        Los campos actuales de CAMPO_A_GRUPO sí deben estar cubiertos.
        """
        todos_los_grupos = GRUPOS_SERVICIOS_PERSONALES | GRUPOS_CONTRIBUCIONES_PILA
        huerfanos = []
        for campo, grupo in CAMPO_A_GRUPO.items():
            if grupo not in todos_los_grupos:
                huerfanos.append((campo, grupo))
        assert len(huerfanos) == 0, (
            f"Campos sin clasificación TP1/TP2: {huerfanos}"
        )

    def test_salarios_en_servicios_personales(self):
        assert GrupoGasto.SALARIOS in GRUPOS_SERVICIOS_PERSONALES

    def test_horas_extras_en_servicios_personales(self):
        assert GrupoGasto.HORAS_EXTRAS in GRUPOS_SERVICIOS_PERSONALES

    def test_cesantias_en_servicios_personales(self):
        assert GrupoGasto.CESANTIAS in GRUPOS_SERVICIOS_PERSONALES

    def test_prima_servicios_en_servicios_personales(self):
        assert GrupoGasto.PRIMA_SERVICIOS in GRUPOS_SERVICIOS_PERSONALES

    def test_ss_salud_en_contribuciones_pila(self):
        assert GrupoGasto.SS_SALUD in GRUPOS_CONTRIBUCIONES_PILA

    def test_ss_pension_en_contribuciones_pila(self):
        assert GrupoGasto.SS_PENSION in GRUPOS_CONTRIBUCIONES_PILA

    def test_para_sena_en_contribuciones_pila(self):
        assert GrupoGasto.PARA_SENA in GRUPOS_CONTRIBUCIONES_PILA

    def test_para_icbf_en_contribuciones_pila(self):
        assert GrupoGasto.PARA_ICBF in GRUPOS_CONTRIBUCIONES_PILA

    def test_servicios_personales_incluye_prestaciones_sociales(self):
        """Prima navidad, vacaciones, intereses cesantías → TP1."""
        assert GrupoGasto.PRIMA_NAVIDAD in GRUPOS_SERVICIOS_PERSONALES
        assert GrupoGasto.VACACIONES in GRUPOS_SERVICIOS_PERSONALES
        assert GrupoGasto.INT_CESANTIAS in GRUPOS_SERVICIOS_PERSONALES

    def test_contribuciones_incluye_parafiscales(self):
        """Caja compensación, ICBF, SENA, ESAP, MEN → TP2."""
        assert GrupoGasto.PARA_CAJA in GRUPOS_CONTRIBUCIONES_PILA
        assert GrupoGasto.PARA_ESAP in GRUPOS_CONTRIBUCIONES_PILA
        assert GrupoGasto.PARA_MEN in GRUPOS_CONTRIBUCIONES_PILA


# ═══════════════════════════════════════════════════════════════════
#  3. TestParesConcepTo — _PARES_CONCEPTO
# ═══════════════════════════════════════════════════════════════════

class TestParesConcepTo:
    """Verifica que _PARES_CONCEPTO tiene la estructura correcta."""

    def test_hay_exactamente_dos_pares(self):
        """Se necesitan exactamente 2 pares: Servicios Personales + PILA."""
        assert len(_PARES_CONCEPTO) == 2

    def test_primer_par_es_tp1_nomina(self):
        """El primer par usa TipoOperacionCDP.TP1_NOMINA."""
        grupos, tipo_cdp, tipo_rp, etiqueta = _PARES_CONCEPTO[0]
        assert tipo_cdp == TipoOperacionCDP.TP1_NOMINA

    def test_segundo_par_es_tp2_contribuciones(self):
        """El segundo par usa TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA."""
        grupos, tipo_cdp, tipo_rp, etiqueta = _PARES_CONCEPTO[1]
        assert tipo_cdp == TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA

    def test_primer_par_rp_es_nomina(self):
        """El primer par usa TipoContratoRP.NOMINA."""
        grupos, tipo_cdp, tipo_rp, etiqueta = _PARES_CONCEPTO[0]
        assert tipo_rp == TipoContratoRP.NOMINA

    def test_segundo_par_rp_es_seguridad_social(self):
        """El segundo par usa TipoContratoRP.SEGURIDAD_SOCIAL."""
        grupos, tipo_cdp, tipo_rp, etiqueta = _PARES_CONCEPTO[1]
        assert tipo_rp == TipoContratoRP.SEGURIDAD_SOCIAL

    def test_primer_par_grupos_son_servicios_personales(self):
        """El primer par usa GRUPOS_SERVICIOS_PERSONALES."""
        grupos, tipo_cdp, tipo_rp, etiqueta = _PARES_CONCEPTO[0]
        assert grupos is GRUPOS_SERVICIOS_PERSONALES

    def test_segundo_par_grupos_son_contribuciones_pila(self):
        """El segundo par usa GRUPOS_CONTRIBUCIONES_PILA."""
        grupos, tipo_cdp, tipo_rp, etiqueta = _PARES_CONCEPTO[1]
        assert grupos is GRUPOS_CONTRIBUCIONES_PILA

    def test_etiquetas_son_strings_no_vacios(self):
        """Las etiquetas son strings con contenido."""
        for grupos, tipo_cdp, tipo_rp, etiqueta in _PARES_CONCEPTO:
            assert isinstance(etiqueta, str) and len(etiqueta) > 0


# ═══════════════════════════════════════════════════════════════════
#  4. TestConstantesNegocio — TIPOS_CUENTA_POR_PAGAR y PRESTACIONES_COLECTIVAS
# ═══════════════════════════════════════════════════════════════════

class TestConstantesNegocio:
    """Verifica las constantes de negocio del servicio."""

    def test_tipos_cuenta_por_pagar_solo_cesantias(self):
        """Solo las cesantías son cuentas por pagar (sin PP inmediato).

        Las cesantías se acumulan durante el año y se pagan en enero del siguiente.
        Decreto 111/1996 — Presupuesto de reservas.
        """
        svc = IntegracionPresupuestalNominaService()
        assert svc.TIPOS_CUENTA_POR_PAGAR == frozenset({'cesantias'})

    def test_tipos_prestaciones_colectivas_tiene_4_tipos(self):
        """Las prestaciones colectivas son exactamente 4 tipos."""
        svc = IntegracionPresupuestalNominaService()
        assert len(svc.TIPOS_PRESTACIONES_COLECTIVAS) == 4

    def test_tipos_prestaciones_colectivas_contiene_prima_servicios(self):
        svc = IntegracionPresupuestalNominaService()
        assert 'prima_servicios' in svc.TIPOS_PRESTACIONES_COLECTIVAS

    def test_tipos_prestaciones_colectivas_contiene_prima_navidad(self):
        svc = IntegracionPresupuestalNominaService()
        assert 'prima_navidad' in svc.TIPOS_PRESTACIONES_COLECTIVAS

    def test_tipos_prestaciones_colectivas_contiene_intereses_cesantias(self):
        svc = IntegracionPresupuestalNominaService()
        assert 'intereses_cesantias' in svc.TIPOS_PRESTACIONES_COLECTIVAS

    def test_tipos_prestaciones_colectivas_contiene_vacaciones(self):
        svc = IntegracionPresupuestalNominaService()
        assert 'vacaciones' in svc.TIPOS_PRESTACIONES_COLECTIVAS

    def test_cesantias_NO_en_prestaciones_colectivas(self):
        """Las cesantías son cuenta por pagar, NO prestación colectiva con PP inmediato."""
        svc = IntegracionPresupuestalNominaService()
        assert 'cesantias' not in svc.TIPOS_PRESTACIONES_COLECTIVAS

    def test_cuenta_por_pagar_y_prestaciones_colectivas_son_disjuntos(self):
        """Ningún tipo puede ser cuenta por pagar Y prestación colectiva."""
        svc = IntegracionPresupuestalNominaService()
        intersection = svc.TIPOS_CUENTA_POR_PAGAR & svc.TIPOS_PRESTACIONES_COLECTIVAS
        assert len(intersection) == 0


# ═══════════════════════════════════════════════════════════════════
#  5. TestAcumularPorCentro — _acumular_nomina_en_centro
# ═══════════════════════════════════════════════════════════════════

class TestAcumularPorCentro:
    """Verifica la lógica de acumulación de nómina por centro sin BD."""

    def _make_nomina(self, **campos):
        """Crea un objeto SimpleNamespace que simula NominaEmpleado."""
        obj = SimpleNamespace()
        # Inicializar todos los campos de CAMPO_A_GRUPO con None
        for campo in CAMPO_A_GRUPO:
            setattr(obj, campo, None)
        # Sobreescribir con los valores proporcionados
        for campo, valor in campos.items():
            setattr(obj, campo, valor)
        return obj

    def test_acumula_sueldo_en_centro_none(self):
        """Un sueldo de 3M se acumula bajo la clave SALARIOS en centro None."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina = self._make_nomina(sueldo=Decimal('3000000'))

        svc._acumular_nomina_en_centro(resultado, None, nomina)

        assert None in resultado
        assert GrupoGasto.SALARIOS in resultado[None]
        assert resultado[None][GrupoGasto.SALARIOS] == Decimal('3000000')

    def test_acumula_multiples_campos_mismo_grupo(self):
        """Horas extras diurnas y nocturnas se acumulan en HORAS_EXTRAS."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina = self._make_nomina(
            horas_extras_diurnas=Decimal('100000'),
            horas_extras_nocturnas=Decimal('50000'),
        )

        svc._acumular_nomina_en_centro(resultado, None, nomina)

        assert resultado[None][GrupoGasto.HORAS_EXTRAS] == Decimal('150000')

    def test_acumula_dos_nominas_en_mismo_centro(self):
        """Dos nóminas se acumulan en el mismo centro."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina1 = self._make_nomina(sueldo=Decimal('2000000'))
        nomina2 = self._make_nomina(sueldo=Decimal('1500000'))

        svc._acumular_nomina_en_centro(resultado, 1, nomina1)
        svc._acumular_nomina_en_centro(resultado, 1, nomina2)

        assert resultado[1][GrupoGasto.SALARIOS] == Decimal('3500000')

    def test_valores_cero_o_none_no_se_incluyen(self):
        """Campos con valor None o 0 no se incluyen en el resultado."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina = self._make_nomina(sueldo=Decimal('0'), auxilio_transporte=None)

        svc._acumular_nomina_en_centro(resultado, None, nomina)

        # El dict puede crearse vacío o con el centro sin clave
        assert resultado.get(None, {}).get(GrupoGasto.SALARIOS) is None
        assert resultado.get(None, {}).get(GrupoGasto.AUX_TRANSPORTE) is None

    def test_acumula_contribuciones_patronales(self):
        """Los aportes patronales (SS y parafiscales) se acumulan en sus grupos."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina = self._make_nomina(
            aporte_salud_patronal=Decimal('255000'),
            aporte_pension_patronal=Decimal('360000'),
            aporte_arl=Decimal('14235'),
        )

        svc._acumular_nomina_en_centro(resultado, None, nomina)

        assert resultado[None][GrupoGasto.SS_SALUD] == Decimal('255000')
        assert resultado[None][GrupoGasto.SS_PENSION] == Decimal('360000')
        assert resultado[None][GrupoGasto.SS_ARL] == Decimal('14235')

    def test_centros_diferentes_no_se_mezclan(self):
        """Nóminas de centros diferentes no se mezclan entre sí."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina_centro_1 = self._make_nomina(sueldo=Decimal('2000000'))
        nomina_centro_2 = self._make_nomina(sueldo=Decimal('3000000'))

        svc._acumular_nomina_en_centro(resultado, 1, nomina_centro_1)
        svc._acumular_nomina_en_centro(resultado, 2, nomina_centro_2)

        assert resultado[1][GrupoGasto.SALARIOS] == Decimal('2000000')
        assert resultado[2][GrupoGasto.SALARIOS] == Decimal('3000000')


# ═══════════════════════════════════════════════════════════════════
#  6. TestProrrateo — _prorratear_en_centros
# ═══════════════════════════════════════════════════════════════════

class TestProrrateo:
    """Verifica la lógica de distribución porcentual de nómina entre centros."""

    def _make_nomina(self, sueldo=None, **campos):
        obj = SimpleNamespace()
        for campo in CAMPO_A_GRUPO:
            setattr(obj, campo, None)
        if sueldo is not None:
            obj.sueldo = sueldo
        for campo, valor in campos.items():
            setattr(obj, campo, valor)
        return obj

    def test_distribuye_sueldo_entre_dos_centros(self):
        """Sueldo de 4M con 40%/60% → 1.6M en centro_1 y 2.4M en centro_2."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina = self._make_nomina(sueldo=Decimal('4000000'))
        prorrateos = {
            1: Decimal('40.00'),
            2: Decimal('60.00'),
        }

        svc._prorratear_en_centros(resultado, nomina, prorrateos)

        assert resultado[1][GrupoGasto.SALARIOS] == Decimal('1600000')
        assert resultado[2][GrupoGasto.SALARIOS] == Decimal('2400000')

    def test_prorrateo_un_centro_cien_por_ciento(self):
        """100% en un centro → todos los valores van a ese centro."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina = self._make_nomina(sueldo=Decimal('3000000'))
        prorrateos = {5: Decimal('100.00')}

        svc._prorratear_en_centros(resultado, nomina, prorrateos)

        assert resultado[5][GrupoGasto.SALARIOS] == Decimal('3000000')

    def test_sin_prorrateos_va_a_centro_none(self):
        """Si no hay configuración de prorrateo, los valores van a None."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        nomina = self._make_nomina(sueldo=Decimal('2000000'))

        svc._prorratear_en_centros(resultado, nomina, prorrateos={})

        assert None in resultado
        assert resultado[None][GrupoGasto.SALARIOS] == Decimal('2000000')

    def test_acumula_con_existentes_en_mismo_centro(self):
        """Si ya hay valores en el centro, se acumulan (no se reemplazan)."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {1: {GrupoGasto.SALARIOS: Decimal('1000000')}}
        nomina = self._make_nomina(sueldo=Decimal('2000000'))
        prorrateos = {1: Decimal('100.00')}

        svc._prorratear_en_centros(resultado, nomina, prorrateos)

        assert resultado[1][GrupoGasto.SALARIOS] == Decimal('3000000')

    def test_montos_redondean_a_entero(self):
        """Los montos prorrateados se redondean a peso entero (quantize(1))."""
        svc = IntegracionPresupuestalNominaService()
        resultado = {}
        # 3M con 33.33% → 999.900 pesos, debe redondear a 999.900 → 1000000 aprox
        nomina = self._make_nomina(sueldo=Decimal('3000000'))
        prorrateos = {
            1: Decimal('33.33'),
            2: Decimal('66.67'),
        }

        svc._prorratear_en_centros(resultado, nomina, prorrateos)

        # Verificar que ambos montos son enteros (sin centavos)
        val_1 = resultado.get(1, {}).get(GrupoGasto.SALARIOS, Decimal('0'))
        val_2 = resultado.get(2, {}).get(GrupoGasto.SALARIOS, Decimal('0'))
        assert val_1 % 1 == 0, f"Monto {val_1} no es entero"
        assert val_2 % 1 == 0, f"Monto {val_2} no es entero"


# ═══════════════════════════════════════════════════════════════════
#  7. TestGeneradoresNumero — Formato OP/PP
# ═══════════════════════════════════════════════════════════════════

class TestGeneradoresNumero:
    """Verifica el formato y lógica de los generadores de número OP/PP."""

    def test_numero_op_formato_correcto(self):
        """El formato del número OP es OP-YYYY-NNNN."""
        empresa_mock = MagicMock()
        vigencia = 2025

        with patch(
            'apps.nomina.application.services.integracion_presupuestal_service'
            '.ObligacionPresupuestal.objects.filter'
        ) as mock_filter:
            mock_filter.return_value.order_by.return_value.first.return_value = None

            numero = IntegracionPresupuestalNominaService._generar_numero_op(
                empresa_mock, vigencia
            )

        assert numero == 'OP-2025-0001'

    def test_numero_pp_formato_correcto(self):
        """El formato del número PP es PP-YYYY-NNNN."""
        empresa_mock = MagicMock()
        vigencia = 2025

        with patch(
            'apps.nomina.application.services.integracion_presupuestal_service'
            '.PagoPresupuestal.objects.filter'
        ) as mock_filter:
            mock_filter.return_value.order_by.return_value.first.return_value = None

            numero = IntegracionPresupuestalNominaService._generar_numero_pp(
                empresa_mock, vigencia
            )

        assert numero == 'PP-2025-0001'

    def test_numero_op_incrementa_sobre_ultimo(self):
        """Si ya existe OP-2025-0005, el siguiente es OP-2025-0006."""
        empresa_mock = MagicMock()
        vigencia = 2025
        ultimo_op = MagicMock()
        ultimo_op.numero_op = 'OP-2025-0005'

        with patch(
            'apps.nomina.application.services.integracion_presupuestal_service'
            '.ObligacionPresupuestal.objects.filter'
        ) as mock_filter:
            mock_filter.return_value.order_by.return_value.first.return_value = ultimo_op

            numero = IntegracionPresupuestalNominaService._generar_numero_op(
                empresa_mock, vigencia
            )

        assert numero == 'OP-2025-0006'

    def test_numero_pp_incrementa_sobre_ultimo(self):
        """Si ya existe PP-2025-0010, el siguiente es PP-2025-0011."""
        empresa_mock = MagicMock()
        vigencia = 2025
        ultimo_pp = MagicMock()
        ultimo_pp.numero_pp = 'PP-2025-0010'

        with patch(
            'apps.nomina.application.services.integracion_presupuestal_service'
            '.PagoPresupuestal.objects.filter'
        ) as mock_filter:
            mock_filter.return_value.order_by.return_value.first.return_value = ultimo_pp

            numero = IntegracionPresupuestalNominaService._generar_numero_pp(
                empresa_mock, vigencia
            )

        assert numero == 'PP-2025-0011'

    def test_numero_op_ano_en_formato(self):
        """El año del OP corresponde al parámetro vigencia."""
        empresa_mock = MagicMock()

        with patch(
            'apps.nomina.application.services.integracion_presupuestal_service'
            '.ObligacionPresupuestal.objects.filter'
        ) as mock_filter:
            mock_filter.return_value.order_by.return_value.first.return_value = None

            numero_2024 = IntegracionPresupuestalNominaService._generar_numero_op(
                empresa_mock, 2024
            )
            numero_2025 = IntegracionPresupuestalNominaService._generar_numero_op(
                empresa_mock, 2025
            )

        assert '2024' in numero_2024
        assert '2025' in numero_2025
        assert numero_2024 != numero_2025

    def test_numero_op_cuatro_digitos_con_padding(self):
        """El número de secuencia tiene 4 dígitos con padding de ceros."""
        empresa_mock = MagicMock()

        with patch(
            'apps.nomina.application.services.integracion_presupuestal_service'
            '.ObligacionPresupuestal.objects.filter'
        ) as mock_filter:
            mock_filter.return_value.order_by.return_value.first.return_value = None

            numero = IntegracionPresupuestalNominaService._generar_numero_op(
                empresa_mock, 2025
            )

        partes = numero.split('-')
        assert len(partes) == 3
        assert len(partes[2]) == 4  # '0001' tiene 4 caracteres


# ═══════════════════════════════════════════════════════════════════
#  8. TestDocumentacionHallazgos — Tests que documentan gaps (sin BD)
# ═══════════════════════════════════════════════════════════════════

class TestDocumentacionHallazgos:
    """Tests que documentan comportamientos conocidos / gaps de seguridad (F4.6).

    Estos tests NO prueban funcionalidad nueva sino que capturan el comportamiento
    actual para que cualquier cambio futuro sea detectado por CI.
    """

    def test_m01_porcentaje_usa_float_actualmente(self):
        """
        HALLAZGO M-01 (Mantenibilidad): El cálculo de porcentaje en _crear_cdp
        usa float() internamente: round(float(val) / float(total) * 100, 2).

        Este test documenta que la implementación actual convierte a float para
        el cálculo del porcentaje. Viola la convención 'solo Decimal' del proyecto
        pero no afecta saldos (el porcentaje es informativo en CDPDetalle).

        Ver AUDITORIA_F4_6_PRESUPUESTO.md — M-01.
        """
        # Simular el cálculo actual
        valor = Decimal('3000000')
        total = Decimal('3615000')
        # Cálculo con float (comportamiento actual)
        pct_float = round(float(valor) / float(total) * 100, 2)
        # Cálculo correcto con Decimal
        pct_decimal = (valor / total * 100).quantize(Decimal('0.01'))

        # Ambos producen el mismo valor en este caso específico
        # pero pueden diferir en casos límite por representación binaria
        assert abs(Decimal(str(pct_float)) - pct_decimal) < Decimal('0.01'), (
            "Para este valor el float es suficientemente preciso, "
            "pero la convención exige Decimal. Ver M-01."
        )

    def test_m03_generadores_numero_sin_select_for_update(self):
        """
        HALLAZGO M-03 (Mantenibilidad): _generar_numero_op y _generar_numero_pp
        usan .order_by('-id').first() sin select_for_update(), lo que permite
        que dos transacciones simultáneas generen el mismo número.

        Este test documenta la vulnerabilidad de numeración bajo concurrencia.
        Ver AUDITORIA_F4_6_PRESUPUESTO.md — M-03.
        """
        empresa_mock = MagicMock()
        ultimo_op = MagicMock()
        ultimo_op.numero_op = 'OP-2025-0005'

        # Simulamos dos llamadas simultáneas al generador con el mismo estado de BD
        with patch(
            'apps.nomina.application.services.integracion_presupuestal_service'
            '.ObligacionPresupuestal.objects.filter'
        ) as mock_filter:
            mock_filter.return_value.order_by.return_value.first.return_value = ultimo_op

            # Ambas llamadas ven el mismo último OP → generan el mismo número siguiente
            numero_1 = IntegracionPresupuestalNominaService._generar_numero_op(
                empresa_mock, 2025
            )
            numero_2 = IntegracionPresupuestalNominaService._generar_numero_op(
                empresa_mock, 2025
            )

        # Este test documenta que AMBAS LLAMADAS generan el mismo número (el gap)
        assert numero_1 == numero_2 == 'OP-2025-0006', (
            "Sin select_for_update(), dos llamadas simultáneas generan el mismo número. "
            "Ver AUDITORIA_F4_6_PRESUPUESTO.md — M-03."
        )
