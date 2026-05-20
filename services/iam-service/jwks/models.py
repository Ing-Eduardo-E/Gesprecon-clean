"""JWKSKey — par de claves RS256 para firmar JWTs.

Estado de rotación:
    - ``is_active=True``  → clave usada para firmar nuevos JWT (solo una a la vez).
    - ``is_active=False`` y ``retired_at IS NULL`` → clave previa aún publicada
      en ``/.well-known/jwks.json`` para validar tokens emitidos antes de la rotación.
    - ``retired_at IS NOT NULL`` → clave retirada, ya no se publica en JWKS.

B5 introduce el comando ``rotate_jwks`` y el cifrado en reposo del private_key_pem.
"""

from __future__ import annotations

from django.db import models


class JWKSKey(models.Model):
    # kid = JWT key ID; usado en el header de los JWT firmados con esta clave.
    kid = models.CharField(primary_key=True, max_length=64)

    alg = models.CharField(max_length=10, default="RS256")
    use = models.CharField(max_length=10, default="sig")   # sig | enc

    public_key_pem = models.TextField()
    # ⚠️ B5+: cifrar en reposo (KMS / Fernet); por ahora plano para bootstrap dev.
    private_key_pem = models.TextField()

    is_active = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    activated_at = models.DateTimeField(null=True, blank=True)
    retired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "iam_jwks_key"
        ordering = ("-created_at",)
        constraints = [
            # Solo una clave activa a la vez.
            models.UniqueConstraint(
                fields=("is_active",),
                condition=models.Q(is_active=True),
                name="uniq_jwks_active",
            ),
        ]

    def __str__(self) -> str:
        flag = "active" if self.is_active else ("retired" if self.retired_at else "previous")
        return f"{self.kid} ({self.alg}, {flag})"
