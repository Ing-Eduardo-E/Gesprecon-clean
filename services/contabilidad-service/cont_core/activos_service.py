"""Servicio de dominio para depreciación de activos fijos (NICSP 13).

Método línea recta:
    depreciación_mensual = (costo_historico - valor_residual) / vida_util_meses

Reglas:
- Terrenos no se deprecian.
- Activos en estado BAJA no se deprecian.
- No se duplica depreciación para un mismo (activo, vigencia, mes).
- El asiento contable se genera como ComprobanteContable + 2 AsientoContable:
    DB cuenta_gasto_depreciacion
    CR cuenta_depreciacion_acumulada
  El comprobante se crea BORRADOR y luego se transiciona a CONTABILIZADO
  para que el signal de libros (F3.5.c) genere las líneas de Diario/Mayor.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .libros_service import LibrosContablesService
from .event_emitter import emit
from .events import EVENT_ACTIVO_DEPRECIADO
from .models import (
    ActivoFijo,
    AsientoContable,
    CATEGORIAS_NO_DEPRECIABLES,
    ComprobanteContable,
    DepreciacionMensual,
    EstadoActivo,
    EstadoComprobante,
    EstadoPeriodo,
    OrigenReferencia,
    PeriodoContable,
    TipoComprobante,
)

ZERO = Decimal("0.00")
CENTAVO = Decimal("0.01")


class ActivoNoDepreciableError(Exception):
    """El activo no puede depreciarse (terreno, BAJA o sin cuentas)."""


class DepreciacionDuplicadaError(Exception):
    """Ya existe registro de depreciación para ese (activo, vigencia, mes)."""


class PeriodoCerradoError(Exception):
    """No se puede registrar depreciación en período CERRADO."""


CODIGO_TIPO_DEPRECIACION = "DM"


class DepreciacionService:
    """Orquesta cálculo + asiento + acumulado de depreciación."""

    # ------------------------------------------------------------------
    # Cálculo
    # ------------------------------------------------------------------

    @staticmethod
    def calcular_depreciacion_mensual(activo: ActivoFijo) -> Decimal:
        """Devuelve la cuota mensual por línea recta.

        Si el activo no es depreciable (terreno, BAJA o vida_util=0),
        retorna 0.00.
        """
        if activo.categoria in CATEGORIAS_NO_DEPRECIABLES:
            return ZERO
        if activo.estado != EstadoActivo.ACTIVO:
            return ZERO
        if not activo.vida_util_meses:
            return ZERO
        base = (activo.costo_historico or ZERO) - (activo.valor_residual or ZERO)
        if base <= ZERO:
            return ZERO
        cuota = base / Decimal(activo.vida_util_meses)
        return cuota.quantize(CENTAVO, rounding=ROUND_HALF_UP)

    # ------------------------------------------------------------------
    # Asiento contable
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def generar_asiento_depreciacion(
        cls,
        activo: ActivoFijo,
        periodo: PeriodoContable,
        *,
        user_id=None,
    ) -> DepreciacionMensual:
        """Genera depreciación mensual + comprobante contabilizado.

        Idempotente: si ya existe `DepreciacionMensual` para el mes,
        lanza `DepreciacionDuplicadaError`.
        """
        if not activo.es_depreciable:
            raise ActivoNoDepreciableError(
                f"Activo {activo.codigo} no es depreciable."
            )
        if periodo.estado == EstadoPeriodo.CERRADA:
            raise PeriodoCerradoError(
                f"Período {periodo.vigencia}-{periodo.mes:02d} CERRADO."
            )
        if periodo.tenant_id != activo.tenant_id:
            raise ActivoNoDepreciableError("Activo y período no comparten tenant.")
        if not activo.cuenta_gasto_depreciacion_id or not activo.cuenta_depreciacion_acumulada_id:
            raise ActivoNoDepreciableError(
                f"Activo {activo.codigo} no tiene cuentas de depreciación configuradas."
            )

        existente = DepreciacionMensual.objects.filter(
            tenant_id=activo.tenant_id,
            activo=activo,
            vigencia=periodo.vigencia,
            mes=periodo.mes,
        ).first()
        if existente is not None:
            raise DepreciacionDuplicadaError(
                f"Ya existe depreciación para {activo.codigo} "
                f"en {periodo.vigencia}-{periodo.mes:02d}."
            )

        valor = cls.calcular_depreciacion_mensual(activo)
        if valor <= ZERO:
            raise ActivoNoDepreciableError(
                f"Cuota calculada para {activo.codigo} es 0 o negativa."
            )

        comprobante = cls._crear_comprobante(activo, periodo, valor, user_id)

        acumulado_previo = activo.depreciacion_acumulada or ZERO
        acumulado_nuevo = (acumulado_previo + valor).quantize(
            CENTAVO, rounding=ROUND_HALF_UP
        )
        depreciacion = DepreciacionMensual.objects.create(
            tenant_id=activo.tenant_id,
            activo=activo,
            vigencia=periodo.vigencia,
            mes=periodo.mes,
            valor_depreciacion=valor,
            valor_acumulado=acumulado_nuevo,
            asiento_contable=comprobante,
            created_by=user_id,
            updated_by=user_id,
        )
        activo.depreciacion_acumulada = acumulado_nuevo
        activo.updated_by = user_id
        activo.save(update_fields=["depreciacion_acumulada", "updated_by", "updated_at"])
        emit(
            EVENT_ACTIVO_DEPRECIADO,
            tenant_id=activo.tenant_id,
            resource_id=depreciacion.id,
            payload={
                "activo_id": str(activo.id),
                "activo_codigo": activo.codigo,
                "vigencia": periodo.vigencia,
                "mes": periodo.mes,
                "valor_depreciacion": valor,
                "valor_acumulado": acumulado_nuevo,
                "comprobante_id": str(comprobante.id),
            },
            dedupe_key=(
                f"{EVENT_ACTIVO_DEPRECIADO}:{activo.tenant_id}:{activo.id}:"
                f"{periodo.vigencia}:{periodo.mes:02d}"
            ),
        )
        return depreciacion

    @staticmethod
    def _obtener_o_crear_tipo_dm(tenant_id, user_id=None) -> TipoComprobante:
        tipo, _ = TipoComprobante.objects.select_for_update().get_or_create(
            tenant_id=tenant_id,
            codigo=CODIGO_TIPO_DEPRECIACION,
            defaults={
                "nombre": "Depreciación Mensual",
                "created_by": user_id,
                "updated_by": user_id,
            },
        )
        return tipo

    @classmethod
    def _crear_comprobante(
        cls,
        activo: ActivoFijo,
        periodo: PeriodoContable,
        valor: Decimal,
        user_id,
    ) -> ComprobanteContable:
        tipo = cls._obtener_o_crear_tipo_dm(activo.tenant_id, user_id)
        tipo = TipoComprobante.objects.select_for_update().get(pk=tipo.pk)
        tipo.consecutivo_actual = (tipo.consecutivo_actual or 0) + 1
        tipo.save(update_fields=["consecutivo_actual", "updated_at"])

        comprobante = ComprobanteContable.objects.create(
            tenant_id=activo.tenant_id,
            tipo=tipo,
            numero=tipo.consecutivo_actual,
            fecha=timezone.localdate(),
            vigencia=periodo.vigencia,
            mes=periodo.mes,
            periodo=periodo,
            concepto=f"Depreciación mensual activo {activo.codigo} — {activo.nombre}",
            estado=EstadoComprobante.BORRADOR,
            origen_referencia=OrigenReferencia.MANUAL,
            origen_id=str(activo.id),
            created_by=user_id,
            updated_by=user_id,
        )
        AsientoContable.objects.create(
            tenant_id=activo.tenant_id,
            comprobante=comprobante,
            cuenta_id=activo.cuenta_gasto_depreciacion_id,
            debito=valor,
            credito=ZERO,
            detalle=f"Depreciación {activo.codigo}",
            orden=0,
        )
        AsientoContable.objects.create(
            tenant_id=activo.tenant_id,
            comprobante=comprobante,
            cuenta_id=activo.cuenta_depreciacion_acumulada_id,
            debito=ZERO,
            credito=valor,
            detalle=f"Depreciación acumulada {activo.codigo}",
            orden=1,
        )
        # Transición a CONTABILIZADO → signal dispara generación de libros.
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

    # ------------------------------------------------------------------
    # Acumulado y procesamiento masivo
    # ------------------------------------------------------------------

    @classmethod
    def recalcular_acumulado(cls, activo: ActivoFijo) -> Decimal:
        total = (
            DepreciacionMensual.objects.filter(
                tenant_id=activo.tenant_id, activo=activo,
            ).aggregate(s=Sum("valor_depreciacion"))["s"]
            or ZERO
        )
        total = total.quantize(CENTAVO, rounding=ROUND_HALF_UP)
        activo.depreciacion_acumulada = total
        activo.save(update_fields=["depreciacion_acumulada", "updated_at"])
        return total

    @classmethod
    def procesar_mes(
        cls,
        *,
        tenant_id,
        vigencia: int,
        mes: int,
        user_id=None,
    ) -> dict:
        """Genera depreciación para todos los activos depreciables del tenant."""
        try:
            periodo = PeriodoContable.objects.get(
                tenant_id=tenant_id, vigencia=vigencia, mes=mes,
            )
        except PeriodoContable.DoesNotExist as exc:
            raise PeriodoCerradoError(
                f"No existe período {vigencia}-{mes:02d} para el tenant."
            ) from exc
        if periodo.estado == EstadoPeriodo.CERRADA:
            raise PeriodoCerradoError(
                f"Período {vigencia}-{mes:02d} CERRADO."
            )

        activos = ActivoFijo.objects.filter(
            tenant_id=tenant_id, estado=EstadoActivo.ACTIVO,
        ).exclude(categoria__in=CATEGORIAS_NO_DEPRECIABLES)

        procesados = 0
        omitidos = 0
        for activo in activos:
            if not activo.es_depreciable:
                omitidos += 1
                continue
            try:
                cls.generar_asiento_depreciacion(activo, periodo, user_id=user_id)
                procesados += 1
            except DepreciacionDuplicadaError:
                omitidos += 1
            except ActivoNoDepreciableError:
                omitidos += 1
        return {
            "tenant_id": str(tenant_id),
            "vigencia": vigencia,
            "mes": mes,
            "procesados": procesados,
            "omitidos": omitidos,
        }
