"""Organization + OrganizationUser.

iam-service es la **fuente de verdad** de las organizaciones (tenants).
core-platform escucha eventos ``iam.tenant.*`` y mantiene su propia copia
proyectada (read-model) sin compartir tablas.

Soft-delete: ``deleted_at`` marca eliminación lógica. Los registros borrados
quedan en DB para auditoría y para evitar reciclar ``schema_name``/``domain``.
"""

from __future__ import annotations

import re
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

SCHEMA_NAME_VALIDATOR = RegexValidator(
    regex=r"^[a-z][a-z0-9_]{0,62}$",
    message="schema_name: minúsculas, dígitos o _; máx. 63; debe empezar con letra.",
)
DOMAIN_VALIDATOR = RegexValidator(
    regex=r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$",
    message="domain inválido (RFC 1035, en minúsculas).",
)
NIT_VALIDATOR = RegexValidator(
    regex=r"^\d{9,12}-\d$",
    message="nit debe tener formato 'NNNNNNNNN-D' (9-12 dígitos + DV).",
)


class OrganizationStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Activo"
    SUSPENDED = "SUSPENDED", "Suspendido"


class OrganizationUserStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Activo"
    INACTIVE = "INACTIVE", "Inactivo"


class Organization(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    nombre = models.CharField(max_length=200)
    nit = models.CharField(max_length=20, validators=[NIT_VALIDATOR])
    schema_name = models.CharField(
        max_length=63, unique=True, validators=[SCHEMA_NAME_VALIDATOR],
    )
    domain = models.CharField(max_length=253, unique=True, validators=[DOMAIN_VALIDATOR])

    status = models.CharField(
        max_length=16,
        choices=OrganizationStatus.choices,
        default=OrganizationStatus.ACTIVE,
    )
    # Conserva is_active como atajo legible (status == ACTIVE).
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="organizations_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="organizations_updated",
    )

    class Meta:
        db_table = "iam_organization"
        ordering = ("nombre",)
        indexes = [
            models.Index(fields=["deleted_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.schema_name})"

    def clean(self):
        # Normalizamos schema_name/domain a minúsculas antes de validar.
        if self.schema_name:
            self.schema_name = self.schema_name.lower()
        if self.domain:
            self.domain = self.domain.lower()
        super().clean()


class OrganizationUser(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="organization_memberships",
    )

    # Placeholder de rol intra-organización (B7+ migra a FK a roles.Role
    # cuando el modelo de permisos por-tenant esté listo).
    org_role = models.CharField(max_length=64, blank=True, default="")

    status = models.CharField(
        max_length=16,
        choices=OrganizationUserStatus.choices,
        default=OrganizationUserStatus.ACTIVE,
    )

    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="organization_assignments_made",
    )

    class Meta:
        db_table = "iam_organization_user"
        constraints = [
            models.UniqueConstraint(
                fields=("organization", "user"),
                name="uniq_organization_user",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user_id}@{self.organization_id}"
