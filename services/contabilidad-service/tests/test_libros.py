"""Tests de libros contables (Diario, Mayor, Auxiliares) + signals (F3.5.c)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command

from cont_core.libros_service import LibrosContablesService, PeriodoCerradoError
from cont_core.models import (
    ComprobanteContable,
    ConfiguracionContable,
    EstadoComprobante,
    EstadoPeriodo,
    LibroAuxiliarBancos,
    LibroAuxiliarCaja,
    LibroDiario,
    LibroMayor,
    Naturaleza,
    TipoMovimientoLibro,
)
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


# ----------------------------------------------------------------------
# Fixtures locales
# ----------------------------------------------------------------------


@pytest.fixture
def cuentas_caja_banco(tenant_id):
    """Crea tipo + periodo + caja + banco + gasto + configuración."""
    tipo = crear_tipo(tenant_id=tenant_id, codigo="CE", nombre="Comprobante Egreso")
    periodo = crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=1)
    caja = crear_cuenta(
        tenant_id=tenant_id, codigo="110505", nombre="Caja general",
        naturaleza=Naturaleza.DEBITO,
    )
    banco = crear_cuenta(
        tenant_id=tenant_id, codigo="111005", nombre="Banco Bogotá",
        naturaleza=Naturaleza.DEBITO,
    )
    gasto = crear_cuenta(
        tenant_id=tenant_id, codigo="510505", nombre="Sueldos",
        naturaleza=Naturaleza.DEBITO,
    )
    ConfiguracionContable.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        cuenta_caja=caja,
        cuenta_banco=banco,
        cuenta_gasto_general=gasto,
    )
    return {
        "tipo": tipo,
        "periodo": periodo,
        "caja": caja,
        "banco": banco,
        "gasto": gasto,
    }


def _crear_y_contabilizar(contab_client, tipo, periodo, db_cuenta, cr_cuenta, monto="100.00"):
    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id,
        periodo_id=periodo.id,
        cuenta_db_id=db_cuenta.id,
        cuenta_cr_id=cr_cuenta.id,
        monto=monto,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    assert resp.status_code == 201, resp.content
    cid = resp.json()["id"]
    resp_cont = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    assert resp_cont.status_code == 200, resp_cont.content
    return cid


# ----------------------------------------------------------------------
# 1. Generación de libro diario al contabilizar
# ----------------------------------------------------------------------


def test_contabilizar_genera_libro_diario(contab_client, cuentas_caja_banco, tenant_id):
    cid = _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="200.00",
    )
    diario = LibroDiario.objects.filter(
        tenant_id=uuid.UUID(str(tenant_id)), comprobante_id=cid
    )
    assert diario.count() == 2
    assert {l.tipo_movimiento for l in diario} == {TipoMovimientoLibro.NORMAL}
    total_db = sum((l.debito for l in diario), Decimal("0"))
    total_cr = sum((l.credito for l in diario), Decimal("0"))
    assert total_db == Decimal("200.00")
    assert total_cr == Decimal("200.00")


# ----------------------------------------------------------------------
# 2. Mayor: saldos correctos por cuenta
# ----------------------------------------------------------------------


def test_contabilizar_calcula_mayor(contab_client, cuentas_caja_banco, tenant_id):
    _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="300.00",
    )
    mayor = LibroMayor.objects.filter(tenant_id=uuid.UUID(str(tenant_id)))
    saldos = {m.cuenta_id: m.saldo for m in mayor}
    assert saldos[cuentas_caja_banco["gasto"].id] == Decimal("300.00")
    assert saldos[cuentas_caja_banco["banco"].id] == Decimal("-300.00")


# ----------------------------------------------------------------------
# 3. Auxiliar bancos sólo se genera para la cuenta_banco configurada
# ----------------------------------------------------------------------


def test_auxiliar_bancos_se_genera_solo_para_banco(
    contab_client, cuentas_caja_banco, tenant_id
):
    cid = _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="150.00",
    )
    aux = LibroAuxiliarBancos.objects.filter(
        tenant_id=uuid.UUID(str(tenant_id)), comprobante_id=cid
    )
    assert aux.count() == 1
    fila = aux.first()
    assert fila.cuenta_id == cuentas_caja_banco["banco"].id
    assert fila.credito == Decimal("150.00")


def test_auxiliar_caja_se_genera_solo_para_caja(
    contab_client, cuentas_caja_banco, tenant_id
):
    cid = _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["caja"],
        cuentas_caja_banco["gasto"],
        monto="80.00",
    )
    aux_caja = LibroAuxiliarCaja.objects.filter(
        tenant_id=uuid.UUID(str(tenant_id)), comprobante_id=cid
    )
    aux_bancos = LibroAuxiliarBancos.objects.filter(
        tenant_id=uuid.UUID(str(tenant_id)), comprobante_id=cid
    )
    assert aux_caja.count() == 1
    assert aux_bancos.count() == 0
    assert aux_caja.first().debito == Decimal("80.00")


# ----------------------------------------------------------------------
# 4. Reversión al anular: líneas REVERSO + saldo neto = 0
# ----------------------------------------------------------------------


def test_anular_genera_reverso_y_anula_saldo(contab_client, cuentas_caja_banco, tenant_id):
    cid = _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="500.00",
    )
    resp_an = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/",
        {"motivo": "Error"},
        format="json",
    )
    assert resp_an.status_code == 200

    diario = LibroDiario.objects.filter(
        tenant_id=uuid.UUID(str(tenant_id)), comprobante_id=cid
    )
    assert diario.count() == 4  # 2 NORMAL + 2 REVERSO
    reversos = diario.filter(tipo_movimiento=TipoMovimientoLibro.REVERSO)
    assert reversos.count() == 2

    mayor = LibroMayor.objects.filter(tenant_id=uuid.UUID(str(tenant_id)))
    assert all(m.saldo == Decimal("0.00") for m in mayor)


def test_anular_borrador_no_genera_reverso(contab_client, cuentas_caja_banco, tenant_id):
    payload = payload_comprobante_balanceado(
        tipo_id=cuentas_caja_banco["tipo"].id,
        periodo_id=cuentas_caja_banco["periodo"].id,
        cuenta_db_id=cuentas_caja_banco["gasto"].id,
        cuenta_cr_id=cuentas_caja_banco["banco"].id,
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/",
        {"motivo": "Cancelado antes de contabilizar"},
        format="json",
    )
    # No hubo contabilización, no debe haber líneas en libros
    assert LibroDiario.objects.filter(
        tenant_id=uuid.UUID(str(tenant_id)), comprobante_id=cid
    ).count() == 0


# ----------------------------------------------------------------------
# 5. Idempotencia del management command
# ----------------------------------------------------------------------


def test_command_actualizar_libro_mayor_es_idempotente(
    contab_client, cuentas_caja_banco, tenant_id
):
    _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="120.00",
    )
    out = StringIO()
    call_command(
        "actualizar_libro_mayor",
        f"--tenant={tenant_id}",
        "--vigencia=2025",
        stdout=out,
    )
    saldos_1 = {
        m.cuenta_id: m.saldo
        for m in LibroMayor.objects.filter(tenant_id=uuid.UUID(str(tenant_id)))
    }
    call_command(
        "actualizar_libro_mayor",
        f"--tenant={tenant_id}",
        "--vigencia=2025",
        "--mes=1",
        stdout=StringIO(),
    )
    saldos_2 = {
        m.cuenta_id: m.saldo
        for m in LibroMayor.objects.filter(tenant_id=uuid.UUID(str(tenant_id)))
    }
    assert saldos_1 == saldos_2
    assert saldos_1[cuentas_caja_banco["gasto"].id] == Decimal("120.00")


# ----------------------------------------------------------------------
# 6. Bloqueo por período cerrado al revertir
# ----------------------------------------------------------------------


def test_reversion_en_periodo_cerrado_no_actualiza_libros(
    contab_client, cuentas_caja_banco, tenant_id
):
    cid = _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="100.00",
    )
    # Cerramos el período
    cuentas_caja_banco["periodo"].estado = EstadoPeriodo.CERRADA
    cuentas_caja_banco["periodo"].save(update_fields=["estado"])

    comprobante = ComprobanteContable.objects.get(pk=cid)
    # Forzamos estado ANULADO manualmente y refrescamos relación periodo.
    comprobante.estado = EstadoComprobante.ANULADO
    comprobante.refresh_from_db(fields=["periodo"])

    with pytest.raises(PeriodoCerradoError):
        LibrosContablesService.procesar_anulacion(comprobante)


# ----------------------------------------------------------------------
# 7. Endpoint libro-diario filtra por tenant y permite filtros
# ----------------------------------------------------------------------


def test_endpoint_libro_diario_lista_y_filtra(
    contab_client, cuentas_caja_banco, tenant_id
):
    _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
    )
    resp = contab_client.get("/api/contabilidad/libro-diario/?vigencia=2025&mes=1")
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["count"] == 2
    cuenta_filtro = cuentas_caja_banco["banco"].id
    resp_f = contab_client.get(
        f"/api/contabilidad/libro-diario/?cuenta={cuenta_filtro}"
    )
    assert resp_f.status_code == 200
    assert resp_f.json()["count"] == 1


# ----------------------------------------------------------------------
# 8. Endpoint /saldos del libro-mayor
# ----------------------------------------------------------------------


def test_endpoint_saldos_libro_mayor(
    contab_client, cuentas_caja_banco, tenant_id
):
    _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="400.00",
    )
    resp = contab_client.get(
        "/api/contabilidad/libro-mayor/saldos/?vigencia=2025"
    )
    assert resp.status_code == 200, resp.content
    saldos = {row["cuenta_id"]: row for row in resp.json()}
    assert Decimal(saldos[str(cuentas_caja_banco["gasto"].id)]["saldo"]) == Decimal("400.00")
    assert Decimal(saldos[str(cuentas_caja_banco["banco"].id)]["saldo"]) == Decimal("-400.00")


def test_endpoint_saldos_requiere_vigencia(contab_client):
    resp = contab_client.get("/api/contabilidad/libro-mayor/saldos/")
    assert resp.status_code == 400


# ----------------------------------------------------------------------
# 9. Aislamiento multi-tenant en libros
# ----------------------------------------------------------------------


def test_libro_diario_aislado_por_tenant(
    contab_client, cuentas_caja_banco, otro_tenant_client
):
    _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
    )
    resp = otro_tenant_client.get("/api/contabilidad/libro-diario/?vigencia=2025")
    assert resp.status_code == 200
    assert resp.json()["count"] == 0


# ----------------------------------------------------------------------
# 10. Sin configuración: no se crean auxiliares pero sí diario y mayor
# ----------------------------------------------------------------------


def test_sin_configuracion_no_se_crean_auxiliares(contab_client, tenant_id):
    tipo = crear_tipo(tenant_id=tenant_id, codigo="CC", nombre="Comprobante Contable")
    periodo = crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=2)
    cuenta_a = crear_cuenta(tenant_id=tenant_id, codigo="2105", nombre="Obligaciones")
    cuenta_b = crear_cuenta(tenant_id=tenant_id, codigo="5135", nombre="Gasto general")

    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id,
        periodo_id=periodo.id,
        cuenta_db_id=cuenta_b.id,
        cuenta_cr_id=cuenta_a.id,
        vigencia=2025,
        mes=2,
        monto="90.00",
    )
    resp = contab_client.post(
        "/api/contabilidad/comprobantes/", payload, format="json"
    )
    cid = resp.json()["id"]
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )

    tid = uuid.UUID(str(tenant_id))
    assert LibroDiario.objects.filter(tenant_id=tid, comprobante_id=cid).count() == 2
    assert LibroAuxiliarBancos.objects.filter(tenant_id=tid).count() == 0
    assert LibroAuxiliarCaja.objects.filter(tenant_id=tid).count() == 0
    mayor = {m.cuenta_id: m.saldo for m in LibroMayor.objects.filter(tenant_id=tid)}
    assert mayor[cuenta_b.id] == Decimal("90.00")
    assert mayor[cuenta_a.id] == Decimal("-90.00")


# ----------------------------------------------------------------------
# 11. Llamar procesar_comprobante dos veces no duplica líneas (idempotente)
# ----------------------------------------------------------------------


def test_procesar_comprobante_idempotente(
    contab_client, cuentas_caja_banco, tenant_id
):
    cid = _crear_y_contabilizar(
        contab_client,
        cuentas_caja_banco["tipo"],
        cuentas_caja_banco["periodo"],
        cuentas_caja_banco["gasto"],
        cuentas_caja_banco["banco"],
        monto="50.00",
    )
    comprobante = ComprobanteContable.objects.get(pk=cid)
    # Segunda pasada por el servicio: no debe duplicar líneas.
    LibrosContablesService.procesar_comprobante(comprobante)
    tid = uuid.UUID(str(tenant_id))
    assert LibroDiario.objects.filter(tenant_id=tid, comprobante_id=cid).count() == 2
