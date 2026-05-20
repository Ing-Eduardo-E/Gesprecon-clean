"""Tests B4 — roles, scopes, asignaciones y protección por scope."""

from __future__ import annotations

import jwt
import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from authn.permissions import HasScope
from jwks.models import JWKSKey
from roles.models import Role, RoleScope, Scope, UserRole
from users.models import User

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# CRUD básico
# ---------------------------------------------------------------------------

def test_crear_rol(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.post(
        "/api/iam/roles/",
        {"code": "nomina.editor", "name": "Editor Nómina"},
        format="json",
        **headers,
    )
    assert res.status_code == 201, res.content
    assert Role.objects.filter(code="nomina.editor").exists()


def test_listar_roles_requiere_iam_read(api_client, user, auth_headers):
    # `user` no tiene iam.read → 403.
    headers = auth_headers(user.email, "P4ssw0rd-Secreto!")
    res = api_client.get("/api/iam/roles/", **headers)
    assert res.status_code == 403


def test_crear_scope(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.post(
        "/api/iam/scopes/",
        {"code": "nomina.editor", "name": "Editar Nómina"},
        format="json",
        **headers,
    )
    assert res.status_code == 201
    assert Scope.objects.filter(code="nomina.editor").exists()


# ---------------------------------------------------------------------------
# Asignación rol → usuario
# ---------------------------------------------------------------------------

def test_asignar_rol_a_usuario(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    nuevo_rol = Role.objects.create(code="contabilidad.viewer", name="Viewer Contabilidad")
    res = api_client.post(
        f"/api/iam/roles/{nuevo_rol.id}/assign/",
        {"user_id": str(user.id)},
        format="json",
        **headers,
    )
    assert res.status_code == 201
    assert UserRole.objects.filter(user=user, role=nuevo_rol).exists()


def test_remover_rol_a_usuario(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    role = Role.objects.get(code="presupuesto.editor")
    res = api_client.post(
        f"/api/iam/roles/{role.id}/remove/",
        {"user_id": str(user.id)},
        format="json",
        **headers,
    )
    assert res.status_code == 200
    assert not UserRole.objects.filter(user=user, role=role).exists()


# ---------------------------------------------------------------------------
# Scope → rol
# ---------------------------------------------------------------------------

def test_agregar_scope_a_rol(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    role = Role.objects.create(code="contratacion.viewer", name="Viewer Contratación")
    Scope.objects.create(code="contratacion.read", name="Leer Contratación")
    res = api_client.post(
        f"/api/iam/roles/{role.id}/scopes/add/",
        {"scope_code": "contratacion.read"},
        format="json",
        **headers,
    )
    assert res.status_code == 201
    assert RoleScope.objects.filter(role=role, scope__code="contratacion.read").exists()


def test_remover_scope_de_rol(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    role = Role.objects.get(code="iam.admin")
    res = api_client.post(
        f"/api/iam/roles/{role.id}/scopes/remove/",
        {"scope_code": "iam.read"},
        format="json",
        **headers,
    )
    assert res.status_code == 200
    assert not RoleScope.objects.filter(role=role, scope__code="iam.read").exists()


# ---------------------------------------------------------------------------
# JWT incluye scopes efectivos
# ---------------------------------------------------------------------------

def test_access_token_incluye_scopes_efectivos(api_client, user):
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    key = JWKSKey.objects.get(is_active=True)
    payload = jwt.decode(
        token,
        key.public_key_pem,
        algorithms=["RS256"],
        audience="gesprecon-api",
        issuer="iam.gesprecon.local",
    )
    assert payload["scopes"] == ["presupuesto.editor"]


def test_refresh_token_no_lleva_scopes(api_client, user):
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    refresh = res.json()["refresh_token"]
    key = JWKSKey.objects.get(is_active=True)
    payload = jwt.decode(
        refresh,
        key.public_key_pem,
        algorithms=["RS256"],
        audience="gesprecon-api",
        issuer="iam.gesprecon.local",
    )
    assert "scopes" not in payload
    assert payload["typ"] == "refresh"


def test_scope_anadido_a_rol_se_refleja_tras_refresh(api_client, user, auth_headers, admin_user):
    """Si admin agrega un scope a un rol del usuario, el siguiente access lo contiene."""
    # Login del user, snapshot inicial.
    headers_user = auth_headers(user.email, "P4ssw0rd-Secreto!")
    initial = api_client.get("/api/iam/roles/", **headers_user)
    assert initial.status_code == 403  # sin iam.read aún

    # Admin agrega scope iam.read al rol del usuario.
    admin_headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    role = Role.objects.get(code="presupuesto.editor")
    Scope.objects.get_or_create(code="iam.read", defaults={"name": "Leer IAM"})
    res = api_client.post(
        f"/api/iam/roles/{role.id}/scopes/add/",
        {"scope_code": "iam.read"},
        format="json",
        **admin_headers,
    )
    assert res.status_code in (200, 201)

    # Nuevo login (refresca scopes).
    headers_user2 = auth_headers(user.email, "P4ssw0rd-Secreto!")
    ok = api_client.get("/api/iam/roles/", **headers_user2)
    assert ok.status_code == 200


# ---------------------------------------------------------------------------
# HasScope / require_scope
# ---------------------------------------------------------------------------

def test_endpoint_protegido_requiere_scope_responde_403(api_client, user, auth_headers):
    headers = auth_headers(user.email, "P4ssw0rd-Secreto!")
    res = api_client.post(
        "/api/iam/roles/",
        {"code": "x", "name": "x"},
        format="json",
        **headers,
    )
    assert res.status_code == 403


def test_usuario_sin_scope_recibe_403_al_listar_scopes(api_client, user, auth_headers):
    headers = auth_headers(user.email, "P4ssw0rd-Secreto!")
    res = api_client.get("/api/iam/scopes/", **headers)
    assert res.status_code == 403


def test_sin_token_responde_401(api_client):
    res = api_client.get("/api/iam/roles/")
    assert res.status_code == 401


def test_has_scope_acepta_si_token_los_trae(rf, db, user):
    """Test unitario directo del permiso HasScope."""
    request = rf.get("/")
    request.user = user
    # Simulamos lo que hace IAMJWTAuthentication:
    user.token_scopes = ["iam.read", "presupuesto.editor"]
    request.user = user

    class FakeView:
        required_scopes = ["iam.read"]

    assert HasScope().has_permission(request, FakeView()) is True

    class FakeView2:
        required_scopes = ["iam.admin"]

    assert HasScope().has_permission(request, FakeView2()) is False
