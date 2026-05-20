"""Tests B9 — healthz/readyz endurecidos para el container productivo."""

from __future__ import annotations

import pytest

from jwks.models import JWKSKey

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# healthz
# ---------------------------------------------------------------------------

def test_healthz_siempre_200(api_client):
    """healthz no depende de Postgres/Redis/JWKS — solo confirma que el proceso vive."""
    res = api_client.get("/healthz/")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.json()["service"] == "iam-service"


# ---------------------------------------------------------------------------
# readyz — checks dinámicos
# ---------------------------------------------------------------------------

def test_readyz_con_jwks_responde_200(api_client):
    """Con la fixture autouse ``_active_jwks_key`` existe una JWKSKey activa."""
    res = api_client.get("/readyz/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ready"
    assert data["checks"]["postgres"] == "ok"
    assert data["checks"]["jwks_active_key"] == "ok"


def test_readyz_sin_jwks_responde_503(api_client):
    """Si se borra la JWKSKey activa, readyz debe declarar not_ready."""
    JWKSKey.objects.all().delete()
    res = api_client.get("/readyz/")
    assert res.status_code == 503
    data = res.json()
    assert data["status"] == "not_ready"
    assert data["checks"]["jwks_active_key"].startswith("error")


def test_readyz_reporta_postgres_redis_jwks(api_client):
    """readyz debe enumerar las tres dependencias críticas."""
    res = api_client.get("/readyz/")
    assert res.status_code in (200, 503)
    keys = set(res.json()["checks"].keys())
    assert {"postgres", "redis", "jwks_active_key"}.issubset(keys)
