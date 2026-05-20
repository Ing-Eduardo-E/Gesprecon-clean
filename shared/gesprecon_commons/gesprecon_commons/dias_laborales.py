"""Días laborales y cálculo de fechas de pago (puro, sin Django).

Migrado desde `apps/comun/utils/dias_laborales.py`.
Excluye `obtener_config_dias_laborales_empresa` (depende de Django ORM y vive en el monolito
o en `core-platform` como helper interno).

Funcionalidad:
- es_dia_laboral: lunes-viernes por defecto + excluye festivos colombianos.
- ajustar_a_dia_laboral: siguiente/anterior día laboral.
- calcular_fecha_pago_rango: primer día hábil dentro del rango 25-30.
- generar_fechas_cronograma: cronograma respetando vigencia, modalidad y proporcionalidad.
- generar_cronograma_inteligente: cronograma con anticipo, primer mes proporcional y tope vigencia.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from .festivos_colombianos import es_festivo_colombiano

DIAS_SEMANA_MAP = {
    0: "lunes",
    1: "martes",
    2: "miercoles",
    3: "jueves",
    4: "viernes",
    5: "sabado",
    6: "domingo",
}

CONFIG_DEFAULT_DIAS_LABORALES: dict[str, bool] = {
    "lunes": True,
    "martes": True,
    "miercoles": True,
    "jueves": True,
    "viernes": True,
    "sabado": False,
    "domingo": False,
}

CONFIGURACIONES_HORARIO: dict[str, dict[str, bool]] = {
    "LUN_VIE": CONFIG_DEFAULT_DIAS_LABORALES,
    "LUN_SAB": {**CONFIG_DEFAULT_DIAS_LABORALES, "sabado": True},
    "MAR_SAB": {
        "lunes": False,
        "martes": True,
        "miercoles": True,
        "jueves": True,
        "viernes": True,
        "sabado": True,
        "domingo": False,
    },
}


def es_dia_laboral(
    fecha: date,
    config_dias_laborales: dict[str, bool] | None = None,
    verificar_festivos: bool = True,
) -> bool:
    if hasattr(fecha, "date"):
        fecha = fecha.date()  # type: ignore[assignment]
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    if verificar_festivos and es_festivo_colombiano(fecha):
        return False
    return config_dias_laborales.get(DIAS_SEMANA_MAP[fecha.weekday()], False)


def ajustar_a_dia_laboral(
    fecha: date,
    config_dias_laborales: dict[str, bool] | None = None,
    direccion: str = "siguiente",
    max_intentos: int = 14,
) -> date:
    if hasattr(fecha, "date"):
        fecha = fecha.date()  # type: ignore[assignment]
    if es_dia_laboral(fecha, config_dias_laborales):
        return fecha
    delta = timedelta(days=1 if direccion == "siguiente" else -1)
    cursor = fecha
    for _ in range(max_intentos):
        cursor = cursor + delta
        if es_dia_laboral(cursor, config_dias_laborales):
            return cursor
    return fecha


def obtener_ultimo_dia_mes(anio: int, mes: int) -> int:
    siguiente = date(anio + 1, 1, 1) if mes == 12 else date(anio, mes + 1, 1)
    return (siguiente - timedelta(days=1)).day


def calcular_fecha_pago_rango(
    anio: int,
    mes: int,
    dia_inicio_rango: int = 25,
    dia_fin_rango: int = 30,
    config_dias_laborales: dict[str, bool] | None = None,
) -> date:
    """Primer día hábil dentro del rango. Si no hay, retrocede al hábil anterior."""
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES

    ultimo_dia_mes = obtener_ultimo_dia_mes(anio, mes)
    dia_fin_real = min(dia_fin_rango, ultimo_dia_mes)
    dia_inicio_real = min(dia_inicio_rango, dia_fin_real)

    for dia in range(dia_inicio_real, dia_fin_real + 1):
        candidata = date(anio, mes, dia)
        if es_dia_laboral(candidata, config_dias_laborales):
            return candidata

    for dia in range(dia_inicio_real - 1, 0, -1):
        candidata = date(anio, mes, dia)
        if es_dia_laboral(candidata, config_dias_laborales):
            return candidata

    return date(anio, mes, dia_inicio_real)


def obtener_ultimos_dias_habiles_mes(
    anio: int,
    mes: int,
    cantidad_dias: int = 2,
    config_dias_laborales: dict[str, bool] | None = None,
) -> list[date]:
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    resultado: list[date] = []
    for dia in range(obtener_ultimo_dia_mes(anio, mes), 0, -1):
        candidata = date(anio, mes, dia)
        if es_dia_laboral(candidata, config_dias_laborales):
            resultado.append(candidata)
            if len(resultado) >= cantidad_dias:
                break
    return resultado


_INCREMENTOS_MESES = {
    "MENSUAL": 1,
    "BIMESTRAL": 2,
    "TRIMESTRAL": 3,
    "SEMESTRAL": 6,
    "ANUAL": 12,
    "UNICO_PAGO": 0,
}


def generar_fechas_cronograma(
    fecha_inicio: date,
    numero_cuotas: int,
    modalidad_pago: str,
    dia_inicio_rango_pago: int = 25,
    dia_fin_rango_pago: int = 30,
    config_dias_laborales: dict[str, bool] | None = None,
) -> list[dict]:
    """Cronograma de pagos: primer pago en mes del contrato + incrementos según modalidad."""
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    if hasattr(fecha_inicio, "date"):
        fecha_inicio = fecha_inicio.date()  # type: ignore[assignment]

    incremento = _INCREMENTOS_MESES.get(modalidad_pago, 1)
    fechas: list[dict] = []

    for i in range(numero_cuotas):
        if modalidad_pago == "UNICO_PAGO":
            mes_pago = fecha_inicio.month
            anio_pago = fecha_inicio.year
        else:
            meses_adicionales = (i + 1) * incremento
            mes_total = fecha_inicio.month + meses_adicionales - 1
            anio_pago = fecha_inicio.year + (mes_total // 12)
            mes_pago = (mes_total % 12) + 1
            if mes_pago == 0:
                mes_pago = 12
                anio_pago -= 1

        fechas.append(
            {
                "numero_cuota": i + 1,
                "fecha_pago": calcular_fecha_pago_rango(
                    anio_pago,
                    mes_pago,
                    dia_inicio_rango_pago,
                    dia_fin_rango_pago,
                    config_dias_laborales,
                ),
                "mes": mes_pago,
                "anio": anio_pago,
            }
        )

    return fechas


def obtener_resumen_dias_laborales(config_dias_laborales: dict[str, bool]) -> str:
    """Resumen legible: 'Lunes a Viernes', 'Todos los días', etc."""
    dias_orden = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
    activos = [d for d in dias_orden if config_dias_laborales.get(d, False)]

    if not activos:
        return "Ningún día configurado"
    if len(activos) == 7:
        return "Todos los días"
    if activos == ["lunes", "martes", "miercoles", "jueves", "viernes"]:
        return "Lunes a Viernes"
    if activos == ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado"]:
        return "Lunes a Sábado"
    if activos == ["martes", "miercoles", "jueves", "viernes", "sabado"]:
        return "Martes a Sábado"

    nombres = [d.capitalize() for d in activos]
    if len(nombres) <= 3:
        return ", ".join(nombres)
    return f"{len(nombres)} días por semana"


def crear_snapshot_configuracion(
    config_dias_laborales: dict[str, bool],
    dia_inicio_rango: int = 25,
    dia_fin_rango: int = 30,
    ajustar_pagos_primeros_dias: bool = True,
    dia_limite_pago_mes: int = 28,
) -> dict:
    return {
        "dias_laborales": dict(config_dias_laborales),
        "dia_inicio_rango_pago": dia_inicio_rango,
        "dia_fin_rango_pago": dia_fin_rango,
        "ajustar_pagos_primeros_dias": ajustar_pagos_primeros_dias,
        "dia_limite_pago_mes": dia_limite_pago_mes,
        "resumen": obtener_resumen_dias_laborales(config_dias_laborales),
    }


def calcular_dias_trabajados_mes(fecha_inicio: date, anio: int, mes: int) -> tuple[int, int, bool]:
    """(días_trabajados, días_mes, mes_completo). Regla: inicio del 1-5 = mes completo."""
    if hasattr(fecha_inicio, "date"):
        fecha_inicio = fecha_inicio.date()  # type: ignore[assignment]
    dias_mes = obtener_ultimo_dia_mes(anio, mes)
    dia_inicio = fecha_inicio.day
    es_mes_completo = 1 <= dia_inicio <= 5
    if es_mes_completo:
        return (dias_mes, dias_mes, True)
    return (dias_mes - dia_inicio + 1, dias_mes, False)


def generar_cronograma_inteligente(
    fecha_contrato: date,
    duracion_meses: int,
    valor_total: Decimal,
    vigencia_fiscal: int,
    modalidad_pago: str = "MENSUAL",
    tiene_anticipo: bool = False,
    valor_anticipo: Decimal = Decimal("0"),
    config_dias_laborales: dict[str, bool] | None = None,
    dia_inicio_rango_pago: int = 25,
    dia_fin_rango_pago: int = 30,
) -> list[dict]:
    """Cronograma con anticipo, primer mes proporcional y tope de vigencia fiscal."""
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    if hasattr(fecha_contrato, "date"):
        fecha_contrato = fecha_contrato.date()  # type: ignore[assignment]

    valor_total = Decimal(str(valor_total))
    valor_anticipo = Decimal(str(valor_anticipo))

    dia_contrato = fecha_contrato.day  # noqa: F841 (reservado para extensiones futuras)
    mes_contrato = fecha_contrato.month
    anio_contrato = fecha_contrato.year

    valor_restante = valor_total - valor_anticipo

    dias_trabajados, dias_mes, es_mes_completo = calcular_dias_trabajados_mes(
        fecha_contrato, anio_contrato, mes_contrato
    )

    cuotas: list[dict] = []
    numero_cuota_actual = 1
    total_distribuido = Decimal("0")

    incremento = _INCREMENTOS_MESES.get(modalidad_pago, 1)
    numero_pagos = duracion_meses
    if modalidad_pago not in ("MENSUAL", "UNICO_PAGO"):
        numero_pagos = (duracion_meses + incremento - 1) // incremento
    if modalidad_pago == "UNICO_PAGO":
        numero_pagos = 1

    if tiene_anticipo and valor_anticipo > 0:
        valor_anticipo_redondeado = round(valor_anticipo, 0)
        porc_anticipo = (
            valor_anticipo_redondeado / valor_total * 100 if valor_total > 0 else Decimal("0")
        )
        total_distribuido += valor_anticipo_redondeado
        fecha_anticipo = calcular_fecha_pago_rango(
            anio_contrato,
            mes_contrato,
            dia_inicio_rango_pago,
            dia_fin_rango_pago,
            config_dias_laborales,
        )
        cuotas.append(
            {
                "numero_cuota": 1,
                "fecha_pago": fecha_anticipo,
                "valor_cuota": valor_anticipo_redondeado,
                "porcentaje": round(porc_anticipo, 2),
                "porcentaje_cuota": round(porc_anticipo, 2),
                "descripcion": "Anticipo",
                "es_proporcional": False,
                "dias_trabajados": None,
                "dias_mes": None,
            }
        )
        numero_cuota_actual = 2

    valor_primer_mes = Decimal("0")
    numero_cuotas_completas = numero_pagos

    if not es_mes_completo and numero_pagos > 1 and modalidad_pago == "MENSUAL":
        proporcion = Decimal(str(dias_trabajados)) / Decimal(str(dias_mes))
        valor_primer_mes = round((valor_restante / numero_pagos) * proporcion, 0)
        numero_cuotas_completas = numero_pagos - 1

    valor_cuota_completa = (
        round((valor_restante - valor_primer_mes) / numero_cuotas_completas, 0)
        if numero_cuotas_completas > 0
        else valor_restante
    )

    mes_maximo = 12
    anio_maximo = vigencia_fiscal

    for i in range(numero_pagos):
        es_primera = i == 0
        es_ultima = i == numero_pagos - 1

        if modalidad_pago == "UNICO_PAGO":
            mes_pago, anio_pago = mes_contrato, anio_contrato
        else:
            meses_adicionales = i * incremento
            mes_total = mes_contrato + meses_adicionales - 1
            anio_pago = anio_contrato + (mes_total // 12)
            mes_pago = (mes_total % 12) + 1

        if anio_pago > anio_maximo or (anio_pago == anio_maximo and mes_pago > mes_maximo):
            anio_pago, mes_pago = anio_maximo, mes_maximo

        fecha_pago = calcular_fecha_pago_rango(
            anio_pago,
            mes_pago,
            dia_inicio_rango_pago,
            dia_fin_rango_pago,
            config_dias_laborales,
        )

        es_proporcional = False
        dias_trabajados_cuota: int | None = None
        dias_mes_cuota: int | None = None

        if es_primera and not es_mes_completo and modalidad_pago == "MENSUAL":
            valor_cuota = valor_primer_mes
            es_proporcional = True
            dias_trabajados_cuota = dias_trabajados
            dias_mes_cuota = dias_mes
        elif es_ultima:
            valor_cuota = (
                valor_restante
                - total_distribuido
                + (valor_anticipo if tiene_anticipo and valor_anticipo > 0 else Decimal("0"))
            )
        else:
            valor_cuota = valor_cuota_completa

        total_distribuido += valor_cuota
        porc_cuota = valor_cuota / valor_total * 100 if valor_total > 0 else Decimal("0")
        descripcion = f"Cuota {numero_cuota_actual} de {numero_pagos}"
        if es_proporcional:
            descripcion = (
                f"Cuota {numero_cuota_actual} de {numero_pagos} "
                f"(proporcional: {dias_trabajados}/{dias_mes} días)"
            )

        cuotas.append(
            {
                "numero_cuota": numero_cuota_actual,
                "fecha_pago": fecha_pago,
                "valor_cuota": valor_cuota,
                "porcentaje": round(porc_cuota, 2),
                "porcentaje_cuota": round(porc_cuota, 2),
                "descripcion": descripcion,
                "es_proporcional": es_proporcional,
                "dias_trabajados": dias_trabajados_cuota,
                "dias_mes": dias_mes_cuota,
            }
        )
        numero_cuota_actual += 1

    suma_total = sum((c["valor_cuota"] for c in cuotas), Decimal("0"))
    diferencia = valor_total - suma_total
    if abs(diferencia) > Decimal("0.01") and cuotas:
        ultima = max(cuotas, key=lambda x: x["numero_cuota"])
        ultima["valor_cuota"] += diferencia
        if ultima["valor_cuota"] < Decimal("0.01"):
            ultima["valor_cuota"] = Decimal("0.01")
        ultima["porcentaje"] = (
            round((ultima["valor_cuota"] / valor_total * 100), 2)
            if valor_total > 0
            else Decimal("0")
        )
        ultima["porcentaje_cuota"] = ultima["porcentaje"]

    return cuotas


__all__ = [
    "DIAS_SEMANA_MAP",
    "CONFIG_DEFAULT_DIAS_LABORALES",
    "CONFIGURACIONES_HORARIO",
    "es_dia_laboral",
    "ajustar_a_dia_laboral",
    "obtener_ultimo_dia_mes",
    "calcular_fecha_pago_rango",
    "obtener_ultimos_dias_habiles_mes",
    "generar_fechas_cronograma",
    "obtener_resumen_dias_laborales",
    "crear_snapshot_configuracion",
    "calcular_dias_trabajados_mes",
    "generar_cronograma_inteligente",
]
