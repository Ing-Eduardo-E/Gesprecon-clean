"""Servicio de dominio para generación/reversión de libros contables.

Encapsula la lógica que dispara automáticamente la creación de líneas en
Libro Diario, Mayor y auxiliares cuando un comprobante cambia de estado.

Reglas:
- Todo cambio se ejecuta dentro de `transaction.atomic()`.
- `procesar_comprobante` y `procesar_anulacion` son idempotentes: usan
  `update_or_create` y aplican constraints únicas por (asiento, tipo_movimiento).
- Sólo movimientos sobre cuentas configuradas como `cuenta_caja` /
  `cuenta_banco` en `ConfiguracionContable` se replican en los auxiliares.
- El saldo del Mayor se calcula como `debitos - creditos` (sin distinguir
  naturaleza — las cuentas DEBITO quedan positivas, las CREDITO negativas).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterable

from django.db import transaction
from django.db.models import Sum

from .models import (
    AsientoContable,
    ComprobanteContable,
    ConfiguracionContable,
    EstadoComprobante,
    EstadoPeriodo,
    LibroAuxiliarBancos,
    LibroAuxiliarCaja,
    LibroDiario,
    LibroMayor,
    PlanCuentas,
    TipoMovimientoLibro,
)

ZERO = Decimal("0.00")


class PeriodoCerradoError(Exception):
    """Se intenta generar/revertir libros en un período CERRADO."""


class LibrosContablesService:
    """Orquesta la generación de libros desde comprobantes contabilizados."""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _config(tenant_id) -> ConfiguracionContable | None:
        return ConfiguracionContable.objects.filter(tenant_id=tenant_id).first()

    @staticmethod
    def _es_cuenta_banco(cuenta_id, cfg: ConfiguracionContable | None) -> bool:
        return bool(cfg and cfg.cuenta_banco_id and cfg.cuenta_banco_id == cuenta_id)

    @staticmethod
    def _es_cuenta_caja(cuenta_id, cfg: ConfiguracionContable | None) -> bool:
        return bool(cfg and cfg.cuenta_caja_id and cfg.cuenta_caja_id == cuenta_id)

    @staticmethod
    def _validar_periodo_abierto(comprobante: ComprobanteContable) -> None:
        if comprobante.periodo.estado == EstadoPeriodo.CERRADA:
            raise PeriodoCerradoError(
                f"Período {comprobante.vigencia}-{comprobante.mes:02d} CERRADO."
            )

    # ------------------------------------------------------------------
    # Generación al CONTABILIZAR
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_comprobante(cls, comprobante: ComprobanteContable) -> dict:
        """Genera líneas de Libro Diario + auxiliares y recalcula el Mayor.

        Idempotente — si ya hay líneas para este comprobante en modo NORMAL,
        las omite (constraint única por asiento+tipo_movimiento).
        """
        if comprobante.estado != EstadoComprobante.CONTABILIZADO:
            return {"diario": 0, "bancos": 0, "caja": 0, "mayor": 0}

        cls._validar_periodo_abierto(comprobante)

        tenant_id = comprobante.tenant_id
        cfg = cls._config(tenant_id)
        asientos = list(comprobante.asientos.select_related("cuenta").all())

        diario_count = cls._generar_diario(
            comprobante,
            asientos,
            tipo_movimiento=TipoMovimientoLibro.NORMAL,
        )
        bancos_count, caja_count = cls._generar_auxiliares(
            comprobante,
            asientos,
            cfg,
            tipo_movimiento=TipoMovimientoLibro.NORMAL,
        )
        mayor_count = cls.recalcular_mayor(
            tenant_id=tenant_id,
            vigencia=comprobante.vigencia,
            mes=comprobante.mes,
            cuentas=[a.cuenta_id for a in asientos],
        )
        return {
            "diario": diario_count,
            "bancos": bancos_count,
            "caja": caja_count,
            "mayor": mayor_count,
        }

    # ------------------------------------------------------------------
    # Reversión al ANULAR
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_anulacion(cls, comprobante: ComprobanteContable) -> dict:
        """Genera líneas REVERSO con débito↔crédito intercambiados.

        No borra las líneas NORMAL — preserva traza de auditoría.
        """
        if comprobante.estado != EstadoComprobante.ANULADO:
            return {"diario": 0, "bancos": 0, "caja": 0, "mayor": 0}

        cls._validar_periodo_abierto(comprobante)

        tenant_id = comprobante.tenant_id
        cfg = cls._config(tenant_id)
        asientos = list(comprobante.asientos.select_related("cuenta").all())

        diario_count = cls._generar_diario(
            comprobante,
            asientos,
            tipo_movimiento=TipoMovimientoLibro.REVERSO,
        )
        bancos_count, caja_count = cls._generar_auxiliares(
            comprobante,
            asientos,
            cfg,
            tipo_movimiento=TipoMovimientoLibro.REVERSO,
        )
        mayor_count = cls.recalcular_mayor(
            tenant_id=tenant_id,
            vigencia=comprobante.vigencia,
            mes=comprobante.mes,
            cuentas=[a.cuenta_id for a in asientos],
        )
        return {
            "diario": diario_count,
            "bancos": bancos_count,
            "caja": caja_count,
            "mayor": mayor_count,
        }

    # ------------------------------------------------------------------
    # Generadores internos
    # ------------------------------------------------------------------

    @staticmethod
    def _generar_diario(
        comprobante: ComprobanteContable,
        asientos: Iterable[AsientoContable],
        *,
        tipo_movimiento: str,
    ) -> int:
        creadas = 0
        for asiento in asientos:
            if tipo_movimiento == TipoMovimientoLibro.REVERSO:
                debito = asiento.credito or ZERO
                credito = asiento.debito or ZERO
            else:
                debito = asiento.debito or ZERO
                credito = asiento.credito or ZERO
            _, created = LibroDiario.objects.update_or_create(
                tenant_id=comprobante.tenant_id,
                asiento_id=asiento.id,
                tipo_movimiento=tipo_movimiento,
                defaults={
                    "comprobante_id": comprobante.id,
                    "cuenta_id": asiento.cuenta_id,
                    "fecha": comprobante.fecha,
                    "vigencia": comprobante.vigencia,
                    "mes": comprobante.mes,
                    "debito": debito,
                    "credito": credito,
                    "detalle": asiento.detalle or comprobante.concepto[:500],
                    "tercero_id": asiento.tercero_id,
                    "centro_costo_id": asiento.centro_costo_id,
                    "orden": asiento.orden,
                },
            )
            if created:
                creadas += 1
        return creadas

    @classmethod
    def _generar_auxiliares(
        cls,
        comprobante: ComprobanteContable,
        asientos: Iterable[AsientoContable],
        cfg: ConfiguracionContable | None,
        *,
        tipo_movimiento: str,
    ) -> tuple[int, int]:
        bancos = 0
        caja = 0
        if cfg is None:
            return bancos, caja
        for asiento in asientos:
            es_banco = cls._es_cuenta_banco(asiento.cuenta_id, cfg)
            es_caja = cls._es_cuenta_caja(asiento.cuenta_id, cfg)
            if not (es_banco or es_caja):
                continue

            if tipo_movimiento == TipoMovimientoLibro.REVERSO:
                debito = asiento.credito or ZERO
                credito = asiento.debito or ZERO
            else:
                debito = asiento.debito or ZERO
                credito = asiento.credito or ZERO

            defaults = {
                "comprobante_id": comprobante.id,
                "cuenta_id": asiento.cuenta_id,
                "fecha": comprobante.fecha,
                "vigencia": comprobante.vigencia,
                "mes": comprobante.mes,
                "debito": debito,
                "credito": credito,
                "detalle": asiento.detalle or comprobante.concepto[:500],
                "tercero_id": asiento.tercero_id,
            }
            if es_banco:
                _, created = LibroAuxiliarBancos.objects.update_or_create(
                    tenant_id=comprobante.tenant_id,
                    asiento_id=asiento.id,
                    tipo_movimiento=tipo_movimiento,
                    defaults=defaults,
                )
                if created:
                    bancos += 1
            if es_caja:
                _, created = LibroAuxiliarCaja.objects.update_or_create(
                    tenant_id=comprobante.tenant_id,
                    asiento_id=asiento.id,
                    tipo_movimiento=tipo_movimiento,
                    defaults=defaults,
                )
                if created:
                    caja += 1
        return bancos, caja

    # ------------------------------------------------------------------
    # Mayor
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def recalcular_mayor(
        cls,
        *,
        tenant_id,
        vigencia: int,
        mes: int,
        cuentas: Iterable | None = None,
    ) -> int:
        """Recalcula filas de LibroMayor a partir del Libro Diario.

        Idempotente: borra y vuelve a crear las filas afectadas.
        Si `cuentas` viene, sólo afecta esas cuentas. Si no, todas las del
        período.
        """
        qs = LibroDiario.objects.filter(
            tenant_id=tenant_id, vigencia=vigencia, mes=mes,
        )
        if cuentas:
            cuentas = list({c for c in cuentas if c is not None})
            qs = qs.filter(cuenta_id__in=cuentas)

        # Borrar filas previas del mayor para esas cuentas+período (recálculo limpio)
        mayor_qs = LibroMayor.objects.filter(
            tenant_id=tenant_id, vigencia=vigencia, mes=mes,
        )
        if cuentas:
            mayor_qs = mayor_qs.filter(cuenta_id__in=cuentas)
        mayor_qs.delete()

        agregados = (
            qs.values("cuenta_id")
            .annotate(total_db=Sum("debito"), total_cr=Sum("credito"))
        )
        creadas = 0
        for row in agregados:
            debitos = row["total_db"] or ZERO
            creditos = row["total_cr"] or ZERO
            LibroMayor.objects.create(
                tenant_id=tenant_id,
                cuenta_id=row["cuenta_id"],
                vigencia=vigencia,
                mes=mes,
                debitos=debitos,
                creditos=creditos,
                saldo=debitos - creditos,
            )
            creadas += 1
        return creadas

    # ------------------------------------------------------------------
    # Consulta de saldos
    # ------------------------------------------------------------------

    @staticmethod
    def obtener_saldos(
        *, tenant_id, vigencia: int, mes: int | None = None
    ) -> list[dict]:
        """Devuelve saldos por cuenta acumulados hasta el mes indicado.

        Si `mes` es None, devuelve el total por cuenta de toda la vigencia.
        """
        qs = LibroMayor.objects.filter(tenant_id=tenant_id, vigencia=vigencia)
        if mes is not None:
            qs = qs.filter(mes__lte=mes)
        agregados = (
            qs.values("cuenta_id")
            .annotate(
                debitos=Sum("debitos"),
                creditos=Sum("creditos"),
            )
            .order_by("cuenta_id")
        )
        salida = []
        for row in agregados:
            debitos = row["debitos"] or ZERO
            creditos = row["creditos"] or ZERO
            salida.append(
                {
                    "cuenta_id": row["cuenta_id"],
                    "debitos": debitos,
                    "creditos": creditos,
                    "saldo": debitos - creditos,
                }
            )
        return salida
