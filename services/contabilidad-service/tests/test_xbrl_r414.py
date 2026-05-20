"""Tests F3.5.j — Generación XBRL R414 (determinismo + tipos)."""

from __future__ import annotations

import uuid

import pytest

from cont_core.models import (
    Naturaleza,
    ReglaXBRL,
    TipoValorXBRL,
)
from cont_core.xbrl_service import XBRLService
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def libro_mayor_con_movimientos(contab_client, tenant_id):
    """Crea cuentas + 1 comprobante contabilizado para alimentar LibroMayor."""
    tid = uuid.UUID(str(tenant_id))
    tipo = crear_tipo(tenant_id=tid, codigo="CC")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=3)
    caja = crear_cuenta(
        tenant_id=tid, codigo="110505", nombre="Caja", naturaleza=Naturaleza.DEBITO,
    )
    cliente = crear_cuenta(
        tenant_id=tid, codigo="411001", nombre="Ingreso op", naturaleza=Naturaleza.CREDITO,
    )

    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=caja.id, cuenta_cr_id=cliente.id,
        vigencia=2025, mes=3, monto="1500.00",
    )
    r = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    cid = r.json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")
    return tid


def test_xbrl_r414_monto_y_texto(libro_mayor_con_movimientos):
    tid = libro_mayor_con_movimientos
    ReglaXBRL.objects.create(
        tenant_id=tid, codigo_xbrl="CGN_CAJA", descripcion="Caja",
        tipo_valor=TipoValorXBRL.MONTO,
        expresion={"cuentas": ["1105"], "factor": 1, "signo_invertido": False},
    )
    ReglaXBRL.objects.create(
        tenant_id=tid, codigo_xbrl="CGN_NOTA", descripcion="Nota libre",
        tipo_valor=TipoValorXBRL.TEXTO, expresion={},
    )

    contenido, hash_, payload = XBRLService.generar_r414(
        tenant_id=tid, vigencia=2025, trimestre=1,
    )
    texto = contenido.decode("utf-8")
    assert texto.startswith("<?xml")
    assert "CGN_CAJA" in texto
    assert "1500.00" in texto
    assert "Nota libre" in texto
    assert payload["CGN_CAJA"] == "1500.00"
    assert payload["CGN_NOTA"] == "Nota libre"
    assert len(hash_) == 64


def test_xbrl_r414_determinista(libro_mayor_con_movimientos):
    tid = libro_mayor_con_movimientos
    for cod in ("Z2", "A1", "M5"):
        ReglaXBRL.objects.create(
            tenant_id=tid, codigo_xbrl=cod, descripcion=f"R-{cod}",
            tipo_valor=TipoValorXBRL.MONTO,
            expresion={"cuentas": ["1105"], "factor": 1, "signo_invertido": False},
        )
    c1, h1, _ = XBRLService.generar_r414(tenant_id=tid, vigencia=2025, trimestre=1)
    c2, h2, _ = XBRLService.generar_r414(tenant_id=tid, vigencia=2025, trimestre=1)
    assert c1 == c2
    assert h1 == h2
    # Reglas ordenadas: A1 antes que M5 antes que Z2.
    texto = c1.decode("utf-8")
    assert texto.index("A1") < texto.index("M5") < texto.index("Z2")


def test_xbrl_r414_signo_invertido(libro_mayor_con_movimientos):
    tid = libro_mayor_con_movimientos
    ReglaXBRL.objects.create(
        tenant_id=tid, codigo_xbrl="ING_CR", descripcion="Ingresos (signo +)",
        tipo_valor=TipoValorXBRL.MONTO,
        expresion={"cuentas": ["41"], "factor": 1, "signo_invertido": True},
    )
    _, _, payload = XBRLService.generar_r414(tenant_id=tid, vigencia=2025, trimestre=1)
    # cuenta 411001 acumulada: créditos 1500 → saldo -1500 → invertido = 1500.00
    assert payload["ING_CR"] == "1500.00"
