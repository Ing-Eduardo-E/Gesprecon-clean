"""User custom — UUID PK, email como USERNAME_FIELD, tenant_id libre."""

from __future__ import annotations

import uuid

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra):
        if not email:
            raise ValueError("El email es obligatorio")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email: str, password: str | None = None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        if extra.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    """Usuario del ecosistema Gesprecon.

    `tenant_id` es UUID libre (no FK): iam-service no conoce el catálogo de
    empresas de core-platform; solo arrastra el valor en el JWT como claim.
    `tenant_id = NULL` se reserva para superadmins multi-tenant.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, max_length=254)

    tenant_id = models.UUIDField(null=True, blank=True, db_index=True)

    nombres = models.CharField(max_length=100, blank=True, default="")
    apellidos = models.CharField(max_length=100, blank=True, default="")
    # Conservado por compatibilidad con B1+B2; se rellena automáticamente
    # con "<nombres> <apellidos>" cuando ambos están presentes.
    nombre_completo = models.CharField(max_length=200, blank=True, default="")

    metadata = models.JSONField(default=dict, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)   # acceso al /admin
    # ``is_system=True`` marca usuarios protegidos (no se pueden desactivar
    # ni eliminar, ni mediante self-service). Pensado para cuentas root.
    is_system = models.BooleanField(default=False)

    last_login_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users_created",
    )
    updated_by = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users_updated",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    class Meta:
        db_table = "iam_user"
        indexes = [
            models.Index(fields=["tenant_id", "email"]),
        ]

    def __str__(self) -> str:
        return self.email

    def save(self, *args, **kwargs):
        # Mantener nombre_completo sincronizado con nombres+apellidos.
        if (self.nombres or self.apellidos) and not self.nombre_completo:
            self.nombre_completo = f"{self.nombres} {self.apellidos}".strip()
        super().save(*args, **kwargs)

    def get_full_name(self) -> str:
        return self.nombre_completo or f"{self.nombres} {self.apellidos}".strip() or self.email

    def get_short_name(self) -> str:
        return self.email.split("@", 1)[0]

    def effective_scopes(self) -> list[str]:
        """Unión deduplicada de ``Scope.code`` provenientes de los roles del usuario.

        Importación local para evitar ciclo users↔roles en tiempo de carga.
        """
        from roles.models import Scope  # noqa: PLC0415

        return list(
            Scope.objects.filter(
                role_assignments__role__user_assignments__user_id=self.id,
            )
            .values_list("code", flat=True)
            .order_by("code")
            .distinct()
        )
