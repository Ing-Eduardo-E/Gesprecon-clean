"""Tests SUI FC01/FC03/FC04/FC09/FC15 (F3.5.i)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.models import (
    MapeoTaxonomiaSUI,
    Naturaleza,
    TaxonomiaSUI,
    TipoValorSUI,
)
from cont_core.sui_service import (
    SUIFC01Service,
    SUIFC03Service,
    SUIFC04Service,
    SUIFC09Service,
    SUIFC15Service,
)
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_sui(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    tipo = crear_tipo(tenant_id=tid, codigo="CC")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=6)
    caja = crear_cuenta(tenant_id=tid, codigo="110505", nombre="Caja", naturaleza=Naturaleza.DEBITO)
    ingreso = crear_cuenta(tenant_id=tid, codigo="411001", nombre="Ingreso", naturaleza=Naturaleza.CREDITO)

    # Contabiliza 1500
    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=caja.id, cuenta_cr_id=ingreso.id,
        vigencia=2025, mes=6, monto="1500.00",
    )
    r = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    cid = r.json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")

    # Taxonomía FC01: Activo total → cuenta_caja
    tax_activo = TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC01-100",
        descripcion="Activo total", tipo_valor=TipoValorSUI.MONTO,
        formulario="FC01",
    )
    MapeoTaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui=tax_activo, cuenta_puc=caja,
    )

    # Taxonomía FC03: Patrimonio (vacío)
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC03-100",
        descripcion="Patrimonio", tipo_valor=TipoValorSUI.MONTO,
        formulario="FC03",
    )

    # Taxonomía FC04: Ingreso operacional
    tax_ing = TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC04-100",
        descripcion="Ingresos", tipo_valor=TipoValorSUI.MONTO,
        formulario="FC04",
    )
    MapeoTaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui=tax_ing, cuenta_puc=ingreso,
        signo_invertido=True,
    )

    # FC09 con texto
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC09-001",
        descripcion="Acueducto urbano", tipo_valor=TipoValorSUI.TEXTO,
        formulario="FC09",
    )
    # FC15 con cantidad
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC15-001",
        descripcion="Indicador", tipo_valor=TipoValorSUI.CANTIDAD,
        formulario="FC15",
    )
    return {"tid": tid, "caja": caja, "ingreso": ingreso}


def test_fc01_genera_csv_con_mapeo(setup_sui):
    contenido, hash_ = SUIFC01Service.generar(
        tenant_id=setup_sui["tid"], vigencia=2025, mes=6,
    )
    texto = contenido.decode("utf-8")
    lineas = texto.strip().split("\n")
    assert lineas[0] == "codigo_sui;descripcion;tipo_valor;valor"
    assert "FC01-100;Activo total;MONTO;1500.00" in texto
    assert len(hash_) == 64


def test_fc03_vacio_sin_mapeo(setup_sui):
    contenido, _ = SUIFC03Service.generar(
        tenant_id=setup_sui["tid"], vigencia=2025, mes=6,
    )
    texto = contenido.decode("utf-8")
    # Sólo encabezado + fila con valor 0.00
    assert "FC03-100;Patrimonio;MONTO;0.00" in texto


def test_fc04_aplica_signo_invertido(setup_sui):
    contenido, _ = SUIFC04Service.generar(
        tenant_id=setup_sui["tid"], vigencia=2025, mes=6,
    )
    texto = contenido.decode("utf-8")
    # Ingreso clase 4 tiene saldo -1500 (CR); signo_invertido lo vuelve +1500
    assert "FC04-100;Ingresos;MONTO;1500.00" in texto


def test_fc09_texto(setup_sui):
    contenido, _ = SUIFC09Service.generar(
        tenant_id=setup_sui["tid"], vigencia=2025, mes=6,
    )
    texto = contenido.decode("utf-8")
    assert "FC09-001;Acueducto urbano;TEXTO;Acueducto urbano" in texto


def test_fc15_cantidad(setup_sui):
    contenido, _ = SUIFC15Service.generar(
        tenant_id=setup_sui["tid"], vigencia=2025, mes=6,
    )
    texto = contenido.decode("utf-8")
    # Sin mapeos → cantidad = 0
    assert "FC15-001;Indicador;CANTIDAD;0" in texto


def test_fc01_determinista(setup_sui):
    c1, h1 = SUIFC01Service.generar(tenant_id=setup_sui["tid"], vigencia=2025, mes=6)
    c2, h2 = SUIFC01Service.generar(tenant_id=setup_sui["tid"], vigencia=2025, mes=6)
    assert c1 == c2
    assert h1 == h2


def test_endpoint_sui_fc01(contab_client, setup_sui):
    resp = contab_client.get(
        "/api/contabilidad/sui/fc01/?vigencia=2025&mes=6"
    )
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert "FC01-100" in body["csv"]
