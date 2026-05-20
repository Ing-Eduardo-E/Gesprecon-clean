"""Validadores puros — Fase C."""

from __future__ import annotations

from decimal import Decimal

import pytest
from rest_framework.exceptions import ValidationError

from procurement import validators as V


def test_validar_modalidad_ok():
    V.validar_modalidad("LICITACION_PUBLICA")


def test_validar_modalidad_invalida():
    with pytest.raises(ValidationError):
        V.validar_modalidad("FOO")


def test_validar_regimen_ok():
    V.validar_regimen("LEY_80_1993")


def test_validar_regimen_invalido():
    with pytest.raises(ValidationError):
        V.validar_regimen("INEXISTENTE")


def test_validar_tipo_contrato_ok():
    V.validar_tipo_contrato("OBRA")


def test_validar_tipo_contrato_invalido():
    with pytest.raises(ValidationError):
        V.validar_tipo_contrato("X")


def test_validar_porcentaje_garantia_cumplimiento_ok():
    V.validar_porcentaje_garantia(
        tipo_garantia="CUMPLIMIENTO",
        valor_asegurado=Decimal("10000.00"),
        valor_contrato=Decimal("100000.00"),
    )


def test_validar_porcentaje_garantia_cumplimiento_insuficiente():
    with pytest.raises(ValidationError):
        V.validar_porcentaje_garantia(
            tipo_garantia="CUMPLIMIENTO",
            valor_asegurado=Decimal("100.00"),
            valor_contrato=Decimal("100000.00"),
        )


def test_validar_porcentaje_garantia_resp_civil_smmlv():
    # 200 SMMLV * 1.423.500 = 284.700.000
    V.validar_porcentaje_garantia(
        tipo_garantia="RESP_CIVIL",
        valor_asegurado=Decimal("300000000.00"),
        valor_contrato=Decimal("1000.00"),
    )
    with pytest.raises(ValidationError):
        V.validar_porcentaje_garantia(
            tipo_garantia="RESP_CIVIL",
            valor_asegurado=Decimal("1000.00"),
            valor_contrato=Decimal("1000.00"),
        )


def test_validar_modificacion_adicion_ok():
    V.validar_modificacion_contrato(
        tipo="ADICION", valor_modificacion=Decimal("10000"),
        valor_contrato_original=Decimal("100000"), dias_modificacion=0,
    )


def test_validar_modificacion_adicion_supera_50_pct():
    with pytest.raises(ValidationError):
        V.validar_modificacion_contrato(
            tipo="ADICION", valor_modificacion=Decimal("60000"),
            valor_contrato_original=Decimal("100000"),
        )


def test_validar_modificacion_prorroga_dias_cero():
    with pytest.raises(ValidationError):
        V.validar_modificacion_contrato(
            tipo="PRORROGA", valor_modificacion=Decimal("0"),
            valor_contrato_original=Decimal("100000"), dias_modificacion=0,
        )


def test_validar_modificacion_reduccion():
    V.validar_modificacion_contrato(
        tipo="REDUCCION", valor_modificacion=Decimal("-1000"),
        valor_contrato_original=Decimal("100000"),
    )


def test_validar_modificacion_otrosi_solo_descripcion():
    V.validar_modificacion_contrato(
        tipo="OTROSI", valor_modificacion=Decimal("0"),
        valor_contrato_original=Decimal("100000"), dias_modificacion=0,
    )


def test_validar_liquidacion_estado_invalido():
    with pytest.raises(ValidationError):
        V.validar_liquidacion(estado_contrato="BORRADOR")


def test_validar_liquidacion_terminado_ok():
    V.validar_liquidacion(estado_contrato="TERMINADO")


def test_validar_secciones_estudio_minimo():
    base = {k: "contenido" for k in list(V.SECCIONES_ESTUDIO_PREVIO_CANONICAS)[:12]}
    V.validar_secciones_estudio_previo(base)


def test_validar_secciones_estudio_no_canonica():
    base = {k: "x" for k in list(V.SECCIONES_ESTUDIO_PREVIO_CANONICAS)[:12]}
    base["seccion_invalida"] = "x"
    with pytest.raises(ValidationError):
        V.validar_secciones_estudio_previo(base)


def test_validar_modalidad_por_cuantia_minima_excede():
    with pytest.raises(ValidationError):
        V.validar_modalidad_por_cuantia(
            modalidad="MINIMA_CUANTIA",
            valor_estimado=Decimal("100000000000"),
            categoria_entidad="ENTIDAD_GRANDE",
        )
