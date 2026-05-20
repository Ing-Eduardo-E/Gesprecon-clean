"""Tests del flujo de autenticación: login / refresh / logout / JWKS."""

from __future__ import annotations

import jwt
import pytest
from django.urls import reverse

from authn.models import RefreshToken
from jwks.models import JWKSKey
from jwks.services import rotate_active_key

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# login
# ---------------------------------------------------------------------------

def test_login_ok_devuelve_access_y_refresh(api_client, user):
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    assert res.status_code == 200, res.content
    data = res.json()
    assert data["token_type"] == "Bearer"
    assert data["expires_in"] > 0
    assert data["access_token"]
    assert data["refresh_token"]


def test_login_password_mala_devuelve_401(api_client, user):
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "incorrecta"},
        format="json",
    )
    assert res.status_code == 401


def test_access_token_lleva_claims_correctos(api_client, user, tenant_id):
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    token = res.json()["access_token"]

    key = JWKSKey.objects.get(is_active=True)
    payload = jwt.decode(
        token,
        key.public_key_pem,
        algorithms=["RS256"],
        audience="gesprecon-api",
        issuer="iam.gesprecon.local",
    )
    assert payload["sub"] == str(user.id)
    assert payload["tenant_id"] == str(tenant_id)
    assert payload["typ"] == "access"
    assert payload["email"] == user.email
    assert "presupuesto.editor" in payload["scopes"]

    header = jwt.get_unverified_header(token)
    assert header["kid"] == key.kid
    assert header["alg"] == "RS256"


# ---------------------------------------------------------------------------
# refresh
# ---------------------------------------------------------------------------

def test_refresh_rota_token_e_invalida_el_anterior(api_client, user):
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    refresh1 = res.json()["refresh_token"]

    res2 = api_client.post(
        reverse("authn:refresh"),
        {"refresh_token": refresh1},
        format="json",
    )
    assert res2.status_code == 200, res2.content
    refresh2 = res2.json()["refresh_token"]
    assert refresh2 != refresh1

    # El primer refresh ya fue rotado → debe rechazarse.
    res3 = api_client.post(
        reverse("authn:refresh"),
        {"refresh_token": refresh1},
        format="json",
    )
    assert res3.status_code == 401


def test_refresh_con_token_basura_devuelve_401(api_client):
    res = api_client.post(
        reverse("authn:refresh"),
        {"refresh_token": "no.es.un.jwt"},
        format="json",
    )
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# logout
# ---------------------------------------------------------------------------

def test_logout_revoca_refresh_token(api_client, user):
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    refresh = res.json()["refresh_token"]

    out = api_client.post(
        reverse("authn:logout"),
        {"refresh_token": refresh},
        format="json",
    )
    assert out.status_code == 204
    assert RefreshToken.objects.get(user=user).revoked_at is not None

    # Intentar refrescar tras logout falla.
    ref = api_client.post(
        reverse("authn:refresh"),
        {"refresh_token": refresh},
        format="json",
    )
    assert ref.status_code == 401


def test_logout_all_sessions_revoca_todos(api_client, user):
    # Generamos 2 sesiones
    for _ in range(2):
        api_client.post(
            reverse("authn:login"),
            {"email": user.email, "password": "P4ssw0rd-Secreto!"},
            format="json",
        )
    last = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    ).json()["refresh_token"]

    out = api_client.post(
        reverse("authn:logout"),
        {"refresh_token": last, "all_sessions": True},
        format="json",
    )
    assert out.status_code == 204
    activos = RefreshToken.objects.filter(user=user, revoked_at__isnull=True).count()
    assert activos == 0


# ---------------------------------------------------------------------------
# JWKS
# ---------------------------------------------------------------------------

def test_jwks_publica_clave_activa(api_client):
    res = api_client.get("/.well-known/jwks.json")
    assert res.status_code == 200
    data = res.json()
    assert "keys" in data
    active = JWKSKey.objects.get(is_active=True)
    kids = [k["kid"] for k in data["keys"]]
    assert active.kid in kids
    jwk = next(k for k in data["keys"] if k["kid"] == active.kid)
    assert jwk == {
        "kid": active.kid,
        "kty": "RSA",
        "alg": "RS256",
        "use": "sig",
        "n": jwk["n"],
        "e": jwk["e"],
    }
    assert jwk["e"]  # 65537 → "AQAB"
    assert jwk["n"]


def test_rotacion_genera_nueva_clave_y_mantiene_la_anterior(api_client, user):
    key_inicial = JWKSKey.objects.get(is_active=True)
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    access_v1 = res.json()["access_token"]
    assert jwt.get_unverified_header(access_v1)["kid"] == key_inicial.kid

    # Rotar
    nueva = rotate_active_key()
    assert nueva.kid != key_inicial.kid

    # La anterior queda como "previous" (no retired) → sigue en JWKS.
    jwks = api_client.get("/.well-known/jwks.json").json()
    kids = {k["kid"] for k in jwks["keys"]}
    assert nueva.kid in kids
    assert key_inicial.kid in kids

    # Un nuevo login firma con la clave nueva.
    res2 = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    access_v2 = res2.json()["access_token"]
    assert jwt.get_unverified_header(access_v2)["kid"] == nueva.kid

    # El access_v1 sigue siendo verificable contra la clave previa.
    jwt.decode(
        access_v1,
        key_inicial.public_key_pem,
        algorithms=["RS256"],
        audience="gesprecon-api",
        issuer="iam.gesprecon.local",
    )
