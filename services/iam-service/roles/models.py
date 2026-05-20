"""Role + UserRole + Scope + RoleScope.

Modelo de autorización:
- ``Role`` agrupa scopes; se asigna a un usuario vía ``UserRole``.
- ``Scope`` es la unidad atómica de permiso (ej. ``presupuesto.editor``).
- ``RoleScope`` es la N:N entre roles y scopes.
- Los scopes efectivos de un usuario son la unión de los scopes de todos
  sus roles asignados (ver ``users.User.effective_scopes``).
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

CODE_VALIDATOR = RegexValidator(
    regex=r"^[a-z][a-z0-9_.-]*$",
    message="Solo minúsculas, dígitos, '.', '_', '-' y debe empezar con letra.",
)


class Scope(models.Model):
    """Permiso atómico — convención ``modulo.accion`` (kebab para acción)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    code = models.CharField(unique=True, max_length=100, validators=[CODE_VALIDATOR])
    name = models.CharField(unique=True, max_length=120)
    description = models.TextField(blank=True, default="")
    is_system = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "iam_scope"
        ordering = ("code",)

    def __str__(self) -> str:
        return self.code


class Role(models.Model):
    """Rol del sistema. `code` es un slug estable (ej. ``presupuesto.editor``);
    `name` es la etiqueta humana. ``is_system=True`` impide eliminación."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    code = models.CharField(unique=True, max_length=100, validators=[CODE_VALIDATOR])
    name = models.CharField(unique=True, max_length=120)
    description = models.TextField(blank=True, default="")
    is_system = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "iam_role"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.code


class UserRole(models.Model):
    """Asignación de rol a usuario. Unicidad por (user, role)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="user_roles",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name="user_assignments",
    )

    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="role_assignments_made",
    )

    class Meta:
        db_table = "iam_user_role"
        constraints = [
            models.UniqueConstraint(fields=("user", "role"), name="uniq_user_role"),
        ]

    def __str__(self) -> str:
        return f"{self.user_id}→{self.role_id}"


class RoleScope(models.Model):
    """Asignación scope→rol. Unicidad por (role, scope)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="role_scopes",
    )
    scope = models.ForeignKey(
        Scope,
        on_delete=models.PROTECT,
        related_name="role_assignments",
    )

    granted_at = models.DateTimeField(auto_now_add=True)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scope_grants_made",
    )

    class Meta:
        db_table = "iam_role_scope"
        constraints = [
            models.UniqueConstraint(fields=("role", "scope"), name="uniq_role_scope"),
        ]

    def __str__(self) -> str:
        return f"{self.role_id}→{self.scope_id}"
