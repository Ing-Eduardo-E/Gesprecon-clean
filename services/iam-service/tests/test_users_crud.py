"""Tests B5 — CRUD de usuarios, set-password, auditoría, reglas de seguridad."""

from __future__ import annotations

import pytest
from django.urls import reverse

from users.models import User

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# CRUD básico
# ---------------------------------------------------------------------------

def test_crear_usuario(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.post(
        "/api/iam/users/",
        {
            "email": "nuevo@gesprecon.test",
            "password": "Otra-P4ss-Larga-2026!",
            "nombres": "Camila",
            "apellidos": "Ramírez",
        },
        format="json",
        **headers,
    )
    assert res.status_code == 201, res.content
    nuevo = User.objects.get(email="nuevo@gesprecon.test")
    assert nuevo.check_password("Otra-P4ss-Larga-2026!")
    assert nuevo.nombre_completo == "Camila Ramírez"
    # Auditoría
    assert nuevo.created_by_id == admin_user.id
    assert nuevo.updated_by_id == admin_user.id


def test_editar_usuario(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.patch(
        f"/api/iam/users/{user.id}/",
        {"nombres": "Eduardo", "apellidos": "Pruebas Modificado"},
        format="json",
        **headers,
    )
    assert res.status_code == 200, res.content
    user.refresh_from_db()
    assert user.apellidos == "Pruebas Modificado"
    assert user.updated_by_id == admin_user.id


def test_editar_usuario_no_debe_aceptar_password(api_client, admin_user, user, auth_headers):
    """PUT/PATCH NO debe aceptar `password` — solo set-password/."""
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    old_hash = user.password
    api_client.patch(
        f"/api/iam/users/{user.id}/",
        {"password": "INTENTO-DE-CAMBIO-LATERAL"},
        format="json",
        **headers,
    )
    user.refresh_from_db()
    assert user.password == old_hash


def test_eliminar_usuario(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.delete(f"/api/iam/users/{user.id}/", **headers)
    assert res.status_code == 204
    assert not User.objects.filter(id=user.id).exists()


# ---------------------------------------------------------------------------
# Reglas de seguridad
# ---------------------------------------------------------------------------

def test_no_puede_eliminarse_a_si_mismo(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.delete(f"/api/iam/users/{admin_user.id}/", **headers)
    assert res.status_code == 400
    assert User.objects.filter(id=admin_user.id).exists()


def test_no_puede_eliminar_usuario_de_sistema(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    root = User.objects.create_user(
        email="root@gesprecon.test",
        password="R00t-Larga-2026!",
        is_system=True,
    )
    res = api_client.delete(f"/api/iam/users/{root.id}/", **headers)
    assert res.status_code == 400
    assert User.objects.filter(id=root.id).exists()


def test_no_puede_desactivar_usuario_de_sistema(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    root = User.objects.create_user(
        email="root2@gesprecon.test",
        password="R00t-Larga-2026!",
        is_system=True,
    )
    res = api_client.patch(
        f"/api/iam/users/{root.id}/",
        {"is_active": False},
        format="json",
        **headers,
    )
    assert res.status_code == 400
    root.refresh_from_db()
    assert root.is_active is True


def test_email_duplicado_devuelve_400(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.post(
        "/api/iam/users/",
        {
            "email": user.email,  # ya existe
            "password": "Otra-Pass-Suficiente-Larga-2026!",
        },
        format="json",
        **headers,
    )
    assert res.status_code == 400


# ---------------------------------------------------------------------------
# set-password
# ---------------------------------------------------------------------------

def test_set_password(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.post(
        f"/api/iam/users/{user.id}/set-password/",
        {"new_password": "NUEVA-P4ss-Larga-2026!"},
        format="json",
        **headers,
    )
    assert res.status_code == 204
    user.refresh_from_db()
    assert user.check_password("NUEVA-P4ss-Larga-2026!")
    assert user.updated_by_id == admin_user.id


def test_set_password_rechaza_muy_corta(api_client, admin_user, user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.post(
        f"/api/iam/users/{user.id}/set-password/",
        {"new_password": "abc"},
        format="json",
        **headers,
    )
    assert res.status_code == 400


# ---------------------------------------------------------------------------
# Listar / scopes
# ---------------------------------------------------------------------------

def test_listar_usuarios_requiere_scope(api_client, user, auth_headers):
    headers = auth_headers(user.email, "P4ssw0rd-Secreto!")  # sin iam.read
    res = api_client.get("/api/iam/users/", **headers)
    assert res.status_code == 403


def test_listar_usuarios_con_iam_read(api_client, admin_user, auth_headers):
    headers = auth_headers(admin_user.email, "P4ssw0rd-Admin-2026!")
    res = api_client.get("/api/iam/users/", **headers)
    assert res.status_code == 200


# ---------------------------------------------------------------------------
# Login / last_login_at / inactivo
# ---------------------------------------------------------------------------

def test_login_actualiza_last_login_at(api_client, user):
    assert user.last_login_at is None
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    assert res.status_code == 200
    user.refresh_from_db()
    assert user.last_login_at is not None


def test_usuario_inactivo_no_puede_loguear(api_client, user):
    user.is_active = False
    user.save(update_fields=["is_active"])
    res = api_client.post(
        reverse("authn:login"),
        {"email": user.email, "password": "P4ssw0rd-Secreto!"},
        format="json",
    )
    assert res.status_code == 401
