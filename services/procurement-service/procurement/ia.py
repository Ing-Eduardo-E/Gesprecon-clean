"""Servicios IA con cadena de fallback Gemini → Groq → Mistral → stub.

Cada proveedor se invoca con ``httpx`` y un timeout duro (``IA_TIMEOUT_SECONDS``,
por defecto 5s). Si la API key no está, si la petición falla o si se acaba el
timeout, se pasa al siguiente proveedor; si todos fallan, se devuelve un stub
determinista garantizando que el caller siempre obtenga una respuesta válida.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Callable, Iterable

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# Tipos
# ──────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class SugerenciaIA:
    objeto: str
    obligaciones: list[str]
    provider: str


class IAUnavailable(Exception):
    """Indica que ningún proveedor IA pudo responder."""


# ──────────────────────────────────────────────────────────────────────
# Proveedores
# ──────────────────────────────────────────────────────────────────────

def _call_gemini(prompt: str, timeout: float) -> str:
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise IAUnavailable("GEMINI_API_KEY ausente")
    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        "models/gemini-1.5-flash:generateContent"
    )
    r = httpx.post(
        url,
        params={"key": key},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=timeout,
    )
    r.raise_for_status()
    data = r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _call_groq(prompt: str, timeout: float) -> str:
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        raise IAUnavailable("GROQ_API_KEY ausente")
    r = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=timeout,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _call_mistral(prompt: str, timeout: float) -> str:
    key = os.getenv("MISTRAL_API_KEY", "")
    if not key:
        raise IAUnavailable("MISTRAL_API_KEY ausente")
    r = httpx.post(
        "https://api.mistral.ai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "mistral-small-latest",
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=timeout,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


PROVIDERS: dict[str, Callable[[str, float], str]] = {
    "gemini": _call_gemini,
    "groq": _call_groq,
    "mistral": _call_mistral,
}


def call_cadena(prompt: str, providers: list[str], timeout: float) -> tuple[str, str]:
    """Recorre la cadena hasta el primer éxito. Devuelve ``(texto, provider)``.

    Levanta :class:`IAUnavailable` si todos los proveedores fallan o si la
    lista solo contiene ``stub``.
    """
    last_exc: Exception | None = None
    for name in providers:
        if name == "stub":
            continue
        fn = PROVIDERS.get(name)
        if fn is None:
            logger.warning("Proveedor IA desconocido: %s", name)
            continue
        try:
            return fn(prompt, timeout), name
        except (IAUnavailable, httpx.HTTPError, KeyError, ValueError) as exc:
            logger.warning("Proveedor IA %s falló: %s", name, exc)
            last_exc = exc
    raise IAUnavailable(str(last_exc) if last_exc else "Sin proveedores activos")


# ──────────────────────────────────────────────────────────────────────
# Parsing tolerante
# ──────────────────────────────────────────────────────────────────────

def _extract_json(text: str) -> dict[str, Any]:
    """Busca el primer bloque ``{...}`` y lo decodifica. Devuelve ``{}`` si no."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {}
    try:
        result = json.loads(match.group(0))
        return result if isinstance(result, dict) else {}
    except json.JSONDecodeError:
        return {}


def _parse_objeto(
    text: str,
    provider: str,
    *,
    descripcion: str,
    modalidad: str,
) -> SugerenciaIA:
    data = _extract_json(text)
    objeto = str(data.get("objeto") or text.strip()[:400] or
                  f"Contratar bajo {modalidad}: {descripcion}")
    obligaciones_raw = data.get("obligaciones")
    if isinstance(obligaciones_raw, list) and obligaciones_raw:
        obligaciones = [str(o) for o in obligaciones_raw]
    else:
        obligaciones = ["Cumplir el objeto contractual en términos y plazos pactados."]
    return SugerenciaIA(objeto=objeto, obligaciones=obligaciones, provider=provider)


# ──────────────────────────────────────────────────────────────────────
# Stubs (fallback determinista)
# ──────────────────────────────────────────────────────────────────────

def _stub_objeto_obligaciones(descripcion: str, modalidad: str) -> SugerenciaIA:
    return SugerenciaIA(
        objeto=(
            f"Contratar bajo modalidad {modalidad} los servicios/bienes "
            f"descritos así: {descripcion.strip()}."
        ),
        obligaciones=[
            "Cumplir con el objeto contractual en los términos y plazos pactados.",
            "Presentar informes mensuales de actividades al supervisor designado.",
            "Constituir y mantener vigentes las garantías exigidas.",
            "Suministrar la información solicitada por entes de control.",
        ],
        provider="stub",
    )


def _stub_criterios() -> list[str]:
    return [
        "Experiencia general mínima acreditada (5 años en el objeto)",
        "Capacidad financiera: índice de liquidez ≥ 1.5 y endeudamiento ≤ 0.7",
        "Capacidad técnica: equipo profesional con títulos y matrículas",
        "Cumplimiento de obligaciones parafiscales y de seguridad social",
        "Propuesta económica dentro del presupuesto oficial",
    ]


def _stub_riesgos() -> list[dict[str, str]]:
    return [
        {
            "riesgo": "Demora en la entrega de productos/servicios",
            "probabilidad": "MEDIA",
            "impacto": "ALTO",
            "mitigacion": "Cronograma con hitos quincenales y multas progresivas",
        },
        {
            "riesgo": "Variación de precios de insumos",
            "probabilidad": "ALTA",
            "impacto": "MEDIO",
            "mitigacion": "Cláusula de revisión de precios y reajustes IPC",
        },
        {
            "riesgo": "Incumplimiento de garantías exigidas",
            "probabilidad": "BAJA",
            "impacto": "ALTO",
            "mitigacion": "Verificación mensual de vigencia de pólizas",
        },
    ]


# ──────────────────────────────────────────────────────────────────────
# Servicios de dominio
# ──────────────────────────────────────────────────────────────────────

class IAObjectObligacionesService:
    """Sugiere objeto, obligaciones, criterios de evaluación y riesgos."""

    def __init__(
        self,
        providers: Iterable[str] | None = None,
        timeout: float | None = None,
    ):
        self.providers = list(providers or settings.IA_PROVIDERS)
        self.timeout = (
            timeout if timeout is not None else settings.IA_TIMEOUT_SECONDS
        )

    def sugerir(
        self,
        *,
        descripcion: str,
        modalidad: str,
        valor: str = "",
    ) -> SugerenciaIA:
        prompt = (
            "Redacta el OBJETO CONTRACTUAL y 4 OBLIGACIONES DEL CONTRATISTA "
            f"para un contrato Ley 80/1993 modalidad {modalidad}. "
            f"Descripción: {descripcion}. Valor estimado: {valor or 'N/D'}. "
            "Devuelve un JSON con keys 'objeto' (string) y 'obligaciones' (array)."
        )
        try:
            text, provider = call_cadena(prompt, self.providers, self.timeout)
            return _parse_objeto(
                text, provider, descripcion=descripcion, modalidad=modalidad,
            )
        except IAUnavailable:
            return _stub_objeto_obligaciones(descripcion, modalidad)

    def sugerir_criterios(
        self, *, descripcion: str, modalidad: str,
    ) -> list[str]:
        prompt = (
            "Sugiere 5 criterios de evaluación para un proceso de contratación "
            f"modalidad {modalidad}. Descripción: {descripcion}. "
            "Devuelve un JSON {\"criterios\": [...]}."
        )
        try:
            text, _ = call_cadena(prompt, self.providers, self.timeout)
            data = _extract_json(text)
            criterios = data.get("criterios")
            if isinstance(criterios, list) and criterios:
                return [str(c) for c in criterios]
        except IAUnavailable:
            pass
        return _stub_criterios()

    def sugerir_riesgos(
        self, *, descripcion: str, modalidad: str,
    ) -> list[dict[str, str]]:
        prompt = (
            "Identifica 3 riesgos relevantes para un contrato "
            f"modalidad {modalidad}. Descripción: {descripcion}. "
            "Devuelve JSON {\"riesgos\": [{\"riesgo\", \"probabilidad\", "
            "\"impacto\", \"mitigacion\"}]}."
        )
        try:
            text, _ = call_cadena(prompt, self.providers, self.timeout)
            data = _extract_json(text)
            riesgos = data.get("riesgos")
            if isinstance(riesgos, list) and riesgos:
                return [
                    {str(k): str(v) for k, v in r.items()}
                    for r in riesgos
                    if isinstance(r, dict)
                ]
        except IAUnavailable:
            pass
        return _stub_riesgos()


class IAEstudioService:
    """Sugiere y analiza estudios previos (20 secciones canónicas)."""

    def __init__(
        self,
        providers: Iterable[str] | None = None,
        timeout: float | None = None,
    ):
        self.providers = list(providers or settings.IA_PROVIDERS)
        self.timeout = (
            timeout if timeout is not None else settings.IA_TIMEOUT_SECONDS
        )

    def sugerir(self, *, descripcion: str, modalidad: str) -> dict[str, str]:
        from estudios_previos.models import SECCIONES_CANONICAS

        base = f"({modalidad}) {descripcion.strip()}"
        prompt = (
            f"Genera un borrador de estudio previo para {modalidad}. "
            f"Descripción de la necesidad: {descripcion}."
        )
        try:
            text, provider = call_cadena(prompt, self.providers, self.timeout)
            preview = text.strip()[:240]
            return {s: f"[{provider}] {s}: {preview}" for s in SECCIONES_CANONICAS}
        except IAUnavailable:
            return {s: f"[Borrador IA] {s}: {base}" for s in SECCIONES_CANONICAS}

    def analizar(self, *, secciones: dict[str, str]) -> dict[str, Any]:
        """Analiza completitud/longitud de un estudio previo (sin red)."""
        from estudios_previos.models import SECCIONES_CANONICAS

        completas = [s for s in SECCIONES_CANONICAS if (secciones.get(s) or "").strip()]
        faltantes = [s for s in SECCIONES_CANONICAS if s not in completas]
        longitudes = {s: len(v or "") for s, v in secciones.items()}
        completitud = round(
            100.0 * len(completas) / max(len(SECCIONES_CANONICAS), 1), 1,
        )
        return {
            "completitud_pct": completitud,
            "secciones_completas": completas,
            "secciones_faltantes": faltantes,
            "longitud_por_seccion": longitudes,
            "longitud_total": sum(longitudes.values()),
            "provider": "stub",
        }
