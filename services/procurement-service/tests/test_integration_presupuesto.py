"""Integración con presupuesto-service (mocks de HTTP) — Fase C."""

from __future__ import annotations

import uuid

import httpx
import pytest

from common import presupuesto_client


class _FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=None)  # type: ignore[arg-type]


def test_validar_cdp_estado_certificado_ok(monkeypatch):
    monkeypatch.setattr(httpx, "get",
                          lambda *_a, **_k: _FakeResponse({"estado": "CERTIFICADO"}))
    payload = presupuesto_client.validar_cdp(uuid.uuid4())
    assert payload["estado"] == "CERTIFICADO"


def test_validar_cdp_estado_anulado_rechaza(monkeypatch):
    monkeypatch.setattr(httpx, "get",
                          lambda *_a, **_k: _FakeResponse({"estado": "ANULADO"}))
    with pytest.raises(presupuesto_client.PresupuestoIntegrationError):
        presupuesto_client.validar_cdp(uuid.uuid4())


def test_validar_cdp_http_error_envuelve(monkeypatch):
    def _boom(*_a, **_k):
        raise httpx.ConnectError("down")
    monkeypatch.setattr(httpx, "get", _boom)
    with pytest.raises(presupuesto_client.PresupuestoIntegrationError):
        presupuesto_client.validar_cdp(uuid.uuid4())


def test_validar_rp_expedido_ok(monkeypatch):
    monkeypatch.setattr(httpx, "get",
                          lambda *_a, **_k: _FakeResponse({"estado": "EXPEDIDO"}))
    data = presupuesto_client.validar_rp(uuid.uuid4())
    assert data["estado"] == "EXPEDIDO"


def test_validar_rp_borrador_rechaza(monkeypatch):
    monkeypatch.setattr(httpx, "get",
                          lambda *_a, **_k: _FakeResponse({"estado": "BORRADOR"}))
    with pytest.raises(presupuesto_client.PresupuestoIntegrationError):
        presupuesto_client.validar_rp(uuid.uuid4())
