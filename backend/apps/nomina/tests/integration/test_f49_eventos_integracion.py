"""
F4.9 — Tests de INTEGRACIÓN para eventos_nomina (PostgreSQL real).

Verifica que:
- ``emitir_empleado_creado`` persiste un ``OutboxEvent`` en la BD.
- La dedupe_key garantiza idempotencia (doble llamada → 1 evento).
- Un rollback de transacción NO persiste el evento.
- Los eventos se aíslan por tenant (multi-tenant).
- Las nuevas funciones de periodo y DIAN persisten correctamente.
- El payload contiene los campos mínimos esperados.

Requisito: ``transaction=True`` para que ``transaction.on_commit`` se ejecute.
Todos los casos usan ``TransactionTestCase`` (Django) para esto.

Ejecutar:
    pytest backend/apps/nomina/tests/integration/test_f49_eventos_integracion.py -v
"""
from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.test import TransactionTestCase

from apps.comun.models import OutboxEvent
from apps.nomina.domain.services.eventos_nomina import (
    TOPIC_DIAN_DOCUMENTO_EMITIDO,
    TOPIC_EMPLEADO_ACTUALIZADO,
    TOPIC_EMPLEADO_CARGO_CAMBIADO,
    TOPIC_EMPLEADO_CREADO,
    TOPIC_EMPLEADO_REACTIVADO,
    TOPIC_EMPLEADO_RETIRADO,
    TOPIC_EMPLEADO_SALARIO_CAMBIADO,
    TOPIC_PERIODO_LIQUIDADO,
    TOPIC_PERIODO_PAGADO,
    emitir_dian_documento_emitido,
    emitir_empleado_actualizado,
    emitir_empleado_cargo_cambiado,
    emitir_empleado_creado,
    emitir_empleado_reactivado,
    emitir_empleado_retirado,
    emitir_empleado_salario_cambiado,
    emitir_periodo_liquidado,
    emitir_periodo_pagado,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
)

import datetime


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _limpiar_outbox():
    OutboxEvent.objects.all().delete()


def _count(topic: str) -> int:
    return OutboxEvent.objects.filter(topic=topic).count()


def _get_one(topic: str) -> OutboxEvent:
    return OutboxEvent.objects.get(topic=topic)


# ===========================================================================
# 1) Empleado creado
# ===========================================================================

class TestEmpleadoCreadoIntegracion(TransactionTestCase):

    def setUp(self):
        _limpiar_outbox()
        self.empresa = crear_empresa(tag="F49C")
        self.beneficiario = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(self.empresa, self.beneficiario)

    def test_emitir_crea_outbox_event(self):
        with transaction.atomic():
            emitir_empleado_creado(self.empleado)
        self.assertEqual(_count(TOPIC_EMPLEADO_CREADO), 1)

    def test_payload_contiene_campos_minimos(self):
        with transaction.atomic():
            emitir_empleado_creado(self.empleado)
        evento = _get_one(TOPIC_EMPLEADO_CREADO)
        self.assertEqual(evento.payload["empleado_id"], self.empleado.pk)
        self.assertEqual(evento.payload["empresa_id"], self.empresa.pk)
        self.assertIn("snapshot", evento.payload)

    def test_tenant_id_correcto(self):
        with transaction.atomic():
            emitir_empleado_creado(self.empleado)
        evento = _get_one(TOPIC_EMPLEADO_CREADO)
        self.assertEqual(evento.tenant_id, self.empresa.pk)

    def test_snapshot_en_payload_tiene_campos(self):
        with transaction.atomic():
            emitir_empleado_creado(self.empleado)
        evento = _get_one(TOPIC_EMPLEADO_CREADO)
        snap = evento.payload["snapshot"]
        for campo in ("estado", "salario_base", "tipo_contrato"):
            self.assertIn(campo, snap)

    def test_dedupe_key_idempotente(self):
        """Doble llamada con misma dedupe_key → solo 1 OutboxEvent."""
        with transaction.atomic():
            emitir_empleado_creado(self.empleado)
        with transaction.atomic():
            emitir_empleado_creado(self.empleado)
        self.assertEqual(_count(TOPIC_EMPLEADO_CREADO), 1)

    def test_rollback_no_persiste(self):
        try:
            with transaction.atomic():
                emitir_empleado_creado(self.empleado)
                raise RuntimeError("forzar rollback")
        except RuntimeError:
            pass
        self.assertEqual(_count(TOPIC_EMPLEADO_CREADO), 0)


# ===========================================================================
# 2) Empleado actualizado
# ===========================================================================

class TestEmpleadoActualizadoIntegracion(TransactionTestCase):

    def setUp(self):
        _limpiar_outbox()
        self.empresa = crear_empresa(tag="F49U")
        self.beneficiario = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(self.empresa, self.beneficiario)

    def test_sin_cambios_no_persiste(self):
        with transaction.atomic():
            emitir_empleado_actualizado(self.empleado, {})
        self.assertEqual(_count(TOPIC_EMPLEADO_ACTUALIZADO), 0)

    def test_con_cambios_persiste(self):
        cambios = {"cargo": ["Tesorero", "Director"]}
        with transaction.atomic():
            emitir_empleado_actualizado(self.empleado, cambios)
        self.assertEqual(_count(TOPIC_EMPLEADO_ACTUALIZADO), 1)

    def test_payload_contiene_cambios(self):
        cambios = {"salario_base": ["1500000", "2000000"]}
        with transaction.atomic():
            emitir_empleado_actualizado(self.empleado, cambios)
        evento = _get_one(TOPIC_EMPLEADO_ACTUALIZADO)
        self.assertEqual(evento.payload["cambios"], cambios)


# ===========================================================================
# 3) Empleado retirado / reactivado
# ===========================================================================

class TestEmpleadoRetiradoReactivadoIntegracion(TransactionTestCase):

    def setUp(self):
        _limpiar_outbox()
        self.empresa = crear_empresa(tag="F49RR")
        self.beneficiario = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(self.empresa, self.beneficiario)

    def test_emitir_retirado_persiste(self):
        with transaction.atomic():
            emitir_empleado_retirado(self.empleado, motivo="renuncia")
        self.assertEqual(_count(TOPIC_EMPLEADO_RETIRADO), 1)
        evento = _get_one(TOPIC_EMPLEADO_RETIRADO)
        self.assertEqual(evento.payload["motivo"], "renuncia")

    def test_emitir_reactivado_persiste(self):
        with transaction.atomic():
            emitir_empleado_reactivado(self.empleado)
        self.assertEqual(_count(TOPIC_EMPLEADO_REACTIVADO), 1)


# ===========================================================================
# 4) Salario y cargo cambiados
# ===========================================================================

class TestSalarioYCargoCambiadoIntegracion(TransactionTestCase):

    def setUp(self):
        _limpiar_outbox()
        self.empresa = crear_empresa(tag="F49SC")
        self.beneficiario = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(self.empresa, self.beneficiario)

    def test_emitir_salario_cambiado_persiste(self):
        with transaction.atomic():
            emitir_empleado_salario_cambiado(
                self.empleado,
                anterior=Decimal("1_500_000"),
                nuevo=Decimal("1_800_000"),
                fecha_efectiva=datetime.date(2025, 7, 1),
            )
        self.assertEqual(_count(TOPIC_EMPLEADO_SALARIO_CAMBIADO), 1)

    def test_emitir_cargo_cambiado_persiste(self):
        with transaction.atomic():
            emitir_empleado_cargo_cambiado(
                self.empleado,
                anterior="Tesorero",
                nuevo="Director",
                fecha_efectiva=datetime.date(2025, 8, 1),
            )
        self.assertEqual(_count(TOPIC_EMPLEADO_CARGO_CAMBIADO), 1)
        evento = _get_one(TOPIC_EMPLEADO_CARGO_CAMBIADO)
        self.assertEqual(evento.payload["anterior"], "Tesorero")
        self.assertEqual(evento.payload["nuevo"], "Director")


# ===========================================================================
# 5) Multi-tenant
# ===========================================================================

class TestMultiTenantIntegracion(TransactionTestCase):

    def setUp(self):
        _limpiar_outbox()

    def test_eventos_separados_por_empresa(self):
        empresa_a = crear_empresa(tag="F49A")
        empresa_b = crear_empresa(tag="F49B")
        bene_a = crear_beneficiario(empresa_a)
        bene_b = crear_beneficiario(empresa_b)
        emp_a = crear_empleado(empresa_a, bene_a)
        emp_b = crear_empleado(empresa_b, bene_b)

        with transaction.atomic():
            emitir_empleado_creado(emp_a)
        with transaction.atomic():
            emitir_empleado_creado(emp_b)

        self.assertEqual(_count(TOPIC_EMPLEADO_CREADO), 2)
        tenants = set(
            OutboxEvent.objects.filter(topic=TOPIC_EMPLEADO_CREADO)
            .values_list("tenant_id", flat=True)
        )
        self.assertIn(empresa_a.pk, tenants)
        self.assertIn(empresa_b.pk, tenants)
        self.assertNotEqual(empresa_a.pk, empresa_b.pk)


# ===========================================================================
# 6) Periodo liquidado / pagado
# ===========================================================================

class TestPeriodoLiquidadoPagadoIntegracion(TransactionTestCase):

    def setUp(self):
        _limpiar_outbox()
        self.empresa = crear_empresa(tag="F49P")

    def test_emitir_periodo_liquidado_persiste(self):
        with transaction.atomic():
            emitir_periodo_liquidado(
                empresa_id=self.empresa.pk,
                periodo_id=100,
                anio=2025,
                mes=6,
                tipo_periodo="mensual",
            )
        self.assertEqual(_count(TOPIC_PERIODO_LIQUIDADO), 1)
        evento = _get_one(TOPIC_PERIODO_LIQUIDADO)
        self.assertEqual(evento.tenant_id, self.empresa.pk)
        self.assertEqual(evento.payload["periodo_id"], 100)
        self.assertEqual(evento.payload["anio"], 2025)
        self.assertEqual(evento.payload["mes"], 6)
        self.assertEqual(evento.payload["tipo_periodo"], "mensual")

    def test_emitir_periodo_pagado_persiste(self):
        with transaction.atomic():
            emitir_periodo_pagado(
                empresa_id=self.empresa.pk,
                periodo_id=100,
                anio=2025,
                mes=6,
                tipo_periodo="mensual",
            )
        self.assertEqual(_count(TOPIC_PERIODO_PAGADO), 1)
        evento = _get_one(TOPIC_PERIODO_PAGADO)
        self.assertEqual(evento.tenant_id, self.empresa.pk)

    def test_periodo_liquidado_dedupe_idempotente(self):
        for _ in range(2):
            with transaction.atomic():
                emitir_periodo_liquidado(
                    empresa_id=self.empresa.pk,
                    periodo_id=100,
                    anio=2025,
                    mes=6,
                    tipo_periodo="mensual",
                )
        self.assertEqual(_count(TOPIC_PERIODO_LIQUIDADO), 1)


# ===========================================================================
# 7) DIAN documento emitido
# ===========================================================================

class TestDianDocumentoEmitidoIntegracion(TransactionTestCase):

    def setUp(self):
        _limpiar_outbox()
        self.empresa = crear_empresa(tag="F49D")

    def test_emitir_dian_documento_persiste(self):
        with transaction.atomic():
            emitir_dian_documento_emitido(
                empresa_id=self.empresa.pk,
                documento_id=55,
                cune="CUNE-ABCDEF123",
                tipo_documento="nomina_individual",
                numero="NI-2025-001",
            )
        self.assertEqual(_count(TOPIC_DIAN_DOCUMENTO_EMITIDO), 1)
        evento = _get_one(TOPIC_DIAN_DOCUMENTO_EMITIDO)
        self.assertEqual(evento.tenant_id, self.empresa.pk)
        self.assertEqual(evento.payload["cune"], "CUNE-ABCDEF123")
        self.assertEqual(evento.payload["tipo_documento"], "nomina_individual")

    def test_emitir_dian_cune_none_persiste(self):
        with transaction.atomic():
            emitir_dian_documento_emitido(
                empresa_id=self.empresa.pk,
                documento_id=56,
                cune=None,
                tipo_documento="nota_ajuste",
                numero="NA-2025-001",
            )
        self.assertEqual(_count(TOPIC_DIAN_DOCUMENTO_EMITIDO), 1)
        evento = _get_one(TOPIC_DIAN_DOCUMENTO_EMITIDO)
        self.assertIsNone(evento.payload["cune"])

    def test_dian_dedupe_idempotente(self):
        for _ in range(2):
            with transaction.atomic():
                emitir_dian_documento_emitido(
                    empresa_id=self.empresa.pk,
                    documento_id=55,
                    cune="CUNE-ABCDEF123",
                    tipo_documento="nomina_individual",
                    numero="NI-2025-001",
                )
        self.assertEqual(_count(TOPIC_DIAN_DOCUMENTO_EMITIDO), 1)
