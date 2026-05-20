"""
F4.1 — Tests unitarios para los nuevos servicios de dominio:

- ``apps.nomina.domain.services.normalizacion_empleado``
- ``apps.nomina.domain.services.validaciones_empleado``
- ``apps.nomina.domain.services.eventos_nomina``  (stub)
- ``apps.nomina.application.use_cases.empleados_integracion``

Filosofía: pruebas puras (sin DB) para los normalizadores/validadores, y
pruebas mínimas con DB para los use cases (vincular / sincronizar).

Ejecutar:
    pytest backend/apps/nomina/tests/unit/test_f41_empleado_integracion.py -v
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from apps.nomina.application.use_cases.empleados_integracion import (
    CAMPOS_REPLICABLES_DESDE_BENEFICIARIO,
    sincronizar_empleado_desde_beneficiario,
    vincular_beneficiario_a_empleado,
)
from apps.nomina.domain.services.eventos_nomina import (
    CAMPOS_OBSERVABLES_EMPLEADO,
    TOPIC_EMPLEADO_ACTUALIZADO,
    TOPIC_EMPLEADO_CREADO,
    TOPIC_EMPLEADO_RETIRADO,
    diff_observables_empleado,
    emitir_empleado_actualizado,
    emitir_empleado_creado,
    snapshot_observables_empleado,
)
from apps.nomina.domain.services.normalizacion_empleado import (
    normalizar_area,
    normalizar_cargo,
    normalizar_codigo_empleado,
    normalizar_numero_cuenta,
    normalizar_salario,
    normalizar_telefono,
    normalizar_tipo_cuenta,
)
from apps.nomina.domain.services.validaciones_empleado import (
    validar_beneficiario_para_empleado,
    validar_cambio_cargo,
    validar_cambio_salario,
    validar_datos_bancarios,
    validar_empleado_editable,
    validar_estado_empleado,
    validar_fechas_contrato,
    validar_retiro,
    validar_tipo_contrato,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
)
from django.core.exceptions import ValidationError
from django.test import TestCase

# ===========================================================================
# 1) Normalización (pruebas puras, sin DB)
# ===========================================================================

class TestNormalizacionEmpleado:
    """Funciones puras, idempotentes."""

    def test_codigo_uppercase_y_strip(self):
        assert normalizar_codigo_empleado("  emp-001  ") == "EMP-001"

    def test_codigo_vacio_devuelve_cadena_vacia(self):
        assert normalizar_codigo_empleado(None) == ""
        assert normalizar_codigo_empleado("") == ""

    def test_codigo_idempotente(self):
        v = normalizar_codigo_empleado("emp-001")
        assert normalizar_codigo_empleado(v) == v

    def test_cargo_colapsa_espacios(self):
        assert normalizar_cargo("  Tesorero   General ") == "Tesorero General"

    def test_area_alias_de_cargo(self):
        assert normalizar_area("  Contabilidad  ") == "Contabilidad"

    def test_telefono_solo_digitos_y_prefijo(self):
        assert normalizar_telefono("(+57) 301 234-5678") == "+573012345678"
        assert normalizar_telefono("601-555 1234") == "6015551234"

    def test_numero_cuenta_solo_digitos(self):
        assert normalizar_numero_cuenta(" 123-456 789 ") == "123456789"

    def test_tipo_cuenta_canonico_ahorros(self):
        assert normalizar_tipo_cuenta("ahorros") == "AHORROS"
        assert normalizar_tipo_cuenta("CTA AHORROS") == "AHORROS"
        assert normalizar_tipo_cuenta("ahorro") == "AHORROS"

    def test_tipo_cuenta_canonico_corriente(self):
        assert normalizar_tipo_cuenta("corriente") == "CORRIENTE"
        assert normalizar_tipo_cuenta("cta corriente") == "CORRIENTE"

    def test_tipo_cuenta_desconocido_devuelve_uppercase(self):
        assert normalizar_tipo_cuenta("plan z") == "PLAN Z"

    def test_salario_a_decimal_2_dp(self):
        assert normalizar_salario(1500000) == Decimal("1500000.00")
        assert normalizar_salario("1500000.5") == Decimal("1500000.50")
        assert normalizar_salario(None) == Decimal("0.00")
        assert normalizar_salario("abc") == Decimal("0.00")


# ===========================================================================
# 2) Validaciones (pruebas puras o con stubs)
# ===========================================================================

class _StubBeneficiario:
    """Stub liviano para validaciones que no requieren DB."""

    def __init__(self, **kwargs):
        defaults = {
            "tipo_persona": "NATURAL",
            "tipo_beneficiario": "EMPLEADO",
            "estado": "ACTIVO",
            "numero_identificacion": "12345678",
            "primer_nombre": "Juan",
            "primer_apellido": "Pérez",
        }
        defaults.update(kwargs)
        for k, v in defaults.items():
            setattr(self, k, v)


class TestValidacionesBeneficiario:

    def test_beneficiario_valido_pasa(self):
        validar_beneficiario_para_empleado(_StubBeneficiario())

    def test_rechaza_persona_juridica(self):
        with pytest.raises(ValidationError):
            validar_beneficiario_para_empleado(
                _StubBeneficiario(tipo_persona="JURIDICA")
            )

    def test_rechaza_tipo_no_empleado(self):
        with pytest.raises(ValidationError):
            validar_beneficiario_para_empleado(
                _StubBeneficiario(tipo_beneficiario="PROVEEDOR")
            )

    def test_acepta_aprendiz(self):
        validar_beneficiario_para_empleado(
            _StubBeneficiario(tipo_beneficiario="APRENDIZ")
        )

    def test_rechaza_bloqueado(self):
        with pytest.raises(ValidationError):
            validar_beneficiario_para_empleado(
                _StubBeneficiario(estado="BLOQUEADO")
            )

    def test_rechaza_sin_identificacion(self):
        with pytest.raises(ValidationError):
            validar_beneficiario_para_empleado(
                _StubBeneficiario(numero_identificacion="")
            )

    def test_rechaza_sin_primer_apellido(self):
        with pytest.raises(ValidationError):
            validar_beneficiario_para_empleado(
                _StubBeneficiario(primer_apellido="")
            )


class TestValidacionesBancarias:

    def test_todos_vacios_es_valido(self):
        validar_datos_bancarios(banco_id=None, tipo_cuenta=None, numero_cuenta=None)

    def test_todos_provistos_y_consistentes(self):
        validar_datos_bancarios(
            banco_id=7, tipo_cuenta="AHORROS", numero_cuenta="1234567890"
        )

    def test_parcialmente_provistos_falla(self):
        with pytest.raises(ValidationError):
            validar_datos_bancarios(
                banco_id=7, tipo_cuenta="AHORROS", numero_cuenta=None
            )

    def test_tipo_cuenta_invalido_falla(self):
        with pytest.raises(ValidationError):
            validar_datos_bancarios(
                banco_id=7, tipo_cuenta="CRIPTO", numero_cuenta="123"
            )

    def test_numero_cuenta_con_letras_falla(self):
        with pytest.raises(ValidationError):
            validar_datos_bancarios(
                banco_id=7, tipo_cuenta="AHORROS", numero_cuenta="12AB34"
            )


class TestValidacionesContractuales:

    def test_tipo_contrato_valido(self):
        validar_tipo_contrato("termino_indefinido")

    def test_tipo_contrato_invalido(self):
        with pytest.raises(ValidationError):
            validar_tipo_contrato("freelance")

    def test_estado_valido(self):
        validar_estado_empleado("activo")

    def test_estado_invalido(self):
        with pytest.raises(ValidationError):
            validar_estado_empleado("retirado_temporal")

    def test_fechas_sin_ingreso_falla(self):
        with pytest.raises(ValidationError):
            validar_fechas_contrato(fecha_ingreso=None, fecha_retiro=None)

    def test_retiro_anterior_a_ingreso_falla(self):
        with pytest.raises(ValidationError):
            validar_fechas_contrato(
                fecha_ingreso=date(2024, 6, 1),
                fecha_retiro=date(2024, 5, 1),
            )

    def test_empleado_retirado_no_editable(self):
        with pytest.raises(ValidationError):
            validar_empleado_editable("retirado")


class TestValidacionCambioSalario:

    def test_cambio_valido(self):
        validar_cambio_salario(
            salario_actual=Decimal("1500000"),
            nuevo_salario=Decimal("1700000"),
            fecha_efectiva=date(2025, 6, 1),
            fecha_ingreso=date(2024, 1, 1),
        )

    def test_salario_negativo_falla(self):
        with pytest.raises(ValidationError):
            validar_cambio_salario(
                salario_actual=Decimal("1500000"),
                nuevo_salario=Decimal("-1"),
                fecha_efectiva=date(2025, 6, 1),
                fecha_ingreso=date(2024, 1, 1),
            )

    def test_salario_igual_al_actual_falla(self):
        with pytest.raises(ValidationError):
            validar_cambio_salario(
                salario_actual=Decimal("1500000"),
                nuevo_salario=Decimal("1500000"),
                fecha_efectiva=date(2025, 6, 1),
                fecha_ingreso=date(2024, 1, 1),
            )

    def test_fecha_efectiva_anterior_a_ingreso_falla(self):
        with pytest.raises(ValidationError):
            validar_cambio_salario(
                salario_actual=Decimal("1500000"),
                nuevo_salario=Decimal("1700000"),
                fecha_efectiva=date(2023, 6, 1),
                fecha_ingreso=date(2024, 1, 1),
            )

    def test_salario_bajo_minimo_falla(self):
        with pytest.raises(ValidationError):
            validar_cambio_salario(
                salario_actual=Decimal("1500000"),
                nuevo_salario=Decimal("1000000"),
                fecha_efectiva=date(2025, 6, 1),
                fecha_ingreso=date(2024, 1, 1),
                salario_minimo=Decimal("1423500"),
            )


class TestValidacionCambioCargo:

    def test_cambio_valido(self):
        validar_cambio_cargo(
            cargo_actual="Tesorero",
            nuevo_cargo="Director Financiero",
            fecha_efectiva=date(2025, 6, 1),
            fecha_ingreso=date(2024, 1, 1),
        )

    def test_cargo_vacio_falla(self):
        with pytest.raises(ValidationError):
            validar_cambio_cargo(
                cargo_actual="Tesorero",
                nuevo_cargo="",
                fecha_efectiva=date(2025, 6, 1),
                fecha_ingreso=date(2024, 1, 1),
            )

    def test_cargo_igual_falla(self):
        with pytest.raises(ValidationError):
            validar_cambio_cargo(
                cargo_actual="Tesorero",
                nuevo_cargo="Tesorero",
                fecha_efectiva=date(2025, 6, 1),
                fecha_ingreso=date(2024, 1, 1),
            )


class TestValidacionRetiro:

    def test_retiro_valido(self):
        validar_retiro(
            estado_actual="activo",
            fecha_ingreso=date(2024, 1, 1),
            fecha_retiro=date(2025, 6, 30),
        )

    def test_ya_retirado_falla(self):
        with pytest.raises(ValidationError):
            validar_retiro(
                estado_actual="retirado",
                fecha_ingreso=date(2024, 1, 1),
                fecha_retiro=date(2025, 6, 30),
            )

    def test_retiro_antes_de_ingreso_falla(self):
        with pytest.raises(ValidationError):
            validar_retiro(
                estado_actual="activo",
                fecha_ingreso=date(2025, 6, 1),
                fecha_retiro=date(2024, 1, 1),
            )

    def test_motivo_blanco_falla(self):
        with pytest.raises(ValidationError):
            validar_retiro(
                estado_actual="activo",
                fecha_ingreso=date(2024, 1, 1),
                fecha_retiro=date(2025, 6, 30),
                motivo="   ",
            )


# ===========================================================================
# 3) Eventos de nómina (F4.9: implementación real con outbox)
# ===========================================================================

class TestEventosNominaStub(TestCase):
    """
    Verificaciones de contrato: topics correctos, interfaz pública y que
    los emitters no lanzan excepciones. En TestCase, on_commit no ejecuta
    callbacks (la transacción nunca hace commit real), así que no se
    persiste en OutboxEvent — solo se prueba que no se lanza.
    """

    def test_topics_definidos(self):
        assert TOPIC_EMPLEADO_CREADO == "nomina.empleado.creado.v1"
        assert TOPIC_EMPLEADO_ACTUALIZADO == "nomina.empleado.actualizado.v1"
        assert TOPIC_EMPLEADO_RETIRADO == "nomina.empleado.retirado.v1"

    def test_campos_observables_no_incluyen_datos_personales(self):
        # Los datos personales viven en Beneficiario; el evento de Empleado
        # NO debe redundarlos.
        for prohibido in (
            "primer_nombre",
            "primer_apellido",
            "tipo_identificacion",
            "numero_identificacion",
        ):
            assert prohibido not in CAMPOS_OBSERVABLES_EMPLEADO

    def test_snapshot_y_diff(self):
        class _E:
            codigo = "EMP-1"
            cargo = "Tesorero"
            estado = "activo"
            salario_base = Decimal("1500000")

            def __getattr__(self, item):
                return None

        antes = snapshot_observables_empleado(_E())
        e2 = _E()
        e2.cargo = "Director"
        e2.salario_base = Decimal("2000000")
        despues = snapshot_observables_empleado(e2)
        cambios = diff_observables_empleado(antes, despues)
        assert set(cambios.keys()) == {"cargo", "salario_base"}
        assert cambios["cargo"] == ["Tesorero", "Director"]

    def test_emitir_creado_no_lanza(self):
        class _E:
            pk = 1
            def __getattr__(self, item):
                return None
        emitir_empleado_creado(_E())  # No debe lanzar.

    def test_emitir_actualizado_devuelve_false_sin_cambios(self):
        class _E:
            pk = 1
        assert emitir_empleado_actualizado(_E(), {}) is False

    def test_emitir_actualizado_devuelve_true_con_cambios(self):
        class _E:
            pk = 1
        assert emitir_empleado_actualizado(
            _E(), {"cargo": ["A", "B"]}
        ) is True


# ===========================================================================
# 4) Use cases — vincular + sincronizar (requieren DB)
# ===========================================================================

class TestVincularBeneficiarioAEmpleado(TestCase):

    def setUp(self):
        self.empresa = crear_empresa(tag="F41V")
        self.beneficiario = crear_beneficiario(self.empresa)

    def test_vincular_crea_empleado(self):
        emp = vincular_beneficiario_a_empleado(
            beneficiario=self.beneficiario,
            empresa=self.empresa,
            codigo=" emp-100 ",
            cargo="  Tesorero  General ",
            fecha_ingreso=date(2024, 3, 1),
            salario_base=Decimal("1500000"),
            tipo_contrato="termino_indefinido",
        )
        self.assertEqual(emp.codigo, "EMP-100")
        self.assertEqual(emp.cargo, "Tesorero General")
        self.assertEqual(emp.beneficiario_id, self.beneficiario.id)
        self.assertEqual(emp.estado, "activo")

    def test_vincular_rechaza_beneficiario_no_natural(self):
        # Cambiamos a un tipo_beneficiario no apto (PROVEEDOR sigue siendo
        # NATURAL pero no es elegible para nómina). Esto evita el full_clean
        # de persona jurídica que exige razón social.
        self.beneficiario.tipo_beneficiario = "PROVEEDOR"
        self.beneficiario.save(update_fields=["tipo_beneficiario"])
        with self.assertRaises(ValidationError):
            vincular_beneficiario_a_empleado(
                beneficiario=self.beneficiario,
                empresa=self.empresa,
                codigo="EMP-1",
                cargo="X",
                fecha_ingreso=date(2024, 1, 1),
                salario_base=Decimal("1500000"),
                tipo_contrato="termino_indefinido",
            )

    def test_vincular_rechaza_duplicado(self):
        vincular_beneficiario_a_empleado(
            beneficiario=self.beneficiario,
            empresa=self.empresa,
            codigo="EMP-1",
            cargo="X",
            fecha_ingreso=date(2024, 1, 1),
            salario_base=Decimal("1500000"),
            tipo_contrato="termino_indefinido",
        )
        with self.assertRaises(ValidationError):
            vincular_beneficiario_a_empleado(
                beneficiario=self.beneficiario,
                empresa=self.empresa,
                codigo="EMP-2",
                cargo="Y",
                fecha_ingreso=date(2024, 1, 1),
                salario_base=Decimal("1500000"),
                tipo_contrato="termino_indefinido",
            )

    def test_vincular_rechaza_tipo_contrato_invalido(self):
        with self.assertRaises(ValidationError):
            vincular_beneficiario_a_empleado(
                beneficiario=self.beneficiario,
                empresa=self.empresa,
                codigo="EMP-1",
                cargo="X",
                fecha_ingreso=date(2024, 1, 1),
                salario_base=Decimal("1500000"),
                tipo_contrato="freelance",
            )


class TestSincronizarEmpleadoDesdeBeneficiario(TestCase):

    def setUp(self):
        self.empresa = crear_empresa(tag="F41S")
        self.empleado = crear_empleado(self.empresa)

    def test_sin_beneficiario_no_sincroniza(self):
        # Forzamos un empleado-like sin beneficiario.
        res = sincronizar_empleado_desde_beneficiario(None)
        assert res.sincronizado is False
        assert res.motivo == "sin_beneficiario"

    def test_pull_aplica_cambios_de_cuenta(self):
        # Cambiamos datos bancarios en el Beneficiario.
        ben = self.empleado.beneficiario
        ben.tipo_cuenta = "CORRIENTE"
        ben.numero_cuenta = "9876543210"
        ben.save(update_fields=["tipo_cuenta", "numero_cuenta"])

        res = sincronizar_empleado_desde_beneficiario(self.empleado)
        assert res.sincronizado is True
        assert set(res.campos) == {"tipo_cuenta", "numero_cuenta"}

        self.empleado.refresh_from_db()
        assert self.empleado.tipo_cuenta == "CORRIENTE"
        assert self.empleado.numero_cuenta == "9876543210"

    def test_pull_idempotente_sin_cambios(self):
        # Pull aplica una vez; el segundo pull no toca DB.
        ben = self.empleado.beneficiario
        ben.tipo_cuenta = "CORRIENTE"
        ben.numero_cuenta = "1112223334"
        ben.save(update_fields=["tipo_cuenta", "numero_cuenta"])

        r1 = sincronizar_empleado_desde_beneficiario(self.empleado)
        assert r1.sincronizado is True
        r2 = sincronizar_empleado_desde_beneficiario(self.empleado)
        assert r2.sincronizado is False
        assert r2.motivo == "sin_cambios_reales"

    def test_pull_filtra_campos(self):
        # Solicitar solo 'tipo_cuenta' aunque numero_cuenta también cambió.
        ben = self.empleado.beneficiario
        ben.tipo_cuenta = "CORRIENTE"
        ben.numero_cuenta = "5556667778"
        ben.save(update_fields=["tipo_cuenta", "numero_cuenta"])

        res = sincronizar_empleado_desde_beneficiario(
            self.empleado, campos=["tipo_cuenta"]
        )
        assert res.sincronizado is True
        assert set(res.campos) == {"tipo_cuenta"}
        self.empleado.refresh_from_db()
        assert self.empleado.tipo_cuenta == "CORRIENTE"
        # numero_cuenta NO debió actualizarse.
        assert self.empleado.numero_cuenta != "5556667778"

    def test_campos_replicables_no_incluyen_contractuales(self):
        prohibidos = {"cargo", "salario_base", "tipo_contrato", "estado"}
        assert prohibidos.isdisjoint(set(CAMPOS_REPLICABLES_DESDE_BENEFICIARIO))
