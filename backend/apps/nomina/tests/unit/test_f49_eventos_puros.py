"""
F4.9 — Tests unitarios PUROS para eventos_nomina (sin BD).

Verifica:
- Constantes de topics.
- Interfaz pública de los emitters (firmas, retornos).
- Que cada emitter llama a ``emit_outbox_event`` con el topic y tenant_id
  correctos (usando mocks).
- Lógica de ``diff_observables_empleado`` y ``snapshot_observables_empleado``.
- ``serialize_for_payload`` y ``build_dedupe_key`` (importados de outbox).

Ejecutar:
    pytest backend/apps/nomina/tests/unit/test_f49_eventos_puros.py -v
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, call, patch

import pytest
from apps.nomina.domain.services.eventos_nomina import (
    CAMPOS_OBSERVABLES_EMPLEADO,
    TOPIC_DIAN_DOCUMENTO_EMITIDO,
    TOPIC_EMPLEADO_ACTUALIZADO,
    TOPIC_EMPLEADO_CARGO_CAMBIADO,
    TOPIC_EMPLEADO_CREADO,
    TOPIC_EMPLEADO_REACTIVADO,
    TOPIC_EMPLEADO_RETIRADO,
    TOPIC_EMPLEADO_SALARIO_CAMBIADO,
    TOPIC_PERIODO_LIQUIDADO,
    TOPIC_PERIODO_PAGADO,
    diff_observables_empleado,
    emitir_dian_documento_emitido,
    emitir_empleado_actualizado,
    emitir_empleado_cargo_cambiado,
    emitir_empleado_creado,
    emitir_empleado_reactivado,
    emitir_empleado_retirado,
    emitir_empleado_salario_cambiado,
    emitir_periodo_liquidado,
    emitir_periodo_pagado,
    snapshot_observables_empleado,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _Empleado:
    """Empleado mínimo en memoria (sin BD)."""

    pk = 42
    empresa_id = 7
    fecha_retiro = date(2025, 6, 30)

    codigo = "EMP-001"
    cargo = "Tesorero"
    area = "Finanzas"
    tipo_asignacion_cc = "directo"
    centro_costo_id = None
    tipo_contrato = "termino_indefinido"
    tipo_salario = "fijo"
    fecha_ingreso = date(2024, 1, 1)
    salario_base = Decimal("1_500_000")
    subsidio_transporte = Decimal("0")
    subsidio_alimentacion = Decimal("0")
    auxilio_conectividad = Decimal("0")
    eps_id = None
    fondo_pension_id = None
    fondo_cesantias_id = None
    caja_compensacion_id = None
    arl_id = None
    clase_riesgo_arl = "I"
    tipo_cotizante_pila = "01"
    banco_id = None
    tipo_cuenta = "ahorros"
    numero_cuenta = "123456789"
    estado = "activo"
    es_salario_integral = False
    alto_riesgo_pension = False
    tiene_horas_extras = False


# Parche común: intercept en el módulo origen para evitar problemas con imports diferidos.
PATCH_EMIT = "apps.comun.services.outbox.emit_outbox_event"


# ===========================================================================
# 1) Constantes de topics
# ===========================================================================

class TestTopicConstantes:

    def test_empleado_creado(self):
        assert TOPIC_EMPLEADO_CREADO == "nomina.empleado.creado.v1"

    def test_empleado_actualizado(self):
        assert TOPIC_EMPLEADO_ACTUALIZADO == "nomina.empleado.actualizado.v1"

    def test_empleado_retirado(self):
        assert TOPIC_EMPLEADO_RETIRADO == "nomina.empleado.retirado.v1"

    def test_empleado_reactivado(self):
        assert TOPIC_EMPLEADO_REACTIVADO == "nomina.empleado.reactivado.v1"

    def test_empleado_salario_cambiado(self):
        assert TOPIC_EMPLEADO_SALARIO_CAMBIADO == "nomina.empleado.salario_cambiado.v1"

    def test_empleado_cargo_cambiado(self):
        assert TOPIC_EMPLEADO_CARGO_CAMBIADO == "nomina.empleado.cargo_cambiado.v1"

    def test_periodo_liquidado(self):
        assert TOPIC_PERIODO_LIQUIDADO == "nomina.periodo.liquidado.v1"

    def test_periodo_pagado(self):
        assert TOPIC_PERIODO_PAGADO == "nomina.periodo.pagado.v1"

    def test_dian_documento_emitido(self):
        assert TOPIC_DIAN_DOCUMENTO_EMITIDO == "nomina.dian.documento_emitido.v1"


# ===========================================================================
# 2) snapshot y diff
# ===========================================================================

class TestSnapshotDiffObservables:

    def test_snapshot_incluye_todos_los_campos(self):
        emp = _Empleado()
        snap = snapshot_observables_empleado(emp)
        for campo in CAMPOS_OBSERVABLES_EMPLEADO:
            assert campo in snap, f"falta campo '{campo}' en snapshot"

    def test_snapshot_no_incluye_datos_personales(self):
        snap = snapshot_observables_empleado(_Empleado())
        for prohibido in ("primer_nombre", "primer_apellido", "numero_identificacion"):
            assert prohibido not in snap

    def test_diff_sin_cambios_devuelve_vacio(self):
        emp = _Empleado()
        antes = snapshot_observables_empleado(emp)
        despues = snapshot_observables_empleado(emp)
        assert diff_observables_empleado(antes, despues) == {}

    def test_diff_detecta_cambios(self):
        emp1 = _Empleado()
        emp2 = _Empleado()
        emp2.cargo = "Director"
        emp2.salario_base = Decimal("2_000_000")

        antes = snapshot_observables_empleado(emp1)
        despues = snapshot_observables_empleado(emp2)
        cambios = diff_observables_empleado(antes, despues)

        assert set(cambios.keys()) == {"cargo", "salario_base"}
        assert cambios["cargo"] == ["Tesorero", "Director"]
        assert cambios["salario_base"] == [Decimal("1_500_000"), Decimal("2_000_000")]

    def test_diff_solo_campos_observables(self):
        """Un campo fuera de CAMPOS_OBSERVABLES no genera diff aunque cambie."""
        antes = {"codigo": "A", "campo_extra": "X"}
        despues = {"codigo": "B", "campo_extra": "Y"}
        cambios = diff_observables_empleado(antes, despues)
        # "campo_extra" no está en CAMPOS_OBSERVABLES_EMPLEADO → no aparece
        assert "campo_extra" not in cambios


# ===========================================================================
# 3) Emitters de empleado — verifica que llaman emit_outbox_event
# ===========================================================================

class TestEmitirEmpleado:

    def test_emitir_creado_llama_emit_con_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_creado(_Empleado())
        mock_emit.assert_called_once()
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_EMPLEADO_CREADO
        assert kwargs["tenant_id"] == 7

    def test_emitir_creado_payload_tiene_empleado_id(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_creado(_Empleado())
        _, kwargs = mock_emit.call_args
        payload = kwargs["payload"]
        assert payload["empleado_id"] == 42
        assert payload["empresa_id"] == 7
        assert "snapshot" in payload

    def test_emitir_actualizado_sin_cambios_devuelve_false(self):
        with patch(PATCH_EMIT) as mock_emit:
            resultado = emitir_empleado_actualizado(_Empleado(), {})
        assert resultado is False
        mock_emit.assert_not_called()

    def test_emitir_actualizado_con_cambios_devuelve_true(self):
        with patch(PATCH_EMIT) as mock_emit:
            resultado = emitir_empleado_actualizado(
                _Empleado(), {"cargo": ["Tesorero", "Director"]}
            )
        assert resultado is True
        mock_emit.assert_called_once()

    def test_emitir_actualizado_payload_incluye_cambios(self):
        cambios = {"cargo": ["Tesorero", "Director"]}
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_actualizado(_Empleado(), cambios)
        _, kwargs = mock_emit.call_args
        assert kwargs["payload"]["cambios"] == cambios

    def test_emitir_retirado_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_retirado(_Empleado(), motivo="renuncia")
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_EMPLEADO_RETIRADO
        assert kwargs["payload"]["motivo"] == "renuncia"

    def test_emitir_retirado_sin_motivo(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_retirado(_Empleado())
        _, kwargs = mock_emit.call_args
        assert kwargs["payload"]["motivo"] is None

    def test_emitir_reactivado_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_reactivado(_Empleado())
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_EMPLEADO_REACTIVADO

    def test_emitir_salario_cambiado_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_salario_cambiado(
                _Empleado(),
                anterior=Decimal("1_500_000"),
                nuevo=Decimal("1_800_000"),
                fecha_efectiva=date(2025, 7, 1),
            )
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_EMPLEADO_SALARIO_CAMBIADO
        payload = kwargs["payload"]
        assert payload["anterior"] == Decimal("1_500_000")
        assert payload["nuevo"] == Decimal("1_800_000")
        assert payload["fecha_efectiva"] == date(2025, 7, 1)

    def test_emitir_cargo_cambiado_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_empleado_cargo_cambiado(
                _Empleado(),
                anterior="Tesorero",
                nuevo="Director",
                fecha_efectiva=date(2025, 8, 1),
            )
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_EMPLEADO_CARGO_CAMBIADO
        assert kwargs["payload"]["anterior"] == "Tesorero"
        assert kwargs["payload"]["nuevo"] == "Director"


# ===========================================================================
# 4) Emitters de periodo
# ===========================================================================

class TestEmitirPeriodo:

    def test_emitir_periodo_liquidado_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_periodo_liquidado(
                empresa_id=7,
                periodo_id=10,
                anio=2025,
                mes=6,
                tipo_periodo="mensual",
            )
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_PERIODO_LIQUIDADO
        assert kwargs["tenant_id"] == 7
        payload = kwargs["payload"]
        assert payload["periodo_id"] == 10
        assert payload["empresa_id"] == 7
        assert payload["anio"] == 2025
        assert payload["mes"] == 6
        assert payload["tipo_periodo"] == "mensual"

    def test_emitir_periodo_pagado_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_periodo_pagado(
                empresa_id=7,
                periodo_id=10,
                anio=2025,
                mes=6,
                tipo_periodo="mensual",
            )
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_PERIODO_PAGADO
        assert kwargs["tenant_id"] == 7

    def test_emitir_periodo_liquidado_dedupe_key_determinista(self):
        """La misma llamada debe generar la misma dedupe_key."""
        keys = []
        for _ in range(2):
            with patch(PATCH_EMIT) as mock_emit:
                emitir_periodo_liquidado(
                    empresa_id=7, periodo_id=10, anio=2025, mes=6, tipo_periodo="mensual"
                )
            _, kwargs = mock_emit.call_args
            keys.append(kwargs["dedupe_key"])
        assert keys[0] == keys[1]


# ===========================================================================
# 5) Emitters DIAN
# ===========================================================================

class TestEmitirDian:

    def test_emitir_dian_documento_emitido_topic_correcto(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_dian_documento_emitido(
                empresa_id=7,
                documento_id=55,
                cune="CUNE-ABCDEF",
                tipo_documento="nomina_individual",
                numero="NI-2025-001",
            )
        _, kwargs = mock_emit.call_args
        assert kwargs["topic"] == TOPIC_DIAN_DOCUMENTO_EMITIDO
        assert kwargs["tenant_id"] == 7
        payload = kwargs["payload"]
        assert payload["documento_id"] == 55
        assert payload["cune"] == "CUNE-ABCDEF"
        assert payload["tipo_documento"] == "nomina_individual"
        assert payload["numero"] == "NI-2025-001"

    def test_emitir_dian_cune_puede_ser_none(self):
        with patch(PATCH_EMIT) as mock_emit:
            emitir_dian_documento_emitido(
                empresa_id=7,
                documento_id=55,
                cune=None,
                tipo_documento="nota_ajuste",
                numero="NA-2025-001",
            )
        _, kwargs = mock_emit.call_args
        assert kwargs["payload"]["cune"] is None


# ===========================================================================
# 6) Dedupe key y serialización
# ===========================================================================

class TestDedupeKeyYSerializacion:

    def test_build_dedupe_key_determinista(self):
        from apps.comun.services.outbox import build_dedupe_key
        k1 = build_dedupe_key(TOPIC_EMPLEADO_CREADO, 7, 42)
        k2 = build_dedupe_key(TOPIC_EMPLEADO_CREADO, 7, 42)
        assert k1 == k2

    def test_build_dedupe_key_cambia_con_inputs(self):
        from apps.comun.services.outbox import build_dedupe_key
        k1 = build_dedupe_key(TOPIC_EMPLEADO_CREADO, 7, 42)
        k2 = build_dedupe_key(TOPIC_EMPLEADO_CREADO, 7, 99)
        assert k1 != k2

    def test_build_dedupe_key_prefijo_legible(self):
        from apps.comun.services.outbox import build_dedupe_key
        key = build_dedupe_key(TOPIC_EMPLEADO_CREADO, 7, 42)
        assert key.startswith("nomina.empleado.creado.v1")

    def test_serialize_for_payload_decimal(self):
        from apps.comun.services.outbox import serialize_for_payload
        assert serialize_for_payload(Decimal("1500000.50")) == "1500000.50"

    def test_serialize_for_payload_date(self):
        from apps.comun.services.outbox import serialize_for_payload
        assert serialize_for_payload(date(2025, 6, 30)) == "2025-06-30"

    def test_serialize_for_payload_none(self):
        from apps.comun.services.outbox import serialize_for_payload
        assert serialize_for_payload(None) is None

    def test_serialize_for_payload_dict_recursivo(self):
        from apps.comun.services.outbox import serialize_for_payload
        resultado = serialize_for_payload({"valor": Decimal("100"), "fecha": date(2025, 1, 1)})
        assert resultado == {"valor": "100", "fecha": "2025-01-01"}
