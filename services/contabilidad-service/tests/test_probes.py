"""Probes públicos — healthz, readyz, openapi, swagger."""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_healthz_responde_200():
    res = APIClient().get("/healthz/")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "contabilidad-service"


def test_readyz_responde_200_o_503():
    res = APIClient().get("/readyz/")
    assert res.status_code in (200, 503)
    body = res.json()
    assert "postgres" in body["checks"]
    assert "redis" in body["checks"]
    assert body["service"] == "contabilidad-service"


def test_openapi_json_responde_200():
    res = APIClient().get("/api/contabilidad/openapi.json?format=json")
    assert res.status_code == 200
    data = res.json()
    assert data["info"]["title"] == "Gesprecon contabilidad-service API"


def test_swagger_ui_responde_200():
    res = APIClient().get("/api/contabilidad/docs/")
    assert res.status_code == 200


def test_redoc_responde_200():
    res = APIClient().get("/api/contabilidad/redoc/")
    assert res.status_code == 200
