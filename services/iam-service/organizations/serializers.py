"""Serializers DRF para Organization y OrganizationUser."""

from __future__ import annotations

from rest_framework import serializers

from organizations.models import (
    Organization,
    OrganizationUser,
    OrganizationUserStatus,
)
from users.models import User


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = (
            "id", "nombre", "nit", "schema_name", "domain",
            "status", "is_active",
            "created_at", "updated_at", "deleted_at",
            "created_by", "updated_by",
        )
        read_only_fields = (
            "id", "is_active",
            "created_at", "updated_at", "deleted_at",
            "created_by", "updated_by",
        )

    def validate_schema_name(self, value: str) -> str:
        return value.lower()

    def validate_domain(self, value: str) -> str:
        return value.lower()

    def update(self, instance: Organization, validated_data: dict) -> Organization:
        # schema_name es inmutable tras la creación.
        new_schema = validated_data.pop("schema_name", None)
        if new_schema and new_schema != instance.schema_name:
            raise serializers.ValidationError(
                {"schema_name": "schema_name no se puede modificar después de creado."}
            )
        return super().update(instance, validated_data)


class AssignUserSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    org_role = serializers.CharField(max_length=64, required=False, allow_blank=True)

    def validate_user_id(self, value):
        if not User.objects.filter(id=value).exists():
            raise serializers.ValidationError("Usuario no encontrado.")
        return value


class OrganizationUserReadSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)
    organization_schema = serializers.CharField(
        source="organization.schema_name", read_only=True,
    )

    class Meta:
        model = OrganizationUser
        fields = (
            "id", "organization", "organization_schema",
            "user", "user_email", "org_role", "status", "assigned_at",
        )
        read_only_fields = ("id", "assigned_at")
