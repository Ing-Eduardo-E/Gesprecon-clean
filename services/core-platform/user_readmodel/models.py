"""``UserRead`` — proyección read-only de usuarios.

Mantiene una copia local de los usuarios relevantes para core-platform.
Construida exclusivamente desde eventos:
- ``core.user.updated.v1`` (mientras el monolito aún emite)
- ``iam.user.updated.v1`` (futuro: iam-service como única fuente)

NO se escribe desde controllers/use-cases — solo desde ``core_consumer``.
La tabla legada del monolito (`auth_user`) no se toca aquí.
"""

from __future__ import annotations

import uuid

from django.db import models


class UserRead(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    email = models.EmailField(max_length=254, unique=True)
    nombres = models.CharField(max_length=100, blank=True, default="")
    apellidos = models.CharField(max_length=100, blank=True, default="")
    nombre_completo = models.CharField(max_length=200, blank=True, default="")

    tenant_id = models.UUIDField(null=True, blank=True, db_index=True)

    is_active = models.BooleanField(default=True)

    # Timestamp del último evento aplicado (no del momento de creación local).
    last_sync_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "core_user_read"
        ordering = ("email",)
        indexes = [
            models.Index(fields=["tenant_id", "is_active"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self) -> str:
        return self.email
