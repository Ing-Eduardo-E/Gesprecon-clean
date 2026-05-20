"""``python manage.py bootstrap_ecosystem`` — provisión inicial del ecosistema.

Idempotente. Operaciones (en orden):
    1. Garantizar una ``JWKSKey`` activa (si no existe, genera la primera).
    2. Crear la ``Organization`` root (``schema_name="public"``) si no existe.
       Emite ``iam.tenant.created.v1`` SOLO si se acaba de crear.
    3. Crear el ``Role`` de sistema ``iam.admin`` + scopes ``iam.admin`` / ``iam.read``.
    4. Crear el usuario root (``is_system=True``) con password de env y asignarle el rol.
    5. Crear la membership ``OrganizationUser`` (root_user, root_org, ACTIVE).

Variables de entorno relevantes:
    ROOT_EMAIL    (default: ``root@gesprecon.local``)
    ROOT_PASSWORD (obligatorio en prod; default dev: ``R00t-Larga-2026!``)
    ROOT_NOMBRE   (default: ``Gesprecon Root``)
    ROOT_NIT      (default: ``900000000-1``)
    ROOT_DOMAIN   (default: ``root.gesprecon.local``)
"""

from __future__ import annotations

import os

from django.core.management.base import BaseCommand
from django.db import transaction

from iam_outbox.publish import enqueue_event
from jwks.services import ensure_active_key
from organizations.models import (
    Organization,
    OrganizationUser,
    OrganizationUserStatus,
)
from roles.models import Role, RoleScope, Scope, UserRole
from users.models import User

ROOT_SCHEMA = "public"
ROOT_ADMIN_SCOPES: tuple[tuple[str, str], ...] = (
    ("iam.admin", "Administrar IAM"),
    ("iam.read", "Leer recursos IAM"),
)


class Command(BaseCommand):
    help = "Provisión inicial del ecosistema (idempotente)."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--quiet", action="store_true",
                            help="Suprimir salida no esencial.")

    def handle(self, *args, **opts) -> None:
        quiet: bool = opts["quiet"]

        def say(msg: str) -> None:
            if not quiet:
                self.stdout.write(msg)

        # 1. JWKS activa.
        key = ensure_active_key()
        say(self.style.SUCCESS(f"[1/5] JWKS activa: kid={key.kid}"))

        # 2/5 ejecutados dentro de una transacción para que el evento outbox
        # quede atado al alta de la organización.
        with transaction.atomic():
            org, org_created = self._ensure_root_org()
            say(self.style.SUCCESS(
                f"[2/5] Organization root: id={org.id} schema={org.schema_name} "
                f"created={org_created}"
            ))

            role, scopes_creados = self._ensure_admin_role()
            say(self.style.SUCCESS(
                f"[3/5] Rol iam.admin id={role.id} scopes_nuevos={scopes_creados}"
            ))

            user, user_created = self._ensure_root_user(org)
            UserRole.objects.get_or_create(user=user, role=role)
            say(self.style.SUCCESS(
                f"[4/5] Usuario root id={user.id} email={user.email} created={user_created}"
            ))

            membership, _ = OrganizationUser.objects.update_or_create(
                organization=org, user=user,
                defaults={"org_role": "root", "status": OrganizationUserStatus.ACTIVE},
            )
            say(self.style.SUCCESS(
                f"[5/5] Membership {membership.id} ({user.email}@{org.schema_name})"
            ))

            if org_created:
                enqueue_event(
                    "iam.tenant.created.v1",
                    {
                        "tenant_id": str(org.id),
                        "schema_name": org.schema_name,
                        "domain": org.domain,
                        "nombre": org.nombre,
                        "nit": org.nit,
                    },
                    tenant_id=org.id,
                )
                say("[evento] iam.tenant.created.v1 encolado en outbox.")
            else:
                say("[evento] Org existente; no se reemite iam.tenant.created.v1.")

        say(self.style.SUCCESS("Bootstrap del ecosistema completado."))

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _ensure_root_org() -> tuple[Organization, bool]:
        defaults = {
            "nombre": os.environ.get("ROOT_NOMBRE", "Gesprecon Root"),
            "nit": os.environ.get("ROOT_NIT", "900000000-1"),
            "domain": os.environ.get("ROOT_DOMAIN", "root.gesprecon.local").lower(),
            "is_active": True,
        }
        return Organization.objects.get_or_create(
            schema_name=ROOT_SCHEMA, defaults=defaults,
        )

    @staticmethod
    def _ensure_admin_role() -> tuple[Role, int]:
        role, _ = Role.objects.get_or_create(
            code="iam.admin",
            defaults={"name": "IAM Admin", "is_system": True},
        )
        scopes_nuevos = 0
        for code, name in ROOT_ADMIN_SCOPES:
            scope, created = Scope.objects.get_or_create(
                code=code, defaults={"name": name, "is_system": True},
            )
            if created:
                scopes_nuevos += 1
            RoleScope.objects.get_or_create(role=role, scope=scope)
        return role, scopes_nuevos

    @staticmethod
    def _ensure_root_user(org: Organization) -> tuple[User, bool]:
        email = os.environ.get("ROOT_EMAIL", "root@gesprecon.local")
        password = os.environ.get("ROOT_PASSWORD", "R00t-Larga-2026!")

        user = User.objects.filter(email=email).first()
        if user is not None:
            return user, False

        user = User.objects.create_user(
            email=email,
            password=password,
            nombres="Root",
            apellidos="Gesprecon",
            tenant_id=org.id,
            is_system=True,
            is_staff=True,
        )
        return user, True
