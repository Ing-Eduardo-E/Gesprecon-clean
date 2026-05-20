"""Cierre anual contable + apertura de vigencia siguiente (F3.5.j).

Reglas de dominio:

- **Cierre anual**: cancela los saldos acumulados de las clases de
  resultado (4 ingresos, 5 gastos, 6 costos de venta, 7 costos de
  producción) contra ``ParametrizacionEntidad.cuenta_resultado_ejercicio``
  (típicamente 3110). Genera un único `ComprobanteContable` con
  ``origen_referencia = CIERRE_ANUAL`` y ``origen_id = f"cierre-{vigencia}"``.
  Operación idempotente: si el comprobante existe se devuelve.

- **Apertura**: traslada los saldos finales de las clases 1/2/3 al
  período (vigencia+1, 1). Genera comprobante con
  ``origen_referencia = APERTURA`` y ``origen_id = f"apertura-{vigencia_siguiente}"``.
  Operación idempotente.

Tras crear el comprobante en estado ``BORRADOR`` se transita a
``CONTABILIZADO`` para que los signals existentes actualicen LibroDiario
y LibroMayor.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import (
    AsientoContable,
    ComprobanteContable,
    EstadoComprobante,
    EstadoPeriodo,
    LibroMayor,
    Naturaleza,
    OrigenReferencia,
    ParametrizacionEntidad,
    PeriodoContable,
    PlanCuentas,
    TipoComprobante,
)

ZERO = Decimal("0.00")

PREFIJOS_RESULTADO = ("4", "5", "6", "7")
PREFIJOS_BALANCE = ("1", "2", "3")


class CierreAnualError(Exception):
    """Error de dominio en el cierre/apertura anual."""


def _get_or_create_tipo(tenant_id, codigo: str, nombre: str) -> TipoComprobante:
    tipo, _ = TipoComprobante.objects.get_or_create(
        tenant_id=tenant_id,
        codigo=codigo,
        defaults={"nombre": nombre, "activo": True},
    )
    return tipo


def _get_or_create_periodo(tenant_id, vigencia: int, mes: int) -> PeriodoContable:
    periodo, created = PeriodoContable.objects.get_or_create(
        tenant_id=tenant_id,
        vigencia=vigencia,
        mes=mes,
        defaults={
            "estado": EstadoPeriodo.ABIERTA,
            "fecha_apertura": timezone.localdate(),
        },
    )
    if not created and periodo.estado == EstadoPeriodo.CERRADA:
        raise CierreAnualError(
            f"El período {vigencia}/{mes:02d} está CERRADO; reabra antes de operar."
        )
    return periodo


def _saldo_acumulado(tenant_id, vigencia: int) -> dict:
    """Devuelve dict cuenta_id → (debitos, creditos) acumulado mes 1..12."""
    agreg: dict = defaultdict(lambda: [ZERO, ZERO])
    qs = LibroMayor.objects.filter(tenant_id=tenant_id, vigencia=vigencia)
    for fila in qs:
        slot = agreg[fila.cuenta_id]
        slot[0] += fila.debitos or ZERO
        slot[1] += fila.creditos or ZERO
    return agreg


class CierreAnualService:
    """Cierre y apertura anuales."""

    # ------------------------------------------------------------------
    # CIERRE
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def ejecutar(
        cls, *, tenant_id, vigencia: int, user_id=None,
    ) -> ComprobanteContable:
        origen_id = f"cierre-{vigencia}"
        existente = ComprobanteContable.objects.filter(
            tenant_id=tenant_id,
            origen_referencia=OrigenReferencia.CIERRE_ANUAL,
            origen_id=origen_id,
        ).first()
        if existente is not None:
            return existente

        param = ParametrizacionEntidad.objects.filter(tenant_id=tenant_id).first()
        if param is None or param.cuenta_resultado_ejercicio_id is None:
            raise CierreAnualError(
                "Falta configurar cuenta_resultado_ejercicio en "
                "ParametrizacionEntidad."
            )
        cuenta_resultado = param.cuenta_resultado_ejercicio

        cuentas_resultado = list(
            PlanCuentas.objects.filter(
                tenant_id=tenant_id, es_imputable=True, activo=True,
            ).filter(codigo__regex=r"^[4-7]")
        )
        if not cuentas_resultado:
            raise CierreAnualError("No hay cuentas de resultado para cerrar.")

        saldos = _saldo_acumulado(tenant_id, vigencia)

        asientos_data: list[dict] = []
        total_debito_inverso = ZERO
        total_credito_inverso = ZERO
        for cuenta in cuentas_resultado:
            debitos_acum, creditos_acum = saldos.get(cuenta.id, (ZERO, ZERO))
            if debitos_acum == ZERO and creditos_acum == ZERO:
                continue
            # Asiento inverso: deja la cuenta en saldo cero al consolidar.
            asientos_data.append(
                {
                    "cuenta": cuenta,
                    "debito": creditos_acum,
                    "credito": debitos_acum,
                    "detalle": f"Cierre {vigencia} cuenta {cuenta.codigo}",
                }
            )
            total_debito_inverso += creditos_acum
            total_credito_inverso += debitos_acum

        if not asientos_data:
            raise CierreAnualError(
                f"No hay saldos por cerrar en vigencia {vigencia}."
            )

        diferencia = total_debito_inverso - total_credito_inverso
        if diferencia > 0:
            asientos_data.append(
                {
                    "cuenta": cuenta_resultado,
                    "debito": ZERO,
                    "credito": diferencia,
                    "detalle": f"Resultado del ejercicio {vigencia} (utilidad)",
                }
            )
        elif diferencia < 0:
            asientos_data.append(
                {
                    "cuenta": cuenta_resultado,
                    "debito": -diferencia,
                    "credito": ZERO,
                    "detalle": f"Resultado del ejercicio {vigencia} (pérdida)",
                }
            )

        tipo = _get_or_create_tipo(tenant_id, "CC", "Comprobante de Cierre")
        periodo = _get_or_create_periodo(tenant_id, vigencia, 12)
        return cls._crear_y_contabilizar(
            tenant_id=tenant_id,
            tipo=tipo,
            periodo=periodo,
            vigencia=vigencia,
            mes=12,
            concepto=f"Cierre anual {vigencia}",
            origen_referencia=OrigenReferencia.CIERRE_ANUAL,
            origen_id=origen_id,
            asientos_data=asientos_data,
            user_id=user_id,
        )

    # ------------------------------------------------------------------
    # APERTURA
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def apertura(
        cls, *, tenant_id, vigencia_siguiente: int, user_id=None,
    ) -> ComprobanteContable:
        vigencia = vigencia_siguiente - 1
        origen_id = f"apertura-{vigencia_siguiente}"
        existente = ComprobanteContable.objects.filter(
            tenant_id=tenant_id,
            origen_referencia=OrigenReferencia.APERTURA,
            origen_id=origen_id,
        ).first()
        if existente is not None:
            return existente

        cuentas_balance = list(
            PlanCuentas.objects.filter(
                tenant_id=tenant_id, es_imputable=True, activo=True,
            ).filter(codigo__regex=r"^[1-3]")
        )
        if not cuentas_balance:
            raise CierreAnualError(
                "No hay cuentas de balance para abrir."
            )

        saldos = _saldo_acumulado(tenant_id, vigencia)

        asientos_data: list[dict] = []
        total_debitos = ZERO
        total_creditos = ZERO
        for cuenta in cuentas_balance:
            debitos_acum, creditos_acum = saldos.get(cuenta.id, (ZERO, ZERO))
            saldo = debitos_acum - creditos_acum
            if saldo == ZERO:
                continue
            if cuenta.naturaleza == Naturaleza.DEBITO:
                if saldo > 0:
                    debito_apertura, credito_apertura = saldo, ZERO
                else:
                    debito_apertura, credito_apertura = ZERO, -saldo
            else:  # CREDITO
                if saldo < 0:
                    debito_apertura, credito_apertura = ZERO, -saldo
                else:
                    debito_apertura, credito_apertura = saldo, ZERO

            asientos_data.append(
                {
                    "cuenta": cuenta,
                    "debito": debito_apertura,
                    "credito": credito_apertura,
                    "detalle": f"Apertura {vigencia_siguiente} cuenta {cuenta.codigo}",
                }
            )
            total_debitos += debito_apertura
            total_creditos += credito_apertura

        if not asientos_data:
            raise CierreAnualError(
                f"No hay saldos de balance para abrir en {vigencia_siguiente}."
            )
        if total_debitos != total_creditos:
            raise CierreAnualError(
                "Apertura desbalanceada: "
                f"débitos={total_debitos} créditos={total_creditos}."
            )

        tipo = _get_or_create_tipo(tenant_id, "CA", "Comprobante de Apertura")
        periodo = _get_or_create_periodo(tenant_id, vigencia_siguiente, 1)
        return cls._crear_y_contabilizar(
            tenant_id=tenant_id,
            tipo=tipo,
            periodo=periodo,
            vigencia=vigencia_siguiente,
            mes=1,
            concepto=f"Apertura vigencia {vigencia_siguiente}",
            origen_referencia=OrigenReferencia.APERTURA,
            origen_id=origen_id,
            asientos_data=asientos_data,
            user_id=user_id,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _crear_y_contabilizar(
        *,
        tenant_id,
        tipo: TipoComprobante,
        periodo: PeriodoContable,
        vigencia: int,
        mes: int,
        concepto: str,
        origen_referencia: str,
        origen_id: str,
        asientos_data: list[dict],
        user_id,
    ) -> ComprobanteContable:
        tipo_lock = TipoComprobante.objects.select_for_update().get(pk=tipo.pk)
        tipo_lock.consecutivo_actual = (tipo_lock.consecutivo_actual or 0) + 1
        tipo_lock.save(update_fields=["consecutivo_actual", "updated_at"])

        comprobante = ComprobanteContable.objects.create(
            tenant_id=tenant_id,
            tipo=tipo_lock,
            numero=tipo_lock.consecutivo_actual,
            fecha=timezone.localdate(),
            vigencia=vigencia,
            mes=mes,
            periodo=periodo,
            concepto=concepto,
            estado=EstadoComprobante.BORRADOR,
            origen_referencia=origen_referencia,
            origen_id=origen_id,
            created_by=user_id,
            updated_by=user_id,
        )
        for idx, a in enumerate(asientos_data):
            AsientoContable.objects.create(
                comprobante=comprobante,
                tenant_id=tenant_id,
                cuenta=a["cuenta"],
                debito=a.get("debito") or ZERO,
                credito=a.get("credito") or ZERO,
                detalle=a.get("detalle", ""),
                orden=idx,
            )

        # Transición a CONTABILIZADO → signals actualizan LibroDiario / LibroMayor.
        comprobante.estado = EstadoComprobante.CONTABILIZADO
        comprobante.contabilizado_at = timezone.now()
        comprobante.contabilizado_by = user_id
        comprobante.updated_by = user_id
        comprobante.save(
            update_fields=[
                "estado",
                "contabilizado_at",
                "contabilizado_by",
                "updated_by",
                "updated_at",
            ]
        )
        return comprobante
