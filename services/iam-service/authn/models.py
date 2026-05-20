"""RefreshToken — registro persistente de refresh tokens emitidos.

El access token NO se persiste (es self-contained vía JWT RS256). El refresh
token sí: permite revocar sesiones individuales sin invalidar la JWKS.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class RefreshToken(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="refresh_tokens",
    )

    # jti = JWT ID; coincide con la claim ``jti`` del refresh token emitido.
    jti = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)

    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    # Trazabilidad para auditoría.
    client_ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True, default="")

    # Encadenamiento de rotación: si se rota, este apunta al token padre.
    replaced_by = models.OneToOneField(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replaces",
    )

    class Meta:
        db_table = "iam_refresh_token"
        indexes = [
            models.Index(fields=["user", "revoked_at"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self) -> str:
        return f"refresh:{self.jti}"

    @property
    def is_active(self) -> bool:
        from django.utils import timezone

        return self.revoked_at is None and self.expires_at > timezone.now()
