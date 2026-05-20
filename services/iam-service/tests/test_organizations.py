"""Tests B6 — organizations + outbox iam.tenant.*."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest

from iam_outbox.models import Outbox
from organizations.models import (
    Organization,
    OrganizationUser,
    OrganizationUserStatus,
)
from users.models import User

pytestmark = pytest.mark.django_db


SCHEMAS_DIR = Path(__file__).resolve().parents[3] / "shared" / "events" / "iam"


# ---------------------------------------------------------------------------
# Schemas presentes
# ---------------------------------------------------------------------------

def test_schemas_eventos_iam_existen():
    for evt in ("tenant_created", "tenant_updated", "tenant_deleted"):
        path = SCHEMAS_DIR / f"{evt}.schema.json"
        assert path.exists(), f"Falta {path}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["title"].startswith("iam.tenant.")


# ---------------------------------------------------------------------------
# CRUD básico
# ---------------------------------------------------------------------------

ORG_PAYLOAD = {
    "nombre": "Alcaldía de Bogotá",
    "nit": "899999061-7",
    "schema_name": "alcaldia_bogota",
    "domain": "bogota.gesprecon.local",
}


def test_crear_organization(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    assert res.status_code == 201, res.content
    org = Organization.objects.get(schema_name="alcaldia_bogota")
    assert org.created_by_id == admin_user.id
    assert org.is_active is True


def test_evento_iam_tenant_created(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    eventos = Outbox.objects.filter(event_type="iam.tenant.created.v1")
    assert eventos.count() == 1
    ev = eventos.first()
    assert ev.payload["schema_name"] == "alcaldia_bogota"
    assert ev.payload["nit"] == "899999061-7"
    assert ev.payload["domain"] == "bogota.gesprecon.local"
    assert "tenant_id" in ev.payload


def test_editar_organization_emite_evento_updated(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    org = Organization.objects.get(schema_name="alcaldia_bogota")

    res = api_client.patch(
        f"/api/iam/organizations/{org.id}/",
        {"nombre": "Alcaldía Mayor de Bogotá D.C."},
        format="json",
        **headers,
    )
    assert res.status_code == 200, res.content
    org.refresh_from_db()
    assert org.nombre == "Alcaldía Mayor de Bogotá D.C."
    ev = Outbox.objects.filter(event_type="iam.tenant.updated.v1").first()
    assert ev is not None
    assert ev.payload["changed_fields"] == ["nombre"]
    assert ev.payload["nombre"] == "Alcaldía Mayor de Bogotá D.C."


def test_schema_name_inmutable(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    org = Organization.objects.get(schema_name="alcaldia_bogota")
    res = api_client.patch(
        f"/api/iam/organizations/{org.id}/",
        {"schema_name": "otro_schema"},
        format="json",
        **headers,
    )
    assert res.status_code == 400
    org.refresh_from_db()
    assert org.schema_name == "alcaldia_bogota"


def test_eliminar_organization_soft_delete(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    org = Organization.objects.get(schema_name="alcaldia_bogota")

    res = api_client.delete(f"/api/iam/organizations/{org.id}/", **headers)
    assert res.status_code == 204

    org.refresh_from_db()
    assert org.deleted_at is not None
    assert org.is_active is False

    ev = Outbox.objects.filter(event_type="iam.tenant.deleted.v1").first()
    assert ev is not None
    assert ev.payload["tenant_id"] == str(org.id)
    assert ev.payload["schema_name"] == org.schema_name

    # Por defecto el listado lo oculta.
    listing = api_client.get("/api/iam/organizations/", **headers).json()
    items = listing if isinstance(listing, list) else listing.get("results", [])
    assert all(o["id"] != str(org.id) for o in items)


# ---------------------------------------------------------------------------
# Unicidad
# ---------------------------------------------------------------------------

def test_domain_unico(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    res = api_client.post(
        "/api/iam/organizations/",
        {**ORG_PAYLOAD, "schema_name": "otra", "nombre": "Otra"},
        format="json",
        **headers,
    )
    assert res.status_code == 400
    assert "domain" in res.json()


def test_schema_name_unico(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    res = api_client.post(
        "/api/iam/organizations/",
        {**ORG_PAYLOAD, "domain": "otro.gesprecon.local", "nombre": "Otra"},
        format="json",
        **headers,
    )
    assert res.status_code == 400
    assert "schema_name" in res.json()


# ---------------------------------------------------------------------------
# Membership
# ---------------------------------------------------------------------------

def test_asignar_usuario_a_organization(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    org = Organization.objects.get(schema_name="alcaldia_bogota")

    res = api_client.post(
        f"/api/iam/organizations/{org.id}/assign-user/",
        {"user_id": str(user.id), "org_role": "contador"},
        format="json",
        **headers,
    )
    assert res.status_code == 201, res.content
    assert OrganizationUser.objects.filter(
        organization=org, user=user, status=OrganizationUserStatus.ACTIVE,
    ).exists()


def test_remover_usuario_de_organization(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    org = Organization.objects.get(schema_name="alcaldia_bogota")
    OrganizationUser.objects.create(organization=org, user=user)

    res = api_client.post(
        f"/api/iam/organizations/{org.id}/remove-user/",
        {"user_id": str(user.id)},
        format="json",
        **headers,
    )
    assert res.status_code == 200
    membership = OrganizationUser.objects.get(organization=org, user=user)
    assert membership.status == OrganizationUserStatus.INACTIVE


def test_no_eliminar_organization_con_usuarios_activos(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    org = Organization.objects.get(schema_name="alcaldia_bogota")
    OrganizationUser.objects.create(organization=org, user=user)

    res = api_client.delete(f"/api/iam/organizations/{org.id}/", **headers)
    assert res.status_code == 400
    org.refresh_from_db()
    assert org.deleted_at is None


# ---------------------------------------------------------------------------
# Scopes
# ---------------------------------------------------------------------------

def test_listar_organizations_requiere_iam_read(api_client, user, auth_headers):
    headers = auth_headers(user.email, "P4ssw0rd-Secreto!")
    res = api_client.get("/api/iam/organizations/", **headers)
    assert res.status_code == 403


def test_crear_organization_requiere_iam_admin(api_client, user, auth_headers):
    headers = auth_headers(user.email, "P4ssw0rd-Secreto!")
    res = api_client.post("/api/iam/organizations/", ORG_PAYLOAD, format="json", **headers)
    assert res.status_code == 403
