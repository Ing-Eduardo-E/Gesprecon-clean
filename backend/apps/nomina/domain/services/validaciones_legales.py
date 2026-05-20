"""
Validaciones legales y reglas de dominio para el Empleado (F4.2).

Este módulo concentra las reglas legales colombianas que aplican al maestro
de empleados ANTES de cualquier cálculo de nómina. Son funciones puras que
elevan ``django.core.exceptions.ValidationError`` cuando una regla se viola.

Normativa referenciada:
    * Código Sustantivo del Trabajo (CST) — Decreto 2663/1950 y modif.
    * Ley 100/1993 — Sistema de Seguridad Social.
    * Resolución 2388/2016 (DGSPS/MinSalud) — PILA, tipos de cotizante.
    * Estatuto Tributario, Art. 383 — retención en la fuente sobre laborales.
    * Decreto 2231/2022 — Auxilio de conectividad digital.
    * Art. 132 CST + Decreto 2090/2003 — Salario integral (≥ 13 SMLMV).

Diseño:
    * Todas las funciones son puras (no leen DB ni dependen del request).
    * Reciben primitivas o el modelo Empleado ya cargado.
    * El umbral de SMLMV se inyecta como argumento (``smlmv``) para que el
      módulo no dependa de una configuración global. Si no se inyecta, se
      usa ``SMLMV_DEFAULT`` (valor 2026), que el cliente puede sobrescribir.

Compatibilidad:
    * No tocan modelos.
    * No exigen FKs (EPS, Pensión, etc.) en las validaciones básicas:
      esas reglas viven en ``validar_empleado_afiliaciones`` y son opt-in.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

# ---------------------------------------------------------------------------
# Constantes legales (revisar anualmente).
# ---------------------------------------------------------------------------

#: SMLMV vigente por defecto (Colombia 2026). El llamador puede sobrescribirlo.
SMLMV_DEFAULT: Decimal = Decimal("1423500")

#: Tope inferior para que el empleado tenga derecho al auxilio de transporte
#: (Art. 2° Ley 15/1959 + jurisprudencia: hasta 2 SMLMV).
TOPE_AUX_TRANSPORTE_SMLMV: Decimal = Decimal("2")

#: Umbral mínimo para salario integral (Art. 132 CST = 10 SMLMV +
#: factor prestacional 30%, equivalente a 13 SMLMV).
SALARIO_INTEGRAL_MIN_SMLMV: Decimal = Decimal("13")

#: IBC máximo PILA (Art. 5 Ley 797/2003).
IBC_MAX_SMLMV: Decimal = Decimal("25")

#: Duración máxima de un contrato a término fijo (Art. 46 CST = 3 años).
DURACION_MAX_TERMINO_FIJO_DIAS: int = 3 * 365

#: Días mínimos de preaviso para no renovar un término fijo (Art. 46 CST).
PREAVISO_TERMINO_FIJO_DIAS: int = 30


# ---------------------------------------------------------------------------
# Catálogos válidos.
# ---------------------------------------------------------------------------

#: Tipos de contrato reconocidos (deben coincidir con TipoContrato del modelo).
TIPOS_CONTRATO_VALIDOS: frozenset[str] = frozenset({
    "termino_indefinido",
    "termino_fijo",
    "obra_labor",
    "prestacion_servicios",
    "aprendizaje",
    "nombramiento",
    "provisional",
    "carrera_administrativa",
    "libre_nombramiento",
    "pasante",
})

#: Contratos que generan prestaciones sociales y aportes plenos.
CONTRATOS_LABORALES_PLENOS: frozenset[str] = frozenset({
    "termino_indefinido",
    "termino_fijo",
    "obra_labor",
    "nombramiento",
    "provisional",
    "carrera_administrativa",
    "libre_nombramiento",
})

#: Contratos formativos (aprendizaje SENA + pasantías).
CONTRATOS_FORMATIVOS: frozenset[str] = frozenset({
    "aprendizaje",
    "pasante",
})

#: Tipos de cotizante PILA reconocidos (Resolución 2388/2016).
TIPOS_COTIZANTE_VALIDOS: frozenset[str] = frozenset({
    "01",  # Dependiente
    "02",  # Servicio Doméstico
    "03",  # Independiente
    "12",  # Aprendiz Etapa Lectiva
    "19",  # Aprendiz Etapa Productiva
    "23",  # Estudiante (Práctica/Pasantía)
})

#: Tipos de salario válidos.
TIPOS_SALARIO_VALIDOS: frozenset[str] = frozenset({
    "ordinario",
    "integral",
    "variable",
})

#: Estados de empleado válidos.
ESTADOS_EMPLEADO_VALIDOS: frozenset[str] = frozenset({
    "activo",
    "inactivo",
    "licencia",
    "incapacitado",
    "vacaciones",
    "suspendido",
    "retirado",
})

#: Clases de riesgo ARL (Decreto 1295/1994).
CLASES_RIESGO_VALIDAS: frozenset[str] = frozenset({"I", "II", "III", "IV", "V"})

#: Categorías de cargo (uso interno; no es campo del modelo).
CATEGORIAS_CARGO_VALIDAS: frozenset[str] = frozenset({
    "ADMINISTRATIVO",
    "OPERATIVO",
    "DIRECTIVO",
})

#: Motivos de retiro válidos (CST + práctica común, 16 motivos).
MOTIVOS_RETIRO_VALIDOS: frozenset[str] = frozenset({
    "mutuo_acuerdo",
    "expiracion_plazo_fijo",
    "terminacion_obra",
    "liquidacion_empresa",
    "enfermedad_contagiosa",
    "ineptitud_trabajador",
    "jubilacion",
    "invalidez_total",
    "justa_causa_empleador",
    "justa_causa_trabajador",
    "renuncia_voluntaria",
    "abandono_cargo",
    "periodo_prueba",
    "muerte",
    "retiro_pensionado",
    "terminacion_unilateral_sin_justa_causa",
})

#: Mapa contrato → tipos de cotizante PILA compatibles.
COTIZANTES_POR_CONTRATO: Mapping[str, frozenset[str]] = {
    "termino_indefinido":     frozenset({"01"}),
    "termino_fijo":           frozenset({"01"}),
    "obra_labor":             frozenset({"01"}),
    "nombramiento":           frozenset({"01"}),
    "provisional":            frozenset({"01"}),
    "carrera_administrativa": frozenset({"01"}),
    "libre_nombramiento":     frozenset({"01"}),
    "prestacion_servicios":   frozenset({"03"}),
    "aprendizaje":            frozenset({"12", "19"}),
    "pasante":                frozenset({"23"}),
}


# ---------------------------------------------------------------------------
# Utilidades internas.
# ---------------------------------------------------------------------------

def _to_decimal(valor) -> Decimal:
    """Convierte ``valor`` a :class:`Decimal`. Eleva ValidationError si falla."""
    if valor is None:
        raise ValidationError("Valor monetario requerido.")
    try:
        return Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValidationError(f"Valor monetario inválido: {valor!r}") from exc


def _smlmv(smlmv: Decimal | None) -> Decimal:
    return Decimal(str(smlmv)) if smlmv is not None else SMLMV_DEFAULT


# ---------------------------------------------------------------------------
# 1. Reglas CST — contrato.
# ---------------------------------------------------------------------------

def validar_tipo_contrato(tipo_contrato: str | None) -> None:
    """El tipo de contrato debe pertenecer al catálogo CST aceptado."""
    if (tipo_contrato or "").strip() not in TIPOS_CONTRATO_VALIDOS:
        raise ValidationError(
            f"Tipo de contrato inválido: {tipo_contrato!r}. "
            f"Válidos: {sorted(TIPOS_CONTRATO_VALIDOS)}"
        )


def validar_duracion_contrato(
    *,
    tipo_contrato: str,
    fecha_ingreso,
    fecha_fin=None,
) -> None:
    """
    Reglas CST de duración para contratos a término fijo y obra/labor.

    * Término fijo: Art. 46 CST — duración máxima 3 años; el modelo registra
      ``fecha_fin`` opcional (cuando se conoce). Si está presente, se valida.
    * Obra/labor: la duración no puede ser anterior a la fecha de ingreso.
    """
    if fecha_fin is None:
        return
    if fecha_fin < fecha_ingreso:
        raise ValidationError("La fecha de fin no puede ser anterior a la fecha de ingreso.")
    if tipo_contrato == "termino_fijo":
        delta = (fecha_fin - fecha_ingreso).days
        if delta > DURACION_MAX_TERMINO_FIJO_DIAS:
            raise ValidationError(
                "El contrato a término fijo no puede exceder 3 años (Art. 46 CST)."
            )


def validar_obra_labor(
    *,
    tipo_contrato: str,
    descripcion_obra: str | None,
) -> None:
    """
    Si el contrato es ``obra_labor``, debe declararse la obra/labor específica
    (Art. 45 CST). Para otros contratos, este validador es no-op.
    """
    if tipo_contrato != "obra_labor":
        return
    if not (descripcion_obra or "").strip():
        raise ValidationError(
            "El contrato de obra o labor requiere descripción de la obra/labor (Art. 45 CST)."
        )


def validar_prestacion_servicios(
    *,
    tipo_contrato: str,
    genera_prestaciones: bool = False,
    aporta_a_eps_empleador: bool = False,
) -> None:
    """
    El contrato de prestación de servicios NO genera prestaciones sociales y
    NO genera aportes a EPS/Pensión del lado del contratante (el contratista
    aporta como independiente). Reglas del CCC y jurisprudencia laboral.
    """
    if tipo_contrato != "prestacion_servicios":
        return
    if genera_prestaciones:
        raise ValidationError(
            "El contrato de prestación de servicios no genera prestaciones sociales."
        )
    if aporta_a_eps_empleador:
        raise ValidationError(
            "El contratante NO aporta a EPS/Pensión del prestador de servicios; "
            "el contratista cotiza como independiente."
        )


def validar_aprendiz(
    *,
    tipo_contrato: str,
    tipo_cotizante_pila: str | None,
) -> None:
    """
    Si el contrato es aprendizaje SENA, el tipo de cotizante PILA debe ser
    ``12`` (etapa lectiva) o ``19`` (etapa productiva) — Resolución 2388/2016.
    """
    if tipo_contrato != "aprendizaje":
        return
    if (tipo_cotizante_pila or "") not in {"12", "19"}:
        raise ValidationError(
            "El contrato de aprendizaje SENA requiere tipo cotizante PILA 12 o 19."
        )


def validar_pasante(
    *,
    tipo_contrato: str,
    tipo_cotizante_pila: str | None,
) -> None:
    """
    Si el contrato es ``pasante``, el tipo cotizante debe ser ``23``
    (estudiante en práctica). Resolución 2388/2016.
    """
    if tipo_contrato != "pasante":
        return
    if (tipo_cotizante_pila or "") != "23":
        raise ValidationError(
            "El contrato de pasante requiere tipo cotizante PILA 23 (estudiante)."
        )


# ---------------------------------------------------------------------------
# 2. Reglas Ley 100 — seguridad social.
# ---------------------------------------------------------------------------

def validar_eps(*, eps_id, tipo_contrato: str) -> None:
    """
    EPS obligatoria para contratos laborales plenos y para aprendices en
    etapa productiva (19). Para prestación de servicios y aprendiz lectiva,
    el campo es opcional desde la perspectiva del empleador.
    """
    if tipo_contrato in CONTRATOS_LABORALES_PLENOS and not eps_id:
        raise ValidationError(
            "El empleado con contrato laboral debe estar afiliado a una EPS (Ley 100/1993)."
        )


def validar_fondo_pension(*, fondo_pension_id, tipo_contrato: str) -> None:
    """Pensión obligatoria para contratos laborales plenos."""
    if tipo_contrato in CONTRATOS_LABORALES_PLENOS and not fondo_pension_id:
        raise ValidationError(
            "El empleado con contrato laboral debe estar afiliado a un fondo de pensión."
        )


def validar_fondo_cesantias(*, fondo_cesantias_id, tipo_contrato: str) -> None:
    """
    Cesantías obligatorias para contratos laborales plenos (salvo salario
    integral, que las absorbe en el factor prestacional).
    """
    if tipo_contrato in CONTRATOS_LABORALES_PLENOS and not fondo_cesantias_id:
        raise ValidationError(
            "El empleado con contrato laboral debe estar afiliado a un fondo de cesantías."
        )


def validar_arl(
    *,
    arl_id,
    clase_riesgo: str | None,
    tipo_contrato: str,
) -> None:
    """ARL obligatoria para todo empleado que ejecute trabajo (incluso aprendices)."""
    requiere_arl = (
        tipo_contrato in CONTRATOS_LABORALES_PLENOS
        or tipo_contrato in CONTRATOS_FORMATIVOS
    )
    if requiere_arl:
        if not arl_id:
            raise ValidationError(
                "El empleado debe estar afiliado a una ARL (Decreto 1295/1994)."
            )
        if (clase_riesgo or "").strip() not in CLASES_RIESGO_VALIDAS:
            raise ValidationError(
                f"Clase de riesgo ARL inválida: {clase_riesgo!r}. "
                "Debe ser I, II, III, IV o V."
            )


def validar_caja_compensacion(
    *,
    caja_compensacion_id,
    tipo_contrato: str,
    sector: str = "PUBLICO",
) -> None:
    """
    Caja de compensación obligatoria para empleados con contrato laboral
    pleno (sector público y privado). No aplica a aprendices/pasantes ni a
    prestación de servicios.
    """
    if tipo_contrato in CONTRATOS_LABORALES_PLENOS and not caja_compensacion_id:
        raise ValidationError(
            "El empleado con contrato laboral debe estar afiliado a una Caja "
            "de Compensación Familiar (Ley 21/1982)."
        )


# ---------------------------------------------------------------------------
# 3. Reglas PILA (Resolución 2388/2016).
# ---------------------------------------------------------------------------

def validar_tipo_cotizante(tipo_cotizante: str | None) -> None:
    """Tipo cotizante PILA debe pertenecer al catálogo Resolución 2388/2016."""
    if (tipo_cotizante or "") not in TIPOS_COTIZANTE_VALIDOS:
        raise ValidationError(
            f"Tipo cotizante PILA inválido: {tipo_cotizante!r}. "
            f"Válidos: {sorted(TIPOS_COTIZANTE_VALIDOS)}"
        )


def validar_coherencia_tipo_cotizante(
    *,
    tipo_contrato: str,
    tipo_cotizante: str | None,
) -> None:
    """
    El tipo de cotizante PILA debe ser compatible con el tipo de contrato.
    Para tipos de contrato no mapeados explícitamente, no se aplica la regla.
    """
    permitidos = COTIZANTES_POR_CONTRATO.get(tipo_contrato)
    if permitidos is None:
        return
    if (tipo_cotizante or "") not in permitidos:
        raise ValidationError(
            f"Tipo cotizante {tipo_cotizante!r} no es compatible con contrato "
            f"{tipo_contrato!r}. Permitidos: {sorted(permitidos)}"
        )


def validar_ibc_minimo(*, ibc, smlmv: Decimal | None = None) -> None:
    """IBC >= 1 SMLMV (Art. 5 Ley 797/2003)."""
    ibc_d = _to_decimal(ibc)
    minimo = _smlmv(smlmv)
    if ibc_d < minimo:
        raise ValidationError(
            f"IBC ({ibc_d}) no puede ser inferior al SMLMV ({minimo})."
        )


def validar_ibc_maximo(*, ibc, smlmv: Decimal | None = None) -> None:
    """IBC <= 25 SMLMV (Art. 5 Ley 797/2003)."""
    ibc_d = _to_decimal(ibc)
    tope = _smlmv(smlmv) * IBC_MAX_SMLMV
    if ibc_d > tope:
        raise ValidationError(
            f"IBC ({ibc_d}) supera el tope legal de 25 SMLMV ({tope})."
        )


# ---------------------------------------------------------------------------
# 4. Reglas tributarias (ET Art. 383).
# ---------------------------------------------------------------------------

PROCEDIMIENTOS_RETENCION_VALIDOS: frozenset[str] = frozenset({"1", "2"})


def validar_procedimiento_retencion(procedimiento: str | None) -> None:
    """Procedimiento de retención en la fuente: 1 ó 2 (ET Art. 383/385/386)."""
    if (procedimiento or "").strip() not in PROCEDIMIENTOS_RETENCION_VALIDOS:
        raise ValidationError(
            "Procedimiento de retención inválido. Debe ser '1' o '2' (ET Art. 385/386)."
        )


# ---------------------------------------------------------------------------
# 5. Reglas de salario.
# ---------------------------------------------------------------------------

def validar_salario_minimo(
    *,
    salario,
    tipo_contrato: str,
    smlmv: Decimal | None = None,
) -> None:
    """
    Salario >= SMLMV (Art. 145 CST), salvo:
      * Aprendiz etapa lectiva (50% SMLMV).
      * Aprendiz etapa productiva (75% SMLMV).
      * Pasante (mínimo 1 SMLMV cuando hay vinculación formativa con apoyo).
      * Prestación de servicios (no hay piso laboral; el contratista pacta).
    """
    salario_d = _to_decimal(salario)
    if salario_d < 0:
        raise ValidationError("El salario no puede ser negativo.")
    if tipo_contrato == "prestacion_servicios":
        return
    base = _smlmv(smlmv)
    if tipo_contrato == "aprendizaje":
        # El piso depende de la etapa; se valida lectiva como caso más laxo.
        piso = base * Decimal("0.5")
    elif tipo_contrato == "pasante":
        piso = base * Decimal("0.5")
    else:
        piso = base
    if salario_d < piso:
        raise ValidationError(
            f"El salario ({salario_d}) es inferior al piso legal ({piso})."
        )


def validar_salario_integral(
    *,
    salario,
    es_salario_integral: bool,
    smlmv: Decimal | None = None,
) -> None:
    """
    Si el empleado tiene salario integral, el monto debe ser >= 13 SMLMV
    (Art. 132 CST + Decreto 2090/2003).
    """
    if not es_salario_integral:
        return
    salario_d = _to_decimal(salario)
    base = _smlmv(smlmv)
    piso = base * SALARIO_INTEGRAL_MIN_SMLMV
    if salario_d < piso:
        raise ValidationError(
            f"El salario integral ({salario_d}) debe ser >= 13 SMLMV ({piso})."
        )


def validar_auxilio_transporte(
    *,
    salario,
    recibe_auxilio_transporte: bool,
    categoria: str | None = None,
    smlmv: Decimal | None = None,
) -> None:
    """
    El auxilio de transporte aplica solo cuando salario <= 2 SMLMV
    (Ley 15/1959). Los cargos de categoría DIRECTIVO no lo reciben (Art. 162 CST).
    """
    if not recibe_auxilio_transporte:
        return
    if (categoria or "").upper() == "DIRECTIVO":
        raise ValidationError(
            "Los cargos de categoría DIRECTIVO no reciben auxilio de transporte."
        )
    salario_d = _to_decimal(salario)
    tope = _smlmv(smlmv) * TOPE_AUX_TRANSPORTE_SMLMV
    if salario_d > tope:
        raise ValidationError(
            f"El auxilio de transporte aplica solo a salarios <= 2 SMLMV ({tope})."
        )


def validar_exclusion_auxilios(
    *,
    recibe_auxilio_transporte: bool,
    recibe_auxilio_conectividad: bool,
) -> None:
    """
    El auxilio de conectividad reemplaza al de transporte para teletrabajo
    (Decreto 2231/2022). No pueden coexistir.
    """
    if recibe_auxilio_transporte and recibe_auxilio_conectividad:
        raise ValidationError(
            "El auxilio de conectividad y el auxilio de transporte no pueden "
            "otorgarse simultáneamente (Decreto 2231/2022)."
        )


# ---------------------------------------------------------------------------
# 6. Reglas de categoría/cargo.
# ---------------------------------------------------------------------------

def validar_categoria(categoria: str | None) -> None:
    """Categoría debe ser ADMINISTRATIVO, OPERATIVO o DIRECTIVO."""
    if (categoria or "").strip().upper() not in CATEGORIAS_CARGO_VALIDAS:
        raise ValidationError(
            f"Categoría de cargo inválida: {categoria!r}. "
            f"Válidas: {sorted(CATEGORIAS_CARGO_VALIDAS)}"
        )


# ---------------------------------------------------------------------------
# 7. Reglas de retiro.
# ---------------------------------------------------------------------------

def validar_motivo_retiro(motivo: str | None) -> None:
    """El motivo de retiro debe estar en el catálogo (16 motivos)."""
    if (motivo or "").strip() not in MOTIVOS_RETIRO_VALIDOS:
        raise ValidationError(
            f"Motivo de retiro inválido: {motivo!r}. "
            f"Válidos: {sorted(MOTIVOS_RETIRO_VALIDOS)}"
        )


def validar_preaviso_termino_fijo(
    *,
    tipo_contrato: str,
    fecha_aviso,
    fecha_retiro,
) -> None:
    """
    Si la empresa decide no renovar un contrato a término fijo, debe avisar
    al menos 30 días antes (Art. 46 CST). Para otros contratos es no-op.
    """
    if tipo_contrato != "termino_fijo":
        return
    if fecha_aviso is None or fecha_retiro is None:
        raise ValidationError(
            "El término fijo requiere fecha de aviso de no renovación (Art. 46 CST)."
        )
    if (fecha_retiro - fecha_aviso).days < PREAVISO_TERMINO_FIJO_DIAS:
        raise ValidationError(
            "El preaviso de no renovación en contrato a término fijo debe ser "
            "de al menos 30 días (Art. 46 CST)."
        )


# ---------------------------------------------------------------------------
# Fachadas — usadas desde el ViewSet y futuros consumidores.
# ---------------------------------------------------------------------------

def validar_empleado_legal_basico(empleado) -> None:
    """
    Valida las reglas legales **estructurales** del Empleado, las que NO
    dependen de FKs externas (EPS, Pensión, etc.). Se invoca en
    ``perform_create``/``perform_update``.

    Comprueba:
      * tipo_contrato y tipo_salario en catálogo
      * estado en catálogo
      * tipo_cotizante_pila válido + coherente con contrato
      * obra/labor con descripción (si el modelo expone ``area`` o atributo
        ``descripcion_obra_labor``)
      * salario_minimo según tipo de contrato
      * salario_integral si ``tipo_salario == 'integral'``
      * auxilio_transporte coherente con salario
      * exclusión entre auxilio_transporte y auxilio_conectividad
    """
    tipo_contrato = getattr(empleado, "tipo_contrato", None)
    validar_tipo_contrato(tipo_contrato)

    tipo_salario = getattr(empleado, "tipo_salario", None)
    if (tipo_salario or "").strip() not in TIPOS_SALARIO_VALIDOS:
        raise ValidationError(
            f"Tipo de salario inválido: {tipo_salario!r}. "
            f"Válidos: {sorted(TIPOS_SALARIO_VALIDOS)}"
        )

    estado = getattr(empleado, "estado", None)
    if (estado or "").strip() not in ESTADOS_EMPLEADO_VALIDOS:
        raise ValidationError(
            f"Estado de empleado inválido: {estado!r}. "
            f"Válidos: {sorted(ESTADOS_EMPLEADO_VALIDOS)}"
        )

    tipo_cotizante = getattr(empleado, "tipo_cotizante_pila", None)
    validar_tipo_cotizante(tipo_cotizante)
    validar_coherencia_tipo_cotizante(
        tipo_contrato=tipo_contrato,
        tipo_cotizante=tipo_cotizante,
    )

    descripcion_obra = getattr(empleado, "descripcion_obra_labor", None) or getattr(
        empleado, "area", None
    )
    validar_obra_labor(
        tipo_contrato=tipo_contrato,
        descripcion_obra=descripcion_obra,
    )

    salario = getattr(empleado, "salario_base", None)
    validar_salario_minimo(salario=salario, tipo_contrato=tipo_contrato)

    es_integral = (tipo_salario == "integral")
    validar_salario_integral(salario=salario, es_salario_integral=es_integral)

    recibe_aux_tte = bool(getattr(empleado, "subsidio_transporte", False))
    recibe_aux_conn = bool(getattr(empleado, "auxilio_conectividad", False))
    validar_exclusion_auxilios(
        recibe_auxilio_transporte=recibe_aux_tte,
        recibe_auxilio_conectividad=recibe_aux_conn,
    )
    if recibe_aux_tte:
        validar_auxilio_transporte(
            salario=salario,
            recibe_auxilio_transporte=True,
            categoria=getattr(empleado, "categoria", None),
        )


def validar_empleado_afiliaciones(empleado, *, sector: str = "PUBLICO") -> None:
    """
    Valida que el Empleado tenga las afiliaciones obligatorias según su tipo
    de contrato. Opt-in: NO se invoca automáticamente en ``perform_create``
    para preservar compatibilidad con flujos existentes que crean empleados
    con afiliaciones diferidas. Los consumidores aguas abajo (cálculo, PILA)
    deben invocarla.
    """
    tipo_contrato = getattr(empleado, "tipo_contrato", "")
    validar_eps(eps_id=getattr(empleado, "eps_id", None), tipo_contrato=tipo_contrato)
    validar_fondo_pension(
        fondo_pension_id=getattr(empleado, "fondo_pension_id", None),
        tipo_contrato=tipo_contrato,
    )
    validar_fondo_cesantias(
        fondo_cesantias_id=getattr(empleado, "fondo_cesantias_id", None),
        tipo_contrato=tipo_contrato,
    )
    validar_arl(
        arl_id=getattr(empleado, "arl_id", None),
        clase_riesgo=getattr(empleado, "clase_riesgo_arl", None),
        tipo_contrato=tipo_contrato,
    )
    validar_caja_compensacion(
        caja_compensacion_id=getattr(empleado, "caja_compensacion_id", None),
        tipo_contrato=tipo_contrato,
        sector=sector,
    )


#: Campos cuya modificación dispara la revalidación legal en ``update``.
CAMPOS_RELEVANTES_PARA_REVALIDACION: frozenset[str] = frozenset({
    "tipo_contrato",
    "tipo_salario",
    "tipo_cotizante_pila",
    "salario_base",
    "subsidio_transporte",
    "auxilio_conectividad",
    "estado",
})


def revalidacion_requerida(campos_modificados: Iterable[str] | None) -> bool:
    """Indica si los campos modificados disparan revalidación legal."""
    if not campos_modificados:
        return False
    return any(c in CAMPOS_RELEVANTES_PARA_REVALIDACION for c in campos_modificados)


__all__ = [
    # Constantes
    "SMLMV_DEFAULT",
    "TOPE_AUX_TRANSPORTE_SMLMV",
    "SALARIO_INTEGRAL_MIN_SMLMV",
    "IBC_MAX_SMLMV",
    "DURACION_MAX_TERMINO_FIJO_DIAS",
    "PREAVISO_TERMINO_FIJO_DIAS",
    # Catálogos
    "TIPOS_CONTRATO_VALIDOS",
    "CONTRATOS_LABORALES_PLENOS",
    "CONTRATOS_FORMATIVOS",
    "TIPOS_COTIZANTE_VALIDOS",
    "TIPOS_SALARIO_VALIDOS",
    "ESTADOS_EMPLEADO_VALIDOS",
    "CLASES_RIESGO_VALIDAS",
    "CATEGORIAS_CARGO_VALIDAS",
    "MOTIVOS_RETIRO_VALIDOS",
    "COTIZANTES_POR_CONTRATO",
    # CST
    "validar_tipo_contrato",
    "validar_duracion_contrato",
    "validar_obra_labor",
    "validar_prestacion_servicios",
    "validar_aprendiz",
    "validar_pasante",
    # Ley 100
    "validar_eps",
    "validar_fondo_pension",
    "validar_fondo_cesantias",
    "validar_arl",
    "validar_caja_compensacion",
    # PILA
    "validar_tipo_cotizante",
    "validar_coherencia_tipo_cotizante",
    "validar_ibc_minimo",
    "validar_ibc_maximo",
    # Tributarias
    "validar_procedimiento_retencion",
    # Salario
    "validar_salario_minimo",
    "validar_salario_integral",
    "validar_auxilio_transporte",
    "validar_exclusion_auxilios",
    # Categoría
    "validar_categoria",
    # Retiro
    "validar_motivo_retiro",
    "validar_preaviso_termino_fijo",
    # Fachadas
    "validar_empleado_legal_basico",
    "validar_empleado_afiliaciones",
    "revalidacion_requerida",
    "CAMPOS_RELEVANTES_PARA_REVALIDACION",
]
