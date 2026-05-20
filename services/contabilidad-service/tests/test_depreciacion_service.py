"""Tests unitarios de DepreciacionService (F3.5.e)."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

import pytest

from cont_core.activos_service import (
    ActivoNoDepreciableError,
    DepreciacionDuplicadaError,
    DepreciacionService,
)
from cont_core.models import (
    ActivoFijo,
    CategoriaActivo,
    DepreciacionMensual,
    EstadoActivo,
    EstadoComprobante,
    LibroDiario,
    Naturaleza,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_activo(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    activo_cta = crear_cuenta(tenant_id=tid, codigo="152405", nombre="Equipo")
    acum = crear_cuenta(
        tenant_id=tid, codigo="159205", nombre="Depr Acum",
        naturaleza=Naturaleza.CREDITO,
    )
    gasto = crear_cuenta(tenant_id=tid, codigo="516005", nombre="Gasto Depr")
    activo = ActivoFijo.objects.create(
        tenant_id=tid,
        codigo="EQ-001",
        nombre="Laptop",
        categoria=CategoriaActivo.EQUIPOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico=Decimal("3600000.00"),
        vida_util_meses=60,
        valor_residual=Decimal("0.00"),
        cuenta_activo=activo_cta,
        cuenta_depreciacion_acumulada=acum,
        cuenta_gasto_depreciacion=gasto,
    )
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=1)
    return {
        "activo": activo, "periodo": periodo, "activo_cta": activo_cta,
        "acum": acum, "gasto": gasto, "tid": tid,
    }


def test_calcular_depreciacion_linea_recta(setup_activo):
    cuota = DepreciacionService.calcular_depreciacion_mensual(setup_activo["activo"])
    # 3600000 / 60 = 60000
    assert cuota == Decimal("60000.00")


def test_calcular_depreciacion_con_valor_residual(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    cuenta = crear_cuenta(tenant_id=tid, codigo="152405")
    activo = ActivoFijo.objects.create(
        tenant_id=tid,
        codigo="V-1", nombre="Veh",
        categoria=CategoriaActivo.VEHICULOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico=Decimal("100000.00"),
        valor_residual=Decimal("10000.00"),
        vida_util_meses=90,
        cuenta_activo=cuenta,
    )
    cuota = DepreciacionService.calcular_depreciacion_mensual(activo)
    # (100000 - 10000) / 90 = 1000
    assert cuota == Decimal("1000.00")


def test_terreno_no_genera_cuota(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    cuenta = crear_cuenta(tenant_id=tid, codigo="150505")
    activo = ActivoFijo.objects.create(
        tenant_id=tid,
        codigo="TR-1", nombre="Lote",
        categoria=CategoriaActivo.TERRENOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico=Decimal("500000.00"),
        vida_util_meses=0,
        cuenta_activo=cuenta,
    )
    assert DepreciacionService.calcular_depreciacion_mensual(activo) == Decimal("0.00")


def test_activo_baja_no_genera_cuota(setup_activo):
    setup_activo["activo"].estado = EstadoActivo.BAJA
    setup_activo["activo"].save()
    cuota = DepreciacionService.calcular_depreciacion_mensual(setup_activo["activo"])
    assert cuota == Decimal("0.00")


def test_generar_asiento_y_actualiza_acumulado(setup_activo, tenant_id):
    dep = DepreciacionService.generar_asiento_depreciacion(
        setup_activo["activo"], setup_activo["periodo"],
    )
    assert dep.valor_depreciacion == Decimal("60000.00")
    assert dep.valor_acumulado == Decimal("60000.00")
    assert dep.asiento_contable is not None
    assert dep.asiento_contable.estado == EstadoComprobante.CONTABILIZADO

    # El comprobante debió generar líneas en LibroDiario via signal.
    lineas = LibroDiario.objects.filter(
        tenant_id=setup_activo["tid"], comprobante_id=dep.asiento_contable.id,
    )
    assert lineas.count() == 2
    db_linea = lineas.get(cuenta_id=setup_activo["gasto"].id)
    cr_linea = lineas.get(cuenta_id=setup_activo["acum"].id)
    assert db_linea.debito == Decimal("60000.00")
    assert cr_linea.credito == Decimal("60000.00")

    # Activo refrescado con acumulado.
    setup_activo["activo"].refresh_from_db()
    assert setup_activo["activo"].depreciacion_acumulada == Decimal("60000.00")


def test_no_duplicar_depreciacion_en_mismo_mes(setup_activo):
    DepreciacionService.generar_asiento_depreciacion(
        setup_activo["activo"], setup_activo["periodo"],
    )
    with pytest.raises(DepreciacionDuplicadaError):
        DepreciacionService.generar_asiento_depreciacion(
            setup_activo["activo"], setup_activo["periodo"],
        )


def test_recalcular_acumulado(setup_activo, tenant_id):
    DepreciacionService.generar_asiento_depreciacion(
        setup_activo["activo"], setup_activo["periodo"],
    )
    periodo_feb = crear_periodo(tenant_id=setup_activo["tid"], vigencia=2025, mes=2)
    DepreciacionService.generar_asiento_depreciacion(
        setup_activo["activo"], periodo_feb,
    )
    total = DepreciacionService.recalcular_acumulado(setup_activo["activo"])
    assert total == Decimal("120000.00")


def test_procesar_mes_omite_baja_y_terreno(setup_activo, tenant_id):
    tid = setup_activo["tid"]
    cuenta = crear_cuenta(tenant_id=tid, codigo="150505")
    ActivoFijo.objects.create(
        tenant_id=tid,
        codigo="TR-1", nombre="Lote",
        categoria=CategoriaActivo.TERRENOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico=Decimal("500000.00"),
        vida_util_meses=0,
        cuenta_activo=cuenta,
    )
    ActivoFijo.objects.create(
        tenant_id=tid,
        codigo="EQ-002", nombre="x",
        categoria=CategoriaActivo.EQUIPOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico=Decimal("100.00"),
        vida_util_meses=12,
        cuenta_activo=cuenta,
        estado=EstadoActivo.BAJA,
    )
    res = DepreciacionService.procesar_mes(
        tenant_id=tid, vigencia=2025, mes=1,
    )
    # Solo el activo EQ-001 del setup tiene cuentas + es ACTIVO + categoría depreciable.
    # Terrenos y BAJA quedan excluidos a nivel de queryset, por eso no se contabilizan
    # como "omitidos" — pero tampoco generan depreciación.
    assert res["procesados"] == 1
    assert DepreciacionMensual.objects.filter(tenant_id=tid).count() == 1
