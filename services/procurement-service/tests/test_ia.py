"""Tests del servicio IA — cadena Gemini→Groq→Mistral + fallback stub."""

from __future__ import annotations

import httpx
import pytest

from procurement import ia


# ──────────────────────────────────────────────────────────────────────
# Stub por defecto (sin keys → fallback determinista)
# ──────────────────────────────────────────────────────────────────────

def test_sugerir_sin_providers_devuelve_stub(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    svc = ia.IAObjectObligacionesService(
        providers=["gemini", "groq", "mistral"], timeout=1.0,
    )
    r = svc.sugerir(descripcion="Equipos", modalidad="LICITACION_PUBLICA")
    assert r.provider == "stub"
    assert "Equipos" in r.objeto
    assert len(r.obligaciones) == 4


def test_sugerir_cadena_solo_stub_directo():
    svc = ia.IAObjectObligacionesService(providers=["stub"], timeout=1.0)
    r = svc.sugerir(descripcion="X", modalidad="MINIMA_CUANTIA")
    assert r.provider == "stub"


def test_call_cadena_todos_fallan_levanta(monkeypatch):
    def _boom(prompt, timeout):
        raise ia.IAUnavailable("no key")

    monkeypatch.setattr(ia, "_call_gemini", _boom)
    monkeypatch.setattr(ia, "_call_groq", _boom)
    monkeypatch.setattr(ia, "_call_mistral", _boom)
    monkeypatch.setitem(ia.PROVIDERS, "gemini", _boom)
    monkeypatch.setitem(ia.PROVIDERS, "groq", _boom)
    monkeypatch.setitem(ia.PROVIDERS, "mistral", _boom)
    with pytest.raises(ia.IAUnavailable):
        ia.call_cadena("p", ["gemini", "groq", "mistral"], 1.0)


def test_call_cadena_gemini_ok(monkeypatch):
    monkeypatch.setitem(
        ia.PROVIDERS, "gemini",
        lambda p, t: '{"objeto": "X", "obligaciones": ["a", "b"]}',
    )
    text, prov = ia.call_cadena("p", ["gemini", "groq"], 1.0)
    assert prov == "gemini"
    assert "objeto" in text


def test_call_cadena_fallback_groq(monkeypatch):
    def _gemini_fail(p, t):
        raise httpx.HTTPError("503")

    monkeypatch.setitem(ia.PROVIDERS, "gemini", _gemini_fail)
    monkeypatch.setitem(ia.PROVIDERS, "groq", lambda p, t: "ok-groq")
    text, prov = ia.call_cadena("p", ["gemini", "groq", "mistral"], 1.0)
    assert prov == "groq"
    assert text == "ok-groq"


def test_call_cadena_salta_stub_en_lista(monkeypatch):
    monkeypatch.setitem(ia.PROVIDERS, "gemini", lambda p, t: "ok")
    text, prov = ia.call_cadena("p", ["stub", "gemini"], 1.0)
    assert prov == "gemini"
    assert text == "ok"


def test_sugerir_parsea_json_real(monkeypatch):
    monkeypatch.setitem(
        ia.PROVIDERS, "gemini",
        lambda p, t: 'Respuesta: {"objeto": "OBJ", "obligaciones": ["o1","o2"]}.',
    )
    svc = ia.IAObjectObligacionesService(
        providers=["gemini"], timeout=1.0,
    )
    r = svc.sugerir(descripcion="X", modalidad="Y")
    assert r.provider == "gemini"
    assert r.objeto == "OBJ"
    assert r.obligaciones == ["o1", "o2"]


def test_sugerir_criterios_stub():
    svc = ia.IAObjectObligacionesService(providers=["stub"], timeout=1.0)
    cs = svc.sugerir_criterios(descripcion="X", modalidad="Y")
    assert isinstance(cs, list)
    assert len(cs) >= 4


def test_sugerir_riesgos_stub_estructura():
    svc = ia.IAObjectObligacionesService(providers=["stub"], timeout=1.0)
    rs = svc.sugerir_riesgos(descripcion="X", modalidad="Y")
    assert len(rs) >= 3
    for r in rs:
        assert {"riesgo", "probabilidad", "impacto", "mitigacion"} <= set(r)


def test_estudio_service_sugerir_stub():
    svc = ia.IAEstudioService(providers=["stub"], timeout=1.0)
    s = svc.sugerir(descripcion="Obra municipal", modalidad="LICITACION_PUBLICA")
    from estudios_previos.models import SECCIONES_CANONICAS
    assert set(s.keys()) == set(SECCIONES_CANONICAS)
    assert all(v for v in s.values())


def test_estudio_service_analizar_completitud():
    svc = ia.IAEstudioService(providers=["stub"], timeout=1.0)
    from estudios_previos.models import SECCIONES_CANONICAS
    secciones = {s: "contenido" for s in SECCIONES_CANONICAS}
    analisis = svc.analizar(secciones=secciones)
    assert analisis["completitud_pct"] == 100.0
    assert analisis["secciones_faltantes"] == []


def test_estudio_service_analizar_parcial():
    svc = ia.IAEstudioService(providers=["stub"], timeout=1.0)
    from estudios_previos.models import SECCIONES_CANONICAS
    # solo 5 secciones
    parciales = dict.fromkeys(list(SECCIONES_CANONICAS)[:5], "x")
    analisis = svc.analizar(secciones=parciales)
    assert analisis["completitud_pct"] < 100.0
    assert len(analisis["secciones_faltantes"]) == len(SECCIONES_CANONICAS) - 5
