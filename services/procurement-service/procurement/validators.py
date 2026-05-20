"""Validadores de negocio Ley 80/1993, Ley 1150/2007 y Decreto 1082/2015.

Reglas puras (sin acceso a BD ni HTTP) — se invocan desde use cases y views.
Lanzan ``rest_framework.exceptions.ValidationError`` para respuesta 400 directa.

Umbrales en SMMLV se calculan contra el valor del SMMLV vigente configurado en
``settings.SMMLV_VALOR`` (por defecto 2026 = 1.423.500 COP).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterable

from django.conf import settings
from rest_framework.exceptions import ValidationError


# ──────────────────────────────────────────────────────────────────────
# Constantes normativas
# ──────────────────────────────────────────────────────────────────────

# Ley 1150/2007 + Decreto 1082/2015 — umbrales de menor/mínima cuantía
# según el "presupuesto anual" de la entidad (en SMMLV).
UMBRALES_MENOR_CUANTIA_SMMLV: dict[str, Decimal] = {
    # Categoría → tope menor cuantía
    "ENTIDAD_GRANDE": Decimal("1000"),  # > 1.200.000 SMMLV
    "ENTIDAD_MEDIANA": Decimal("850"),
    "ENTIDAD_PEQUENA": Decimal("450"),
    "ENTIDAD_MINIMA": Decimal("280"),
}

# Mínima cuantía = 10% de menor cuantía (Decreto 1082/2015 art. 2.2.1.2.1.5.1)
PORCENTAJE_MINIMA_CUANTIA = Decimal("0.10")

# Ley 80/1993 art. 5 — modalidades válidas
MODALIDADES_VALIDAS: frozenset[str] = frozenset({
    "LICITACION_PUBLICA",
    "SELECCION_ABREVIADA",
    "CONCURSO_MERITOS",
    "CONTRATACION_DIRECTA",
    "MINIMA_CUANTIA",
    "ACUERDO_MARCO_PRECIOS",
    "REGIMEN_ESPECIAL",
    "ESAL",
})

# Causales de contratación directa (Ley 1150/2007 art. 2 num. 4)
CAUSALES_CONTRATACION_DIRECTA: frozenset[str] = frozenset({
    "URGENCIA_MANIFIESTA",
    "EMPRESTITOS",
    "ACTOS_COMPLEJOS",
    "ENCARGOS_FIDUCIARIOS",
    "ARRENDAMIENTO_INMUEBLES",
    "CIENCIA_TECNOLOGIA",
    "DEFENSA_SEGURIDAD",
    "INEXISTENCIA_PLURALIDAD",
    "PROFESIONALES_APOYO",
    "BIEN_INMUEBLE",
})

# Régimen contractual aplicable (Ley 80/1993 art. 32 + leyes especiales)
REGIMENES_VALIDOS: frozenset[str] = frozenset({
    "LEY_80_1993",
    "LEY_1150_2007",
    "REGIMEN_PRIVADO",       # ESE, EICE en competencia, universidades
    "REGIMEN_ESPECIAL",      # SGR, ciencia y tecnología
    "REGIMEN_EXCEPCIONAL",
})

# Tipologías de contrato (Ley 80/1993 art. 32)
TIPOS_CONTRATO_VALIDOS: frozenset[str] = frozenset({
    "OBRA",
    "CONSULTORIA",
    "PRESTACION_SERVICIOS",
    "SUMINISTRO",
    "CONCESION",
    "ENCARGO_FIDUCIARIO",
    "COMPRAVENTA",
    "ARRENDAMIENTO",
    "INTERVENTORIA",
    "INNOMINADO",
})

# Decreto 1082/2015 — garantías obligatorias por tipo de contrato
GARANTIAS_OBLIGATORIAS_POR_TIPO: dict[str, frozenset[str]] = {
    "OBRA": frozenset({"CUMPLIMIENTO", "ESTABILIDAD_OBRA", "SALARIOS", "RESP_CIVIL"}),
    "CONSULTORIA": frozenset({"CUMPLIMIENTO", "CALIDAD", "SALARIOS"}),
    "PRESTACION_SERVICIOS": frozenset({"CUMPLIMIENTO"}),
    "SUMINISTRO": frozenset({"CUMPLIMIENTO", "CALIDAD"}),
    "CONCESION": frozenset({"CUMPLIMIENTO", "RESP_CIVIL", "SALARIOS"}),
    "INTERVENTORIA": frozenset({"CUMPLIMIENTO", "CALIDAD", "RESP_CIVIL"}),
}

# Decreto 1082/2015 art. 2.2.1.2.3.1.7 — porcentajes mínimos de garantía
PORCENTAJE_MINIMO_GARANTIA: dict[str, Decimal] = {
    "CUMPLIMIENTO": Decimal("0.10"),
    "CALIDAD": Decimal("0.10"),
    "SALARIOS": Decimal("0.05"),
    "SERIEDAD_OFERTA": Decimal("0.10"),
    "RESP_CIVIL": Decimal("200"),  # 200 SMMLV (caso especial)
    "ANTICIPO": Decimal("1.00"),
    "ESTABILIDAD_OBRA": Decimal("0.10"),
}

# Decreto 1082/2015 art. 2.2.1.1.2.1.1 — 20 secciones canónicas estudio previo
SECCIONES_ESTUDIO_PREVIO_CANONICAS: tuple[str, ...] = (
    "descripcion_necesidad",
    "objeto",
    "modalidad_seleccion",
    "valor_estimado",
    "justificacion_valor",
    "plazo_ejecucion",
    "lugar_ejecucion",
    "analisis_riesgos",
    "garantias",
    "obligaciones_contratista",
    "obligaciones_contratante",
    "perfil_contratista",
    "criterios_evaluacion",
    "supervision",
    "forma_pago",
    "indicadores_ejecucion",
    "anexos_tecnicos",
    "regimen_aplicable",
    "marco_normativo",
    "consideraciones_ambientales",
)


def _smmlv() -> Decimal:
    """Lee SMMLV vigente desde settings. Default: 1.423.500 (2026)."""
    raw = getattr(settings, "SMMLV_VALOR", "1423500")
    return Decimal(str(raw))


# ──────────────────────────────────────────────────────────────────────
# Validadores
# ──────────────────────────────────────────────────────────────────────

def validar_modalidad(modalidad: str) -> None:
    """Ley 80/1993 art. 5 + Ley 1150/2007 art. 2 — modalidad debe existir."""
    if modalidad not in MODALIDADES_VALIDAS:
        raise ValidationError({
            "modalidad": (
                f"Modalidad inválida: {modalidad!r}. "
                f"Permitidas: {sorted(MODALIDADES_VALIDAS)}"
            ),
        })


def validar_modalidad_por_cuantia(
    *,
    modalidad: str,
    valor_estimado: Decimal,
    categoria_entidad: str = "ENTIDAD_GRANDE",
) -> None:
    """Ley 1150/2007 art. 2 — modalidad coherente con cuantía.

    Mapeo simplificado (la entidad determina su categoría por presupuesto anual).
    """
    validar_modalidad(modalidad)
    if categoria_entidad not in UMBRALES_MENOR_CUANTIA_SMMLV:
        raise ValidationError({
            "categoria_entidad": f"Categoría desconocida: {categoria_entidad}",
        })

    smmlv = _smmlv()
    menor_cuantia_cop = UMBRALES_MENOR_CUANTIA_SMMLV[categoria_entidad] * smmlv
    minima_cuantia_cop = menor_cuantia_cop * PORCENTAJE_MINIMA_CUANTIA
    valor = Decimal(str(valor_estimado))

    if modalidad == "MINIMA_CUANTIA" and valor > minima_cuantia_cop:
        raise ValidationError({
            "modalidad": (
                f"Valor {valor} supera tope de mínima cuantía "
                f"({minima_cuantia_cop} COP)."
            ),
        })
    if modalidad == "LICITACION_PUBLICA" and valor < menor_cuantia_cop:
        raise ValidationError({
            "modalidad": (
                f"Valor {valor} no alcanza umbral de licitación pública "
                f"({menor_cuantia_cop} COP); considere selección abreviada."
            ),
        })


def validar_regimen(regimen: str) -> None:
    """Verifica que el régimen contractual sea uno reconocido."""
    if regimen not in REGIMENES_VALIDOS:
        raise ValidationError({
            "regimen": (
                f"Régimen inválido: {regimen!r}. "
                f"Permitidos: {sorted(REGIMENES_VALIDOS)}"
            ),
        })


def validar_tipo_contrato(tipo: str) -> None:
    """Ley 80/1993 art. 32 — tipo de contrato debe ser uno reconocido."""
    if tipo not in TIPOS_CONTRATO_VALIDOS:
        raise ValidationError({
            "tipo_contrato": (
                f"Tipo inválido: {tipo!r}. Permitidos: "
                f"{sorted(TIPOS_CONTRATO_VALIDOS)}"
            ),
        })


def validar_secciones_estudio_previo(
    secciones: dict[str, str],
    *,
    requeridas_minimo: int = 12,
) -> None:
    """Decreto 1082/2015 — al menos N secciones canónicas con contenido."""
    if not isinstance(secciones, dict):
        raise ValidationError({"secciones": "Debe ser un objeto (dict)."})

    no_canonicas = set(secciones.keys()) - set(SECCIONES_ESTUDIO_PREVIO_CANONICAS)
    if no_canonicas:
        raise ValidationError({
            "secciones": (
                f"Secciones no canónicas: {sorted(no_canonicas)}. "
                f"Permitidas: {list(SECCIONES_ESTUDIO_PREVIO_CANONICAS)}"
            ),
        })

    completas = sum(1 for v in secciones.values() if isinstance(v, str) and v.strip())
    if completas < requeridas_minimo:
        raise ValidationError({
            "secciones": (
                f"Se requieren al menos {requeridas_minimo} secciones con "
                f"contenido; recibidas: {completas}."
            ),
        })


def validar_garantias_obligatorias(
    *,
    tipo_contrato: str,
    tipos_garantia_presentes: Iterable[str],
) -> None:
    """Decreto 1082/2015 — verifica garantías mínimas por tipología."""
    validar_tipo_contrato(tipo_contrato)
    obligatorias = GARANTIAS_OBLIGATORIAS_POR_TIPO.get(tipo_contrato, frozenset())
    presentes = set(tipos_garantia_presentes)
    faltantes = obligatorias - presentes
    if faltantes:
        raise ValidationError({
            "garantias": (
                f"Faltan garantías obligatorias para {tipo_contrato}: "
                f"{sorted(faltantes)}"
            ),
        })


def validar_porcentaje_garantia(
    *,
    tipo_garantia: str,
    valor_asegurado: Decimal,
    valor_contrato: Decimal,
) -> None:
    """Valida que ``valor_asegurado`` cumpla el porcentaje mínimo del contrato."""
    pct = PORCENTAJE_MINIMO_GARANTIA.get(tipo_garantia)
    if pct is None:
        # tipos sin regla específica → solo se valida que sea positiva
        if Decimal(str(valor_asegurado)) <= 0:
            raise ValidationError({"valor_asegurado": "Debe ser mayor a cero."})
        return

    valor_asegurado = Decimal(str(valor_asegurado))
    valor_contrato = Decimal(str(valor_contrato))

    if tipo_garantia == "RESP_CIVIL":
        # RESP_CIVIL: tope mínimo absoluto en SMMLV
        minimo = pct * _smmlv()
        if valor_asegurado < minimo:
            raise ValidationError({
                "valor_asegurado": (
                    f"Responsabilidad civil mínima: {minimo} COP "
                    f"({pct} SMMLV); recibido: {valor_asegurado}."
                ),
            })
        return

    minimo = (valor_contrato * pct).quantize(Decimal("0.01"))
    if valor_asegurado < minimo:
        raise ValidationError({
            "valor_asegurado": (
                f"Mínimo {pct * 100}% del contrato = {minimo} COP; "
                f"recibido: {valor_asegurado}."
            ),
        })


def validar_modificacion_contrato(
    *,
    tipo: str,
    valor_modificacion: Decimal,
    valor_contrato_original: Decimal,
    dias_modificacion: int = 0,
) -> None:
    """Ley 80/1993 art. 40 par. — adiciones ≤ 50% del valor original.

    También valida que prórrogas no sean negativas y otrosíes no muevan plata.
    """
    valor_mod = Decimal(str(valor_modificacion))
    valor_orig = Decimal(str(valor_contrato_original))

    if tipo == "ADICION":
        if valor_mod <= 0:
            raise ValidationError({
                "valor": "Adición debe ser mayor a cero.",
            })
        tope = valor_orig / Decimal("2")
        if valor_mod > tope:
            raise ValidationError({
                "valor": (
                    f"Adición {valor_mod} supera 50% del contrato "
                    f"({tope}) — Ley 80/1993 art. 40 par."
                ),
            })

    elif tipo == "PRORROGA":
        if dias_modificacion <= 0:
            raise ValidationError({
                "dias": "Prórroga debe tener días positivos.",
            })
        if valor_mod != 0:
            raise ValidationError({
                "valor": "Prórroga no modifica el valor del contrato.",
            })

    elif tipo == "REDUCCION":
        if valor_mod >= 0:
            raise ValidationError({
                "valor": "Reducción debe ser negativa.",
            })
        if abs(valor_mod) > valor_orig:
            raise ValidationError({
                "valor": "Reducción no puede exceder el valor del contrato.",
            })

    elif tipo == "OTROSI":
        # Otrosíes solo modifican condiciones; no movimientos económicos directos.
        if valor_mod != 0 or dias_modificacion < 0:
            raise ValidationError({
                "tipo": "Otrosí no modifica valor ni puede restar plazo.",
            })


def validar_liquidacion(*, estado_contrato: str) -> None:
    """Solo contratos terminados o en ejecución pueden liquidarse."""
    if estado_contrato not in ("TERMINADO", "EN_EJECUCION"):
        raise ValidationError({
            "contrato": (
                f"Solo contratos TERMINADO o EN_EJECUCION pueden liquidarse; "
                f"estado actual: {estado_contrato}."
            ),
        })
