"""Tests del comprobante contable + partida doble + estados + integración presupuesto."""

from __future__ import annotations

import uuid

import pytest

from cont_core.models import (
    AsientoContable,
    ComprobanteContable,
    EstadoComprobante,
    EstadoPeriodo,
    Naturaleza,
    OrigenReferencia,
)
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db


# ----------------------------------------------------------------------
# Fixtures helper
# ----------------------------------------------------------------------


@pytest.fixture
def datos_base(tenant_id):
    """Crea tipo + periodo + 2 cuentas imputables (1105 DB / 4135 CR)."""
    tipo = crear_tipo(tenant_id=tenant_id, codigo="CE", nombre="Comprobante Egreso")
    periodo = crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=1)
    cuenta_db = crear_cuenta(
        tenant_id=tenant_id, codigo="1105", nombre="Caja", naturaleza=Naturaleza.DEBITO,
    )
    cuenta_cr = crear_cuenta(
        tenant_id=tenant_id, codigo="4135", nombre="Ingreso operacional",
        naturaleza=Naturaleza.CREDITO,
    )
    return {
        "tipo": tipo,
        "periodo": periodo,
        "cuenta_db": cuenta_db,
        "cuenta_cr": cuenta_cr,
    }


# ----------------------------------------------------------------------
# Creación de comprobantes (partida doble)
# ----------------------------------------------------------------------


def test_crear_comprobante_balanceado(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
        monto="500.00",
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 201, resp.content
    body = resp.json()
    assert body["estado"] == EstadoComprobante.BORRADOR
    assert body["numero"] == 1
    assert body["total_debito"] == "500.00"
    assert body["total_credito"] == "500.00"
    assert len(body["asientos"]) == 2


def test_consecutivo_aumenta_por_tipo(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    r1 = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    r2 = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    assert r1.json()["numero"] == 1
    assert r2.json()["numero"] == 2


def test_rechazar_desbalance_partida_doble(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    payload["asientos"][1]["credito"] = "999.99"
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400
    assert "desbalanceada" in str(resp.content).lower() or "partida" in str(resp.content).lower()


def test_rechazar_asiento_con_debito_y_credito(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    payload["asientos"][0]["credito"] = "50.00"
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400


def test_rechazar_asiento_negativo(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    payload["asientos"][0]["debito"] = "-10.00"
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400


def test_rechazar_un_solo_asiento(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    payload["asientos"] = [payload["asientos"][0]]
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400


def test_rechazar_cuenta_no_imputable(contab_client, tenant_id, datos_base):
    cuenta_grupo = crear_cuenta(
        tenant_id=tenant_id, codigo="11", nombre="Disponible",
        naturaleza=Naturaleza.DEBITO, nivel=2, es_imputable=False,
    )
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=cuenta_grupo.id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400


# ----------------------------------------------------------------------
# Períodos cerrados
# ----------------------------------------------------------------------


def test_no_crear_comprobante_en_periodo_cerrado(contab_client, tenant_id, datos_base):
    periodo_cerrado = crear_periodo(
        tenant_id=tenant_id, vigencia=2025, mes=2, estado=EstadoPeriodo.CERRADA,
    )
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=periodo_cerrado.id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
        mes=2,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400


def test_no_contabilizar_si_periodo_se_cerro(contab_client, tenant_id, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    # Cerramos el período después de crear el comprobante.
    contab_client.post(
        f"/api/contabilidad/periodos/{datos_base['periodo'].id}/cerrar/", {}, format="json"
    )
    resp_cont = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    assert resp_cont.status_code == 400


# ----------------------------------------------------------------------
# Contabilizar / anular / inmutabilidad
# ----------------------------------------------------------------------


def test_contabilizar_transiciona_estado(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    resp_cont = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    assert resp_cont.status_code == 200
    assert resp_cont.json()["estado"] == EstadoComprobante.CONTABILIZADO
    assert resp_cont.json()["contabilizado_at"] is not None
    assert resp_cont.json()["contabilizado_by"] is not None


def test_no_modificar_comprobante_contabilizado(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    payload["concepto"] = "Modificado"
    resp_upd = contab_client.put(
        f"/api/contabilidad/comprobantes/{cid}/", payload, format="json"
    )
    assert resp_upd.status_code == 400


def test_anular_comprobante_contabilizado(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    resp_an = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/",
        {"motivo": "Error en concepto"},
        format="json",
    )
    assert resp_an.status_code == 200
    assert resp_an.json()["estado"] == EstadoComprobante.ANULADO
    assert resp_an.json()["motivo_anulacion"] == "Error en concepto"


def test_no_anular_dos_veces(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/",
        {"motivo": "x"}, format="json",
    )
    resp2 = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/",
        {"motivo": "y"}, format="json",
    )
    assert resp2.status_code == 400


def test_anular_requiere_motivo(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    resp_an = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/", {}, format="json"
    )
    assert resp_an.status_code == 400


# ----------------------------------------------------------------------
# Integración mock con presupuesto
# ----------------------------------------------------------------------


def test_comprobante_referencia_presupuesto_op(contab_client, datos_base):
    op_id = str(uuid.uuid4())
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
        origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
        origen_id=op_id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["origen_referencia"] == OrigenReferencia.PRESUPUESTO_OP
    assert resp.json()["origen_id"] == op_id


def test_comprobante_presupuesto_op_requiere_uuid_valido(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
        origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
        origen_id="no-es-uuid",
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400


def test_comprobante_presupuesto_op_requiere_origen_id(contab_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
        origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
        origen_id="",
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 400


# ----------------------------------------------------------------------
# Permisos / scopes
# ----------------------------------------------------------------------


def test_reader_no_puede_crear(contab_reader_client, datos_base):
    payload = payload_comprobante_balanceado(
        tipo_id=datos_base["tipo"].id,
        periodo_id=datos_base["periodo"].id,
        cuenta_db_id=datos_base["cuenta_db"].id,
        cuenta_cr_id=datos_base["cuenta_cr"].id,
    )
    resp = contab_reader_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 403


def test_reader_puede_listar(contab_reader_client):
    resp = contab_reader_client.get("/api/contabilidad/comprobantes/")
    assert resp.status_code == 200
