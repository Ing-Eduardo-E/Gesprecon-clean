"""Tests B8 — OpenAPI consolidado + Swagger UI."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# /api/iam/openapi.json
# ---------------------------------------------------------------------------

def test_openapi_json_200(api_client):
    res = api_client.get("/api/iam/openapi.json", HTTP_ACCEPT="application/json")
    assert res.status_code == 200
    # drf-spectacular sirve YAML por defecto; con ?format=json o Accept: json devuelve JSON.
    assert b"openapi" in res.content or b"OpenAPI" in res.content


def test_openapi_json_contiene_metadatos(api_client):
    res = api_client.get("/api/iam/openapi.json?format=json")
    assert res.status_code == 200
    data = res.json()
    assert data["info"]["title"] == "Gesprecon iam-service API"
    assert data["info"]["version"] == "0.2.0"
    assert "DESCRIPTION".lower() in data["info"]["description"].lower() or \
        "iam" in data["info"]["description"].lower()


def test_openapi_contiene_tags(api_client):
    res = api_client.get("/api/iam/openapi.json?format=json")
    data = res.json()
    tag_names = {t["name"] for t in data.get("tags", [])}
    assert {"auth", "users", "roles", "organizations", "jwks"}.issubset(tag_names)


def test_openapi_contiene_endpoints_iam(api_client):
    res = api_client.get("/api/iam/openapi.json?format=json")
    data = res.json()
    paths = set(data.get("paths", {}).keys())
    required = {
        "/api/iam/auth/login/",
        "/api/iam/auth/refresh/",
        "/api/iam/auth/logout/",
        "/api/iam/users/",
        "/api/iam/roles/",
        "/api/iam/scopes/",
        "/api/iam/organizations/",
        "/api/iam/jwks/",
    }
    faltantes = required - paths
    assert not faltantes, f"Faltan endpoints en OpenAPI: {faltantes}"


def test_openapi_documenta_security(api_client):
    res = api_client.get("/api/iam/openapi.json?format=json")
    data = res.json()
    schemes = data.get("components", {}).get("securitySchemes", {})
    # IAMJWTAuthentication registrada como `jwtBearer`.
    assert "jwtBearer" in schemes
    jwt_def = schemes["jwtBearer"]
    assert jwt_def["type"] == "http"
    assert jwt_def["scheme"] == "bearer"
    assert jwt_def["bearerFormat"] == "JWT"


def test_openapi_login_tiene_ejemplo(api_client):
    res = api_client.get("/api/iam/openapi.json?format=json")
    data = res.json()
    login = data["paths"]["/api/iam/auth/login/"]["post"]
    # Debe contener al menos un example en request body
    req = login.get("requestBody", {})
    content = req.get("content", {}).get("application/json", {})
    has_example = "examples" in content or "example" in content
    assert has_example, "POST /auth/login/ debe traer al menos un ejemplo"


# ---------------------------------------------------------------------------
# Swagger UI + ReDoc
# ---------------------------------------------------------------------------

def test_swagger_ui_responde_200(api_client):
    res = api_client.get("/api/iam/docs/")
    assert res.status_code == 200
    assert b"swagger" in res.content.lower() or b"openapi" in res.content.lower()


def test_redoc_responde_200(api_client):
    res = api_client.get("/api/iam/redoc/")
    assert res.status_code == 200


# ---------------------------------------------------------------------------
# Alias legacy siguen funcionando
# ---------------------------------------------------------------------------

def test_legacy_auth_login_responde(api_client, user):
    """`/auth/login/` legacy debe seguir funcionando."""
    res = api_client.post(
        "/auth/login/",
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    assert res.status_code == 200


def test_legacy_api_schema_responde(api_client):
    res = api_client.get("/api/schema/?format=json")
    assert res.status_code == 200


# ---------------------------------------------------------------------------
# Probes intactas
# ---------------------------------------------------------------------------

def test_healthz_responde(api_client):
    res = api_client.get("/healthz/")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_jwks_well_known_responde(api_client):
    res = api_client.get("/.well-known/jwks.json")
    assert res.status_code == 200
    assert "keys" in res.json()
