"""Tests F3.5.j — Generación IFE trimestral (JSON determinista)."""

from __future__ import annotations

import json
import uuid

import pytest

from cont_core.ife_service import IFEService
from cont_core.models import Naturaleza
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def ife_setup(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    tipo = crear_tipo(tenant_id=tid, codigo="CC")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=6)
    caja = crear_cuenta(tenant_id=tid, codigo="110505", naturaleza=Naturaleza.DEBITO)
    ingreso = crear_cuenta(tenant_id=tid, codigo="411001", naturaleza=Naturaleza.CREDITO)
    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=caja.id, cuenta_cr_id=ingreso.id,
        vigencia=2025, mes=6, monto="800.00",
    )
    r = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    cid = r.json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")
    return tid


def test_ife_contiene_componentes(ife_setup):
    contenido, hash_, payload = IFEService.generar(
        tenant_id=ife_setup, vigencia=2025, trimestre=2,
    )
    assert len(hash_) == 64
    parsed = json.loads(contenido)
    assert parsed["vigencia"] == 2025
    assert parsed["trimestre"] == 2
    for clave in ("balance", "ecpn", "efe", "notas", "marco_normativo"):
        assert clave in parsed


def test_ife_determinista(ife_setup):
    c1, h1, _ = IFEService.generar(tenant_id=ife_setup, vigencia=2025, trimestre=2)
    c2, h2, _ = IFEService.generar(tenant_id=ife_setup, vigencia=2025, trimestre=2)
    assert c1 == c2
    assert h1 == h2


def test_ife_endpoint_genera_y_persiste(contab_client, ife_setup):
    r = contab_client.post(
        "/api/contabilidad/ife/generar/",
        {"vigencia": 2025, "trimestre": 2}, format="json",
    )
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["vigencia"] == 2025
    assert body["trimestre"] == 2
    assert len(body["hash_sha256"]) == 64

    # Idempotencia: segunda llamada re-emite mismo hash.
    r2 = contab_client.post(
        "/api/contabilidad/ife/generar/",
        {"vigencia": 2025, "trimestre": 2}, format="json",
    )
    assert r2.status_code == 201
    assert r2.json()["hash_sha256"] == body["hash_sha256"]
