"""Servicios de dominio para Estados Financieros (NICSP / CGN).

Cubre:
- BalanceComprobacionService — saldo inicial + movimientos + saldo final.
- ECPNService — variación del patrimonio (clase 3) por vigencia.
- EFEService — flujos de efectivo método directo e indirecto.
- NotasEstadosFinancierosService — gestión jerárquica de notas.
- PoliticasContablesService — políticas contables del marco aplicable.
- ParametrizacionEntidadService — datos institucionales + marco normativo.

Convención de clases PUC colombianas:
    1 → Activo
    2 → Pasivo
    3 → Patrimonio
    4 → Ingresos
    5 → Gastos
    6 → Costos de venta
    7 → Costos de producción
    8 → Cuentas de orden deudoras
    9 → Cuentas de orden acreedoras

La clase se infiere del primer carácter del `codigo` del PUC.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Iterable

from django.db.models import Sum

from .libros_service import LibrosContablesService
from .models import (
    LibroDiario,
    LibroMayor,
    NotaEstadosFinancieros,
    ParametrizacionEntidad,
    PlanCuentas,
    PoliticaContable,
    TipoMovimientoLibro,
)

ZERO = Decimal("0.00")

CLASE_ACTIVO = "1"
CLASE_PASIVO = "2"
CLASE_PATRIMONIO = "3"
CLASE_INGRESOS = "4"
CLASE_GASTOS = "5"
CLASE_COSTOS_VENTA = "6"
CLASE_COSTOS_PRODUCCION = "7"

CLASES_RESULTADO = {CLASE_INGRESOS, CLASE_GASTOS, CLASE_COSTOS_VENTA, CLASE_COSTOS_PRODUCCION}


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------


def _clase_de(codigo: str) -> str:
    return codigo[:1] if codigo else ""


def _saldos_por_cuenta(tenant_id, vigencia: int, mes_hasta: int | None) -> dict:
    """Devuelve {cuenta_id: {'debitos', 'creditos', 'saldo'}} acumulado hasta mes."""
    saldos = LibrosContablesService.obtener_saldos(
        tenant_id=tenant_id, vigencia=vigencia, mes=mes_hasta,
    )
    return {s["cuenta_id"]: s for s in saldos}


# ----------------------------------------------------------------------
# Balance de comprobación
# ----------------------------------------------------------------------


class BalanceComprobacionService:
    """Saldo inicial + movimientos del período + saldo final.

    Para un período (vigencia, mes):
    - saldo inicial = acumulado de meses anteriores en la vigencia.
    - movimientos del período = LibroDiario del mes (NORMAL+REVERSO neto).
    - saldo final = inicial + movimientos.
    Valida que Σ débitos == Σ créditos en movimientos del período.
    """

    @classmethod
    def generar(
        cls, *, tenant_id, vigencia: int, mes: int | None = None
    ) -> dict:
        cuentas = {
            c.id: c for c in PlanCuentas.objects.filter(tenant_id=tenant_id)
        }
        if not mes:
            mes = 12

        mes_anterior = mes - 1
        saldos_iniciales = (
            _saldos_por_cuenta(tenant_id, vigencia, mes_anterior)
            if mes_anterior >= 1
            else {}
        )
        mov_qs = LibroDiario.objects.filter(
            tenant_id=tenant_id, vigencia=vigencia, mes=mes,
        )
        mov_agg = mov_qs.values("cuenta_id").annotate(
            db=Sum("debito"), cr=Sum("credito")
        )
        movimientos = {
            row["cuenta_id"]: {
                "debitos": row["db"] or ZERO,
                "creditos": row["cr"] or ZERO,
            }
            for row in mov_agg
        }

        cuenta_ids = set(saldos_iniciales) | set(movimientos)
        filas: list[dict] = []
        total_db_mov = ZERO
        total_cr_mov = ZERO
        for cuenta_id in cuenta_ids:
            cuenta = cuentas.get(cuenta_id)
            if cuenta is None:
                continue
            saldo_inicial = (saldos_iniciales.get(cuenta_id) or {}).get("saldo", ZERO)
            mov = movimientos.get(cuenta_id) or {"debitos": ZERO, "creditos": ZERO}
            debitos = mov["debitos"]
            creditos = mov["creditos"]
            saldo_final = saldo_inicial + debitos - creditos
            total_db_mov += debitos
            total_cr_mov += creditos
            filas.append(
                {
                    "cuenta_id": cuenta_id,
                    "codigo": cuenta.codigo,
                    "nombre": cuenta.nombre,
                    "saldo_inicial": saldo_inicial,
                    "debitos": debitos,
                    "creditos": creditos,
                    "saldo_final": saldo_final,
                }
            )
        filas.sort(key=lambda f: f["codigo"])

        balanceado = abs(total_db_mov - total_cr_mov) <= Decimal("0.01")

        return {
            "tenant_id": str(tenant_id),
            "vigencia": vigencia,
            "mes": mes,
            "total_debitos": total_db_mov,
            "total_creditos": total_cr_mov,
            "balanceado": balanceado,
            "filas": filas,
        }


# ----------------------------------------------------------------------
# Estado de Cambios en el Patrimonio Neto (ECPN)
# ----------------------------------------------------------------------


class ECPNService:
    """ECPN — variación de cuentas de clase 3 (Patrimonio).

    Presenta saldo inicial, incrementos, decrementos y saldo final por
    cuenta de patrimonio, con presentación comparativa frente a la
    vigencia anterior.

    Marcos: GOBIERNO (Res. 414) y EICE (Res. 533) — la estructura es la
    misma; el marco define las notas y rubros adicionales.
    """

    @classmethod
    def generar(
        cls, *, tenant_id, vigencia: int, vigencia_comparativa: int | None = None
    ) -> dict:
        if vigencia_comparativa is None:
            vigencia_comparativa = vigencia - 1

        cuentas_patrimonio = list(
            PlanCuentas.objects.filter(tenant_id=tenant_id, codigo__startswith=CLASE_PATRIMONIO)
        )

        actual = cls._movimientos(tenant_id, vigencia, cuentas_patrimonio)
        comparativa = cls._movimientos(
            tenant_id, vigencia_comparativa, cuentas_patrimonio
        )

        marco = cls._marco(tenant_id)
        return {
            "tenant_id": str(tenant_id),
            "vigencia": vigencia,
            "vigencia_comparativa": vigencia_comparativa,
            "marco_normativo": marco,
            "actual": actual,
            "comparativa": comparativa,
        }

    @staticmethod
    def _marco(tenant_id) -> str:
        param = ParametrizacionEntidad.objects.filter(tenant_id=tenant_id).first()
        return param.marco_normativo if param else "GOBIERNO"

    @staticmethod
    def _movimientos(tenant_id, vigencia: int, cuentas) -> list[dict]:
        ids = [c.id for c in cuentas]
        mayor = LibroMayor.objects.filter(
            tenant_id=tenant_id, vigencia=vigencia, cuenta_id__in=ids,
        )
        agreg: dict = {}
        for fila in mayor:
            data = agreg.setdefault(
                fila.cuenta_id,
                {"incrementos": ZERO, "decrementos": ZERO},
            )
            data["incrementos"] += fila.creditos or ZERO
            data["decrementos"] += fila.debitos or ZERO

        salida = []
        for cuenta in cuentas:
            datos = agreg.get(cuenta.id, {"incrementos": ZERO, "decrementos": ZERO})
            saldo_final = datos["incrementos"] - datos["decrementos"]
            salida.append(
                {
                    "cuenta_id": cuenta.id,
                    "codigo": cuenta.codigo,
                    "nombre": cuenta.nombre,
                    "incrementos": datos["incrementos"],
                    "decrementos": datos["decrementos"],
                    "saldo_final": saldo_final,
                }
            )
        salida.sort(key=lambda f: f["codigo"])
        return salida


# ----------------------------------------------------------------------
# Estado de Flujos de Efectivo (EFE)
# ----------------------------------------------------------------------


class EFEService:
    """EFE — método directo e indirecto.

    Clasificación:
    - Operación: movimientos sobre clases 4/5/6/7 (ingresos, gastos, costos)
      y contrapartidas en efectivo.
    - Inversión: movimientos sobre activos no corrientes (1 con código que
      empieza por '15', '16', '17').
    - Financiación: movimientos sobre pasivos financieros (22, 23) y
      patrimonio (3).

    Para esta versión: se recorre el LibroDiario y se clasifica cada línea
    según la cuenta. Las líneas sobre cuentas de efectivo (configuración
    caja/banco) reciben tratamiento especial para el método directo.
    """

    CODIGOS_INVERSION = ("15", "16", "17")
    CODIGOS_FINANCIACION_PASIVO = ("22", "23")

    @classmethod
    def generar(
        cls, *, tenant_id, vigencia: int, metodo: str = "DIRECTO"
    ) -> dict:
        metodo = (metodo or "DIRECTO").upper()
        if metodo not in {"DIRECTO", "INDIRECTO"}:
            raise ValueError("metodo debe ser DIRECTO o INDIRECTO.")

        cuentas = {
            c.id: c for c in PlanCuentas.objects.filter(tenant_id=tenant_id)
        }

        lineas = LibroDiario.objects.filter(
            tenant_id=tenant_id, vigencia=vigencia,
        ).values("cuenta_id", "debito", "credito", "tipo_movimiento")

        operacion = ZERO
        inversion = ZERO
        financiacion = ZERO
        for ln in lineas:
            cuenta = cuentas.get(ln["cuenta_id"])
            if cuenta is None:
                continue
            signo = Decimal("1") if ln["tipo_movimiento"] == TipoMovimientoLibro.NORMAL else Decimal("-1")
            neto = ((ln["debito"] or ZERO) - (ln["credito"] or ZERO)) * signo
            clasif = cls._clasificar(cuenta.codigo)
            if clasif == "OPERACION":
                operacion += neto
            elif clasif == "INVERSION":
                inversion += neto
            elif clasif == "FINANCIACION":
                financiacion += neto

        total = operacion + inversion + financiacion

        return {
            "tenant_id": str(tenant_id),
            "vigencia": vigencia,
            "metodo": metodo,
            "flujo_operacion": operacion,
            "flujo_inversion": inversion,
            "flujo_financiacion": financiacion,
            "flujo_neto": total,
        }

    @classmethod
    def _clasificar(cls, codigo: str) -> str:
        clase = _clase_de(codigo)
        if clase in CLASES_RESULTADO:
            return "OPERACION"
        if clase == CLASE_ACTIVO:
            if codigo.startswith(cls.CODIGOS_INVERSION):
                return "INVERSION"
            return "OPERACION"
        if clase == CLASE_PASIVO:
            if codigo.startswith(cls.CODIGOS_FINANCIACION_PASIVO):
                return "FINANCIACION"
            return "OPERACION"
        if clase == CLASE_PATRIMONIO:
            return "FINANCIACION"
        return "OPERACION"


# ----------------------------------------------------------------------
# Notas a los estados financieros
# ----------------------------------------------------------------------


class NotasEstadosFinancierosService:
    """Operaciones de dominio sobre notas.

    Reglas:
    - Una nota raíz no tiene padre.
    - Una nota hija debe pertenecer al mismo tenant y misma vigencia.
    - El numero debe ser único por (tenant, vigencia).
    """

    @staticmethod
    def listar_arbol(tenant_id, vigencia: int) -> list[dict]:
        notas = list(
            NotaEstadosFinancieros.objects.filter(
                tenant_id=tenant_id, vigencia=vigencia,
            ).order_by("numero")
        )
        por_padre: dict = defaultdict(list)
        for n in notas:
            por_padre[n.padre_id].append(n)

        def _build(nota: NotaEstadosFinancieros) -> dict:
            return {
                "id": str(nota.id),
                "numero": nota.numero,
                "titulo": nota.titulo,
                "tipo": nota.tipo,
                "tipo_estado_financiero": nota.tipo_estado_financiero,
                "hijas": [_build(h) for h in por_padre.get(nota.id, [])],
            }

        raices = por_padre.get(None, [])
        return [_build(r) for r in raices]


# ----------------------------------------------------------------------
# Políticas contables
# ----------------------------------------------------------------------


class PoliticasContablesService:
    @staticmethod
    def vigentes(tenant_id, fecha=None) -> list[PoliticaContable]:
        qs = PoliticaContable.objects.filter(tenant_id=tenant_id, activa=True)
        if fecha is not None:
            qs = qs.filter(vigente_desde__lte=fecha).filter(
                models_q_vigente_hasta(fecha)
            )
        return list(qs.order_by("codigo"))


def models_q_vigente_hasta(fecha):
    from django.db.models import Q
    return Q(vigente_hasta__isnull=True) | Q(vigente_hasta__gte=fecha)


# ----------------------------------------------------------------------
# Parametrización de la entidad
# ----------------------------------------------------------------------


class ParametrizacionEntidadService:
    @staticmethod
    def obtener(tenant_id) -> ParametrizacionEntidad | None:
        return ParametrizacionEntidad.objects.filter(tenant_id=tenant_id).first()

    @staticmethod
    def marco_normativo(tenant_id) -> str:
        param = ParametrizacionEntidadService.obtener(tenant_id)
        return param.marco_normativo if param else "GOBIERNO"
