"""Serializers DRF para User.

Política:
- ``password`` solo se acepta en ``POST /users/`` (alta). Para cambiarla
  después → ``POST /users/{id}/set-password/``.
- ``email`` no puede chocar con otro usuario (unique al nivel de modelo,
  pero el serializer da un mensaje 400 amable).
- ``last_login_at`` y la auditoría son read-only desde la API.
"""

from __future__ import annotations

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from users.models import User


COMMON_READ_ONLY = (
    "id", "is_system", "last_login_at",
    "created_at", "updated_at", "created_by", "updated_by",
)


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=10, trim_whitespace=False)

    class Meta:
        model = User
        fields = (
            "id", "email", "password", "tenant_id",
            "nombres", "apellidos", "metadata",
            "is_active", "is_staff",
            "last_login_at", "created_at", "updated_at",
            "created_by", "updated_by", "is_system",
        )
        read_only_fields = COMMON_READ_ONLY

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data: dict) -> User:
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """Para PUT/PATCH — no expone password ni is_system."""

    class Meta:
        model = User
        fields = (
            "id", "email", "tenant_id",
            "nombres", "apellidos", "metadata",
            "is_active", "is_staff",
            "last_login_at", "created_at", "updated_at",
            "created_by", "updated_by", "is_system",
        )
        read_only_fields = COMMON_READ_ONLY

    def validate_is_active(self, value: bool) -> bool:
        if self.instance and self.instance.is_system and value is False:
            raise serializers.ValidationError(
                "No se puede desactivar un usuario de sistema."
            )
        return value


class SetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(min_length=10, trim_whitespace=False)

    def validate_new_password(self, value: str) -> str:
        validate_password(value)
        return value
