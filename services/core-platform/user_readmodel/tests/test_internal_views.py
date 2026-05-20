"""Tests F3.2 — endpoints internos /api/core/tenants/internal/*."""

from __future__ import annotations

import uuid

import pytest
from django.test import override_settings
from rest_framework.test import APIClient

from common.models import Outbox
from conftest import make_token
from core_platform.testing import ensure_public_tenant
from tenants.models import Empresa

pytestmark = pytest.mark.django_db

PUBLIC_HOST = "public.localhost"
INTERNAL_TOKEN = "secret-internal-token-for-tests"


@pytest.fixture
def client() -> APIClient:
    return APIClient(HTTP_HOST=PUBLIC_HOST)


@pytest.fixture
def tenant(db):
    return ensure_public_tenant()


def _hdr(pem, scopes, *, internal=True) -> dict:
    h = {"HTTP_AUTHORIZATION": f"Bearer {make_token(pem, scopes=scopes)}"}
    if internal:
        h["HTTP_X_INTERNAL_TOKEN"] = INTERNAL_TOKEN
    return h


# ---------------------------------------------------------------------------
# Doble candado: scope iam.admin + X-Internal-Token
# ---------------------------------------------------------------------------

@override_settings(CORE_INTERNAL_TOKEN=INTERNAL_TOKEN)
def test_internal_sync_sin_token_interno_responde_403(client, jwt_keypair, tenant):
    pem, _ = jwt_keypair
    res = client.post(
        "/api/core/tenants/internal/sync/",
        {"rows": []}, format="json",
        **_hdr(pem, ["iam.admin"], internal=False),
    )
    assert res.status_code == 403


@override_settings(CORE_INTERNAL_TOKEN=INTERNAL_TOKEN)
def test_internal_sync_sin_scope_admin_responde_403(client, jwt_keypair, tenant):
    pem, _ = jwt_keypair
    res = client.post(
        "/api/core/tenants/internal/sync/",
        {"rows": []}, format="json",
        **_hdr(pem, ["iam.read"], internal=True),
    )
    assert res.status_code == 403


@override_settings(CORE_INTERNAL_TOKEN="")
def test_internal_endpoint_se_desactiva_si_no_hay_token_configurado(client, jwt_keypair, tenant):
    pem, _ = jwt_keypair
    res = client.post(
        "/api/core/tenants/internal/sync/",
        {"rows": []}, format="json",
        **_hdr(pem, ["iam.admin"], internal=True),
    )
    assert res.status_code == 403


# ---------------------------------------------------------------------------
# sync
# ---------------------------------------------------------------------------

@override_settings(CORE_INTERNAL_TOKEN=INTERNAL_TOKEN)
def test_internal_sync_aplica_migracion(client, jwt_keypair, tenant):
    pem, _ = jwt_keypair
    new_id = str(uuid.uuid4())
    body = {
        "rows": [{
            "id": new_id,
            "schema_name": "acme_internal",
            "domain": "acme-internal.gesprecon.local",
            "nombre": "ACME Internal",
            "nit": "900111222-3",
        }],
    }
    res = client.post(
        "/api/core/tenants/internal/sync/",
        body, format="json",
        **_hdr(pem, ["iam.admin"], internal=True),
    )
    assert res.status_code == 200, res.content
    assert res.json()["created"] == 1
    assert Empresa.objects.filter(id=new_id).exists()


@override_settings(CORE_INTERNAL_TOKEN=INTERNAL_TOKEN)
def test_internal_sync_dry_run_no_persiste(client, jwt_keypair, tenant):
    pem, _ = jwt_keypair
    new_id = str(uuid.uuid4())
    res = client.post(
        "/api/core/tenants/internal/sync/",
        {"rows": [{"id": new_id, "schema_name": "dry_run", "domain": "d.local",
                    "nombre": "X", "nit": "900000000-1"}],
         "dry_run": True},
        format="json",
        **_hdr(pem, ["iam.admin"], internal=True),
    )
    assert res.status_code == 200
    assert res.json()["dry_run"] is True
    assert not Empresa.objects.filter(id=new_id).exists()


# ---------------------------------------------------------------------------
# refresh
# ---------------------------------------------------------------------------

@override_settings(CORE_INTERNAL_TOKEN=INTERNAL_TOKEN)
def test_internal_refresh_emite_eventos_para_empresas_activas(client, jwt_keypair, tenant):
    pem, _ = jwt_keypair
    antes = Outbox.objects.filter(event_type="iam.tenant.created.v1").count()
    res = client.post(
        "/api/core/tenants/internal/refresh/",
        {}, format="json",
        **_hdr(pem, ["iam.admin"], internal=True),
    )
    assert res.status_code == 200
    emitted = res.json()["emitted"]
    assert emitted >= 1
    despues = Outbox.objects.filter(event_type="iam.tenant.created.v1").count()
    assert despues - antes == emitted


# ---------------------------------------------------------------------------
# domains
# ---------------------------------------------------------------------------

@override_settings(CORE_INTERNAL_TOKEN=INTERNAL_TOKEN)
def test_internal_domains_lista(client, jwt_keypair, tenant):
    pem, _ = jwt_keypair
    res = client.get(
        "/api/core/tenants/internal/domains/",
        **_hdr(pem, ["iam.admin"], internal=True),
    )
    assert res.status_code == 200
    data = res.json()
    assert any(d["domain"] == "public.localhost" for d in data)
