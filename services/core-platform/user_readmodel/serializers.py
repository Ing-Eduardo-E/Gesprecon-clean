"""Serializers de proyecciones read-only."""

from __future__ import annotations

from rest_framework import serializers

from tenants.models import Empresa
from user_readmodel.models import UserRead


class UserReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRead
        fields = (
            "id", "email", "nombres", "apellidos", "nombre_completo",
            "tenant_id", "is_active", "last_sync_at",
            "created_at", "updated_at",
        )
        read_only_fields = fields  # toda la proyección es read-only


class TenantReadSerializer(serializers.ModelSerializer):
    """Vista pública de Empresa para el endpoint `/api/core/tenants/`.

    Expone solo lo estrictamente necesario para que otros servicios resuelvan
    `tenant_id → schema_name → domain`. No expone email/teléfono/licencia.
    """

    class Meta:
        model = Empresa
        fields = (
            "id", "schema_name", "nombre", "nit",
            "activa", "created_at", "updated_at",
        )
        read_only_fields = fields
