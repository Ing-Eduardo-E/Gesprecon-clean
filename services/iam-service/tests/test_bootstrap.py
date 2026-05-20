"""Tests F3.0 — `python manage.py bootstrap_ecosystem`."""

from __future__ import annotations

from io import StringIO

import pytest
from django.core.management import call_command

from iam_outbox.models import Outbox
from jwks.models import JWKSKey
from organizations.models import (
    Organization,
    OrganizationUser,
    OrganizationUserStatus,
)
from roles.models import Role, RoleScope, Scope, UserRole
from users.models import User

pytestmark = pytest.mark.django_db


def _run() -> str:
    out = StringIO()
    call_command("bootstrap_ecosystem", "--quiet", stdout=out)
    return out.getvalue()


def test_bootstrap_crea_jwks_organization_user_rol_membership():
    JWKSKey.objects.all().delete()   # forzamos ausencia inicial

    _run()

    assert JWKSKey.objects.filter(is_active=True).count() == 1

    org = Organization.objects.get(schema_name="public")
    assert org.is_active is True

    role = Role.objects.get(code="iam.admin")
    assert role.is_system is True
    assert set(RoleScope.objects.filter(role=role).values_list("scope__code", flat=True)) == \
        {"iam.admin", "iam.read"}
    assert Scope.objects.get(code="iam.admin").is_system is True

    user = User.objects.get(email="root@gesprecon.local")
    assert user.is_system is True
    assert user.is_staff is True
    assert user.tenant_id == org.id
    assert UserRole.objects.filter(user=user, role=role).exists()

    membership = OrganizationUser.objects.get(organization=org, user=user)
    assert membership.status == OrganizationUserStatus.ACTIVE


def test_bootstrap_emite_evento_iam_tenant_created_solo_en_primera_corrida():
    JWKSKey.objects.all().delete()
    _run()
    eventos = Outbox.objects.filter(event_type="iam.tenant.created.v1")
    assert eventos.count() == 1
    ev = eventos.first()
    assert ev.payload["schema_name"] == "public"
    assert ev.payload["nombre"]
    assert ev.payload["nit"]


def test_bootstrap_idempotente_no_duplica_filas():
    _run()
    _run()
    _run()

    assert Organization.objects.filter(schema_name="public").count() == 1
    assert User.objects.filter(email="root@gesprecon.local").count() == 1
    assert Role.objects.filter(code="iam.admin").count() == 1
    # Solo el primer run emite el evento.
    assert Outbox.objects.filter(event_type="iam.tenant.created.v1").count() == 1
    # Una sola JWKS activa.
    assert JWKSKey.objects.filter(is_active=True).count() == 1


def test_bootstrap_respeta_env_overrides(monkeypatch):
    monkeypatch.setenv("ROOT_EMAIL", "ceo@gesprecon.local")
    monkeypatch.setenv("ROOT_NOMBRE", "Gesprecon CEO")
    monkeypatch.setenv("ROOT_NIT", "899999999-9")
    monkeypatch.setenv("ROOT_DOMAIN", "ceo.gesprecon.local")
    monkeypatch.setenv("ROOT_PASSWORD", "OtRa-P4ss-Larga-CEO!")

    _run()

    org = Organization.objects.get(schema_name="public")
    assert org.nombre == "Gesprecon CEO"
    assert org.nit == "899999999-9"
    assert org.domain == "ceo.gesprecon.local"

    user = User.objects.get(email="ceo@gesprecon.local")
    assert user.check_password("OtRa-P4ss-Larga-CEO!")
