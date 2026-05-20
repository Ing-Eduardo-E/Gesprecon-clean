"""
Tests F4.2 — validaciones legales y reglas de dominio del Empleado.

Cubre las reglas del módulo ``apps.nomina.domain.services.validaciones_legales``.
Estos tests son unitarios y NO requieren acceso a base de datos (excepto el
bloque final ``TestFachadaEmpleadoLegal`` que usa un objeto stub puro).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest
from apps.nomina.domain.services import validaciones_legales as vl
from django.core.exceptions import ValidationError

# ---------------------------------------------------------------------------
# 1. Tipo de contrato (CST).
# ---------------------------------------------------------------------------

class TestTipoContrato:
    @pytest.mark.parametrize("tipo", sorted(vl.TIPOS_CONTRATO_VALIDOS))
    def test_acepta_tipos_validos(self, tipo):
        vl.validar_tipo_contrato(tipo)

    def test_rechaza_tipo_desconocido(self):
        with pytest.raises(ValidationError):
            vl.validar_tipo_contrato("freelance")

    def test_rechaza_vacio(self):
        with pytest.raises(ValidationError):
            vl.validar_tipo_contrato("")

    def test_rechaza_none(self):
        with pytest.raises(ValidationError):
            vl.validar_tipo_contrato(None)


class TestDuracionContrato:
    def test_sin_fecha_fin_no_valida(self):
        vl.validar_duracion_contrato(
            tipo_contrato="termino_fijo",
            fecha_ingreso=date(2026, 1, 1),
            fecha_fin=None,
        )

    def test_fecha_fin_anterior_a_ingreso_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_duracion_contrato(
                tipo_contrato="termino_fijo",
                fecha_ingreso=date(2026, 6, 1),
                fecha_fin=date(2026, 1, 1),
            )

    def test_termino_fijo_excede_3_anios_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_duracion_contrato(
                tipo_contrato="termino_fijo",
                fecha_ingreso=date(2026, 1, 1),
                fecha_fin=date(2030, 1, 1),
            )

    def test_termino_fijo_dentro_de_3_anios_ok(self):
        vl.validar_duracion_contrato(
            tipo_contrato="termino_fijo",
            fecha_ingreso=date(2026, 1, 1),
            fecha_fin=date(2028, 6, 1),
        )


class TestObraLabor:
    def test_obra_labor_sin_descripcion_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_obra_labor(tipo_contrato="obra_labor", descripcion_obra="")

    def test_obra_labor_con_descripcion_ok(self):
        vl.validar_obra_labor(
            tipo_contrato="obra_labor",
            descripcion_obra="Construcción de puente vehicular",
        )

    def test_otro_contrato_ignora(self):
        vl.validar_obra_labor(tipo_contrato="termino_indefinido", descripcion_obra=None)


class TestPrestacionServicios:
    def test_rechaza_si_genera_prestaciones(self):
        with pytest.raises(ValidationError):
            vl.validar_prestacion_servicios(
                tipo_contrato="prestacion_servicios",
                genera_prestaciones=True,
            )

    def test_rechaza_si_aporta_a_eps(self):
        with pytest.raises(ValidationError):
            vl.validar_prestacion_servicios(
                tipo_contrato="prestacion_servicios",
                aporta_a_eps_empleador=True,
            )

    def test_ok_default(self):
        vl.validar_prestacion_servicios(tipo_contrato="prestacion_servicios")

    def test_no_aplica_a_otros_contratos(self):
        vl.validar_prestacion_servicios(
            tipo_contrato="termino_indefinido",
            genera_prestaciones=True,
        )


class TestAprendiz:
    @pytest.mark.parametrize("cotizante", ["12", "19"])
    def test_aprendiz_acepta_pila_12_y_19(self, cotizante):
        vl.validar_aprendiz(tipo_contrato="aprendizaje", tipo_cotizante_pila=cotizante)

    def test_aprendiz_rechaza_pila_01(self):
        with pytest.raises(ValidationError):
            vl.validar_aprendiz(tipo_contrato="aprendizaje", tipo_cotizante_pila="01")

    def test_otro_contrato_ignora(self):
        vl.validar_aprendiz(tipo_contrato="termino_indefinido", tipo_cotizante_pila="01")


class TestPasante:
    def test_pasante_acepta_pila_23(self):
        vl.validar_pasante(tipo_contrato="pasante", tipo_cotizante_pila="23")

    def test_pasante_rechaza_pila_12(self):
        with pytest.raises(ValidationError):
            vl.validar_pasante(tipo_contrato="pasante", tipo_cotizante_pila="12")


# ---------------------------------------------------------------------------
# 2. Ley 100 — afiliaciones.
# ---------------------------------------------------------------------------

class TestAfiliaciones:
    def test_eps_obligatoria_contrato_laboral(self):
        with pytest.raises(ValidationError):
            vl.validar_eps(eps_id=None, tipo_contrato="termino_indefinido")

    def test_eps_opcional_para_prestacion(self):
        vl.validar_eps(eps_id=None, tipo_contrato="prestacion_servicios")

    def test_pension_obligatoria(self):
        with pytest.raises(ValidationError):
            vl.validar_fondo_pension(fondo_pension_id=None, tipo_contrato="termino_fijo")

    def test_pension_ok_si_existe(self):
        vl.validar_fondo_pension(fondo_pension_id=42, tipo_contrato="termino_fijo")

    def test_cesantias_obligatorias(self):
        with pytest.raises(ValidationError):
            vl.validar_fondo_cesantias(
                fondo_cesantias_id=None, tipo_contrato="termino_indefinido"
            )

    def test_arl_obligatoria_para_laboral(self):
        with pytest.raises(ValidationError):
            vl.validar_arl(
                arl_id=None, clase_riesgo="I", tipo_contrato="termino_indefinido"
            )

    def test_arl_clase_riesgo_invalida(self):
        with pytest.raises(ValidationError):
            vl.validar_arl(
                arl_id=1, clase_riesgo="VI", tipo_contrato="termino_indefinido"
            )

    def test_arl_ok(self):
        vl.validar_arl(arl_id=1, clase_riesgo="III", tipo_contrato="termino_indefinido")

    def test_caja_compensacion_obligatoria(self):
        with pytest.raises(ValidationError):
            vl.validar_caja_compensacion(
                caja_compensacion_id=None, tipo_contrato="termino_indefinido"
            )

    def test_caja_opcional_aprendiz(self):
        vl.validar_caja_compensacion(
            caja_compensacion_id=None, tipo_contrato="aprendizaje"
        )


# ---------------------------------------------------------------------------
# 3. PILA.
# ---------------------------------------------------------------------------

class TestTipoCotizantePILA:
    @pytest.mark.parametrize("cot", sorted(vl.TIPOS_COTIZANTE_VALIDOS))
    def test_acepta_codigos_resolucion_2388(self, cot):
        vl.validar_tipo_cotizante(cot)

    def test_rechaza_codigo_no_listado(self):
        with pytest.raises(ValidationError):
            vl.validar_tipo_cotizante("99")

    def test_coherencia_termino_indefinido_requiere_01(self):
        with pytest.raises(ValidationError):
            vl.validar_coherencia_tipo_cotizante(
                tipo_contrato="termino_indefinido", tipo_cotizante="23"
            )

    def test_coherencia_aprendizaje_acepta_19(self):
        vl.validar_coherencia_tipo_cotizante(
            tipo_contrato="aprendizaje", tipo_cotizante="19"
        )

    def test_coherencia_prestacion_requiere_03(self):
        with pytest.raises(ValidationError):
            vl.validar_coherencia_tipo_cotizante(
                tipo_contrato="prestacion_servicios", tipo_cotizante="01"
            )


class TestIBC:
    def test_ibc_menor_a_smlmv_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_ibc_minimo(ibc=Decimal("500000"), smlmv=Decimal("1423500"))

    def test_ibc_igual_a_smlmv_ok(self):
        vl.validar_ibc_minimo(ibc=Decimal("1423500"), smlmv=Decimal("1423500"))

    def test_ibc_excede_25_smlmv_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_ibc_maximo(
                ibc=Decimal("40000000"), smlmv=Decimal("1423500")
            )

    def test_ibc_dentro_de_25_smlmv_ok(self):
        vl.validar_ibc_maximo(
            ibc=Decimal("35587500"), smlmv=Decimal("1423500")  # 25 SMLMV exactos
        )

    def test_ibc_invalido_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_ibc_minimo(ibc="no-numero")


# ---------------------------------------------------------------------------
# 4. Tributarias (ET Art. 383).
# ---------------------------------------------------------------------------

class TestProcedimientoRetencion:
    @pytest.mark.parametrize("proc", ["1", "2"])
    def test_acepta_1_y_2(self, proc):
        vl.validar_procedimiento_retencion(proc)

    def test_rechaza_otro(self):
        with pytest.raises(ValidationError):
            vl.validar_procedimiento_retencion("3")

    def test_rechaza_none(self):
        with pytest.raises(ValidationError):
            vl.validar_procedimiento_retencion(None)


# ---------------------------------------------------------------------------
# 5. Salario.
# ---------------------------------------------------------------------------

SMLMV = Decimal("1423500")


class TestSalarioMinimo:
    def test_rechaza_negativo(self):
        with pytest.raises(ValidationError):
            vl.validar_salario_minimo(
                salario=Decimal("-1"), tipo_contrato="termino_indefinido", smlmv=SMLMV
            )

    def test_termino_indefinido_requiere_smlmv(self):
        with pytest.raises(ValidationError):
            vl.validar_salario_minimo(
                salario=SMLMV - Decimal("1"),
                tipo_contrato="termino_indefinido",
                smlmv=SMLMV,
            )

    def test_termino_indefinido_smlmv_exacto_ok(self):
        vl.validar_salario_minimo(
            salario=SMLMV, tipo_contrato="termino_indefinido", smlmv=SMLMV
        )

    def test_aprendiz_piso_50_pct(self):
        vl.validar_salario_minimo(
            salario=SMLMV * Decimal("0.5"),
            tipo_contrato="aprendizaje",
            smlmv=SMLMV,
        )

    def test_aprendiz_bajo_piso_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_salario_minimo(
                salario=SMLMV * Decimal("0.4"),
                tipo_contrato="aprendizaje",
                smlmv=SMLMV,
            )

    def test_prestacion_no_aplica_piso(self):
        vl.validar_salario_minimo(
            salario=Decimal("100"),
            tipo_contrato="prestacion_servicios",
            smlmv=SMLMV,
        )


class TestSalarioIntegral:
    def test_no_aplica_si_no_es_integral(self):
        vl.validar_salario_integral(
            salario=Decimal("1000000"),
            es_salario_integral=False,
            smlmv=SMLMV,
        )

    def test_integral_menor_a_13_smlmv_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_salario_integral(
                salario=SMLMV * Decimal("10"),
                es_salario_integral=True,
                smlmv=SMLMV,
            )

    def test_integral_13_smlmv_ok(self):
        vl.validar_salario_integral(
            salario=SMLMV * Decimal("13"),
            es_salario_integral=True,
            smlmv=SMLMV,
        )


class TestAuxilioTransporte:
    def test_no_aplica_si_no_lo_recibe(self):
        vl.validar_auxilio_transporte(
            salario=SMLMV * Decimal("5"),
            recibe_auxilio_transporte=False,
            smlmv=SMLMV,
        )

    def test_supera_2_smlmv_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_auxilio_transporte(
                salario=SMLMV * Decimal("3"),
                recibe_auxilio_transporte=True,
                smlmv=SMLMV,
            )

    def test_dentro_de_2_smlmv_ok(self):
        vl.validar_auxilio_transporte(
            salario=SMLMV * Decimal("1.8"),
            recibe_auxilio_transporte=True,
            smlmv=SMLMV,
        )

    def test_directivo_no_recibe(self):
        with pytest.raises(ValidationError):
            vl.validar_auxilio_transporte(
                salario=SMLMV,
                recibe_auxilio_transporte=True,
                categoria="DIRECTIVO",
                smlmv=SMLMV,
            )


class TestExclusionAuxilios:
    def test_no_pueden_coexistir(self):
        with pytest.raises(ValidationError):
            vl.validar_exclusion_auxilios(
                recibe_auxilio_transporte=True,
                recibe_auxilio_conectividad=True,
            )

    def test_solo_transporte_ok(self):
        vl.validar_exclusion_auxilios(
            recibe_auxilio_transporte=True,
            recibe_auxilio_conectividad=False,
        )

    def test_solo_conectividad_ok(self):
        vl.validar_exclusion_auxilios(
            recibe_auxilio_transporte=False,
            recibe_auxilio_conectividad=True,
        )

    def test_ninguno_ok(self):
        vl.validar_exclusion_auxilios(
            recibe_auxilio_transporte=False,
            recibe_auxilio_conectividad=False,
        )


# ---------------------------------------------------------------------------
# 6. Categoría.
# ---------------------------------------------------------------------------

class TestCategoria:
    @pytest.mark.parametrize("cat", ["ADMINISTRATIVO", "OPERATIVO", "DIRECTIVO"])
    def test_acepta_validas(self, cat):
        vl.validar_categoria(cat)

    def test_acepta_minusculas(self):
        vl.validar_categoria("operativo")

    def test_rechaza_inexistente(self):
        with pytest.raises(ValidationError):
            vl.validar_categoria("VICEPRESIDENTE")

    def test_rechaza_vacio(self):
        with pytest.raises(ValidationError):
            vl.validar_categoria("")


# ---------------------------------------------------------------------------
# 7. Retiro.
# ---------------------------------------------------------------------------

class TestMotivoRetiro:
    @pytest.mark.parametrize("motivo", sorted(vl.MOTIVOS_RETIRO_VALIDOS))
    def test_acepta_motivos_catalogo(self, motivo):
        vl.validar_motivo_retiro(motivo)

    def test_rechaza_motivo_no_listado(self):
        with pytest.raises(ValidationError):
            vl.validar_motivo_retiro("aburrimiento")

    def test_rechaza_none(self):
        with pytest.raises(ValidationError):
            vl.validar_motivo_retiro(None)


class TestPreavisoTerminoFijo:
    def test_no_aplica_a_otro_contrato(self):
        vl.validar_preaviso_termino_fijo(
            tipo_contrato="termino_indefinido",
            fecha_aviso=None,
            fecha_retiro=None,
        )

    def test_termino_fijo_requiere_fechas(self):
        with pytest.raises(ValidationError):
            vl.validar_preaviso_termino_fijo(
                tipo_contrato="termino_fijo",
                fecha_aviso=None,
                fecha_retiro=date(2026, 6, 1),
            )

    def test_preaviso_menor_30_dias_rechaza(self):
        with pytest.raises(ValidationError):
            vl.validar_preaviso_termino_fijo(
                tipo_contrato="termino_fijo",
                fecha_aviso=date(2026, 5, 20),
                fecha_retiro=date(2026, 6, 1),
            )

    def test_preaviso_30_dias_ok(self):
        vl.validar_preaviso_termino_fijo(
            tipo_contrato="termino_fijo",
            fecha_aviso=date(2026, 5, 1),
            fecha_retiro=date(2026, 6, 1),
        )


# ---------------------------------------------------------------------------
# 8. Revalidación condicional.
# ---------------------------------------------------------------------------

class TestRevalidacionRequerida:
    def test_sin_cambios_no_requiere(self):
        assert vl.revalidacion_requerida([]) is False
        assert vl.revalidacion_requerida(None) is False

    def test_cambio_de_campo_no_relevante_no_requiere(self):
        assert vl.revalidacion_requerida(["cargo", "area"]) is False

    def test_cambio_de_salario_si_requiere(self):
        assert vl.revalidacion_requerida(["salario_base"]) is True

    def test_cambio_de_tipo_contrato_si_requiere(self):
        assert vl.revalidacion_requerida(["tipo_contrato"]) is True


# ---------------------------------------------------------------------------
# 9. Fachada — validar_empleado_legal_basico.
# ---------------------------------------------------------------------------

def _empleado_valido():
    return SimpleNamespace(
        tipo_contrato="termino_indefinido",
        tipo_salario="ordinario",
        estado="activo",
        tipo_cotizante_pila="01",
        salario_base=SMLMV,
        subsidio_transporte=False,
        auxilio_conectividad=False,
        area="Operaciones",
        descripcion_obra_labor=None,
        categoria="OPERATIVO",
    )


class TestFachadaEmpleadoLegal:
    def test_empleado_valido_pasa(self):
        vl.validar_empleado_legal_basico(_empleado_valido())

    def test_tipo_contrato_invalido(self):
        emp = _empleado_valido()
        emp.tipo_contrato = "freelance"
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_tipo_salario_invalido(self):
        emp = _empleado_valido()
        emp.tipo_salario = "mixto"
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_estado_invalido(self):
        emp = _empleado_valido()
        emp.estado = "desconocido"
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_cotizante_incoherente(self):
        emp = _empleado_valido()
        emp.tipo_cotizante_pila = "23"  # estudiante en término indefinido
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_salario_bajo_smlmv(self):
        emp = _empleado_valido()
        emp.salario_base = Decimal("100000")
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_salario_integral_bajo(self):
        emp = _empleado_valido()
        emp.tipo_salario = "integral"
        emp.salario_base = SMLMV * Decimal("5")
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_auxilios_coexisten_rechaza(self):
        emp = _empleado_valido()
        emp.subsidio_transporte = True
        emp.auxilio_conectividad = True
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_auxilio_transporte_con_salario_alto(self):
        emp = _empleado_valido()
        emp.salario_base = SMLMV * Decimal("3")
        emp.subsidio_transporte = True
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)

    def test_obra_labor_sin_descripcion(self):
        emp = _empleado_valido()
        emp.tipo_contrato = "obra_labor"
        emp.area = None
        emp.descripcion_obra_labor = None
        with pytest.raises(ValidationError):
            vl.validar_empleado_legal_basico(emp)


# ---------------------------------------------------------------------------
# 10. Fachada — afiliaciones (opt-in).
# ---------------------------------------------------------------------------

class TestFachadaAfiliaciones:
    def test_afiliaciones_completas_ok(self):
        emp = SimpleNamespace(
            tipo_contrato="termino_indefinido",
            eps_id=1,
            fondo_pension_id=2,
            fondo_cesantias_id=3,
            arl_id=4,
            clase_riesgo_arl="I",
            caja_compensacion_id=5,
        )
        vl.validar_empleado_afiliaciones(emp)

    def test_afiliaciones_faltantes_rechaza(self):
        emp = SimpleNamespace(
            tipo_contrato="termino_indefinido",
            eps_id=None,
            fondo_pension_id=None,
            fondo_cesantias_id=None,
            arl_id=None,
            clase_riesgo_arl=None,
            caja_compensacion_id=None,
        )
        with pytest.raises(ValidationError):
            vl.validar_empleado_afiliaciones(emp)

    def test_prestacion_servicios_no_requiere_afiliaciones(self):
        emp = SimpleNamespace(
            tipo_contrato="prestacion_servicios",
            eps_id=None,
            fondo_pension_id=None,
            fondo_cesantias_id=None,
            arl_id=None,
            clase_riesgo_arl=None,
            caja_compensacion_id=None,
        )
        vl.validar_empleado_afiliaciones(emp)
