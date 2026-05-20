"""Fixtures comunes a todos los tests de iam-service."""

from __future__ import annotations

import uuid

import pytest
from rest_framework.test import APIClient

from jwks.services import ensure_active_key
from roles.models import Role, RoleScope, Scope, UserRole
from users.models import User


@pytest.fixture(autouse=True)
def _active_jwks_key(db):
    """Garantiza que cada test tenga una JWKSKey activa para firmar."""
    return ensure_active_key()


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def tenant_id() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def user(db, tenant_id) -> User:
    u = User.objects.create_user(
        email="eduardo@gesprecon.test",
        password="P4ssw0rd-Secreto!",
        nombre_completo="Eduardo Pruebas",
        tenant_id=tenant_id,
    )
    role, _ = Role.objects.get_or_create(
        code="presupuesto.editor",
        defaults={"name": "Editor Presupuestal"},
    )
    scope, _ = Scope.objects.get_or_create(
        code="presupuesto.editor",
        defaults={"name": "Editar Presupuesto"},
    )
    RoleScope.objects.get_or_create(role=role, scope=scope)
    UserRole.objects.create(user=u, role=role)
    return u


@pytest.fixture
def admin_user(db) -> User:
    """Usuario con scope ``iam.admin`` — protagonista de los CRUD de roles/scopes."""
    u = User.objects.create_user(
        email="admin@gesprecon.test",
        password="P4ssw0rd-Admin-2026!",
        nombre_completo="IAM Admin",
    )
    role, _ = Role.objects.get_or_create(
        code="iam.admin",
        defaults={"name": "IAM Admin", "is_system": True},
    )
    for code, name in [
        ("iam.admin", "Administrar IAM"),
        ("iam.read", "Leer recursos IAM"),
    ]:
        scope, _ = Scope.objects.get_or_create(
            code=code, defaults={"name": name, "is_system": True}
        )
        RoleScope.objects.get_or_create(role=role, scope=scope)
    UserRole.objects.create(user=u, role=role)
    return u


@pytest.fixture
def auth_headers(api_client):
    """Helper para hacer login y devolver el header Bearer."""

    def _login(email: str, password: str) -> dict[str, str]:
        from django.urls import reverse

        res = api_client.post(
            reverse("authn:login"),
            {"email": email, "password": password},
            format="json",
        )
        assert res.status_code == 200, res.content
        return {"HTTP_AUTHORIZATION": f"Bearer {res.json()['access_token']}"}

    return _login
