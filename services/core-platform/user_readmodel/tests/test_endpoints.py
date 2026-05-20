"""Tests F3.1 — endpoints read-only /api/core/users/ y /api/core/tenants/."""

from __future__ import annotations

import uuid

import pytest
from rest_framework.test import APIClient

from conftest import make_token
from core_platform.testing import ensure_public_tenant
from user_readmodel.models import UserRead

pytestmark = pytest.mark.django_db

PUBLIC_HOST = "public.localhost"


@pytest.fixture
def client() -> APIClient:
    c = APIClient(HTTP_HOST=PUBLIC_HOST)
    return c


@pytest.fixture
def public_tenant(db):
    return ensure_public_tenant()


@pytest.fixture
def proyectados(public_tenant):
    UserRead.objects.create(
        id=uuid.uuid4(), email="alpha@empresa.local",
        nombre_completo="Alpha", is_active=True,
    )
    UserRead.objects.create(
        id=uuid.uuid4(), email="beta@empresa.local",
        nombre_completo="Beta", is_active=False,
    )


def _auth(pem, scopes):
    token = make_token(pem, scopes=scopes)
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Sin token → 401
# ---------------------------------------------------------------------------

def test_users_sin_token_responde_401(client, proyectados):
    res = client.get("/api/core/users/")
    assert res.status_code == 401


def test_tenants_sin_token_responde_401(client, public_tenant):
    res = client.get("/api/core/tenants/")
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# Scopes
# ---------------------------------------------------------------------------

def test_listar_users_requiere_iam_read(client, jwt_keypair, proyectados):
    pem, _ = jwt_keypair
    res = client.get("/api/core/users/", **_auth(pem, []))
    assert res.status_code == 403


def test_listar_users_con_iam_read(client, jwt_keypair, proyectados):
    pem, _ = jwt_keypair
    res = client.get("/api/core/users/", **_auth(pem, ["iam.read"]))
    assert res.status_code == 200
    body = res.json()
    items = body if isinstance(body, list) else body.get("results", [])
    emails = {u["email"] for u in items}
    assert {"alpha@empresa.local", "beta@empresa.local"}.issubset(emails)


def test_retrieve_user_requiere_iam_admin(client, jwt_keypair, proyectados):
    pem, _ = jwt_keypair
    ur = UserRead.objects.first()
    res = client.get(f"/api/core/users/{ur.id}/", **_auth(pem, ["iam.read"]))
    assert res.status_code == 403


def test_retrieve_user_con_iam_admin(client, jwt_keypair, proyectados):
    pem, _ = jwt_keypair
    ur = UserRead.objects.first()
    res = client.get(
        f"/api/core/users/{ur.id}/",
        **_auth(pem, ["iam.read", "iam.admin"]),
    )
    assert res.status_code == 200
    assert res.json()["id"] == str(ur.id)


# ---------------------------------------------------------------------------
# Filtros + tenants
# ---------------------------------------------------------------------------

def test_filtrar_users_por_is_active(client, jwt_keypair, proyectados):
    pem, _ = jwt_keypair
    res = client.get(
        "/api/core/users/?is_active=true",
        **_auth(pem, ["iam.read"]),
    )
    assert res.status_code == 200
    body = res.json()
    items = body if isinstance(body, list) else body.get("results", [])
    emails = {u["email"] for u in items}
    assert "alpha@empresa.local" in emails
    assert "beta@empresa.local" not in emails


def test_tenants_con_iam_read_lista(client, jwt_keypair, public_tenant):
    pem, _ = jwt_keypair
    res = client.get("/api/core/tenants/", **_auth(pem, ["iam.read"]))
    assert res.status_code == 200
    body = res.json()
    items = body if isinstance(body, list) else body.get("results", [])
    # public_tenant fixture creó al menos uno.
    assert len(items) >= 1
