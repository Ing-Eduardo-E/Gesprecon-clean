"""Tests BDME (F3.5.h)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.chip_service import ChipBDMEService
from cont_core.models import DeudorMorosoBDME

pytestmark = pytest.mark.django_db


def _crear_deudor(tid, *, identificacion="900-1", supera=True, valor="6000000.00",
                   nombre="Acme", dias=200, vig=2025, mes=12):
    return DeudorMorosoBDME.objects.create(
        tenant_id=tid,
        tercero_id=uuid.uuid4(),
        nombre_tercero=nombre,
        identificacion=identificacion,
        valor_mora=Decimal(valor),
        dias_vencidos=dias,
        supera_umbral=supera,
        vigencia=vig, mes=mes,
    )


def test_bdme_genera_txt_con_deudores_que_superan_umbral(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crear_deudor(tid, identificacion="A-001", supera=True)
    _crear_deudor(tid, identificacion="A-002", supera=False, valor="100.00")
    contenido, hash_ = ChipBDMEService.generar_archivo_bdme(
        tenant_id=tid, vigencia=2025, mes=12,
    )
    texto = contenido.decode("utf-8")
    assert texto.startswith("identificacion\tnombre_tercero\t")
    lineas = texto.strip().split("\n")
    assert len(lineas) == 2  # header + 1 deudor
    assert "A-001" in lineas[1]
    assert "A-002" not in texto


def test_bdme_es_determinista_mismo_hash(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crear_deudor(tid, identificacion="X-1")
    _crear_deudor(tid, identificacion="X-2")
    c1, h1 = ChipBDMEService.generar_archivo_bdme(tenant_id=tid, vigencia=2025, mes=12)
    c2, h2 = ChipBDMEService.generar_archivo_bdme(tenant_id=tid, vigencia=2025, mes=12)
    assert c1 == c2
    assert h1 == h2
    assert len(h1) == 64


def test_bdme_orden_por_identificacion(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crear_deudor(tid, identificacion="Z-1")
    _crear_deudor(tid, identificacion="A-1")
    contenido, _ = ChipBDMEService.generar_archivo_bdme(tenant_id=tid, vigencia=2025, mes=12)
    lineas = contenido.decode("utf-8").strip().split("\n")
    assert lineas[1].startswith("A-1\t")
    assert lineas[2].startswith("Z-1\t")


def test_bdme_aislado_por_tenant(tenant_id):
    tid_a = uuid.UUID(str(tenant_id))
    tid_b = uuid.uuid4()
    _crear_deudor(tid_a, identificacion="A-X")
    _crear_deudor(tid_b, identificacion="B-Y")
    contenido, _ = ChipBDMEService.generar_archivo_bdme(tenant_id=tid_a, vigencia=2025, mes=12)
    assert "A-X" in contenido.decode("utf-8")
    assert "B-Y" not in contenido.decode("utf-8")


def test_endpoint_deudor_bdme_crud(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/deudores-bdme/",
        {
            "tercero_id": str(uuid.uuid4()),
            "nombre_tercero": "Acme",
            "identificacion": "900-1",
            "valor_mora": "8000000.00",
            "dias_vencidos": 365,
            "supera_umbral": True,
            "vigencia": 2025,
            "mes": 12,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["supera_umbral"] is True
