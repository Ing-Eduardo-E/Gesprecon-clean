"""Serializers DRF para Role, Scope y operaciones de asignación."""

from __future__ import annotations

from rest_framework import serializers

from roles.models import Role, RoleScope, Scope, UserRole
from users.models import User


class ScopeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Scope
        fields = ("id", "code", "name", "description", "is_system",
                  "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")


class RoleSerializer(serializers.ModelSerializer):
    scopes = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ("id", "code", "name", "description", "is_system",
                  "scopes", "created_at", "updated_at")
        read_only_fields = ("id", "scopes", "created_at", "updated_at")

    def get_scopes(self, obj: Role) -> list[str]:
        return list(
            obj.role_scopes.select_related("scope")
            .values_list("scope__code", flat=True)
            .order_by("scope__code")
        )


class AssignRoleSerializer(serializers.Serializer):
    """Body de ``POST /roles/{id}/assign/`` y ``/remove/``."""

    user_id = serializers.UUIDField()

    def validate_user_id(self, value):
        if not User.objects.filter(id=value).exists():
            raise serializers.ValidationError("Usuario no encontrado.")
        return value


class RoleScopeMutationSerializer(serializers.Serializer):
    """Body de ``POST /roles/{id}/scopes/add/`` y ``/remove/``."""

    scope_code = serializers.CharField(max_length=100)

    def validate_scope_code(self, value):
        if not Scope.objects.filter(code=value).exists():
            raise serializers.ValidationError("Scope no encontrado.")
        return value


class UserRoleReadSerializer(serializers.ModelSerializer):
    role_code = serializers.CharField(source="role.code", read_only=True)
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = UserRole
        fields = ("id", "user", "user_email", "role", "role_code", "assigned_at")


class RoleScopeReadSerializer(serializers.ModelSerializer):
    role_code = serializers.CharField(source="role.code", read_only=True)
    scope_code = serializers.CharField(source="scope.code", read_only=True)

    class Meta:
        model = RoleScope
        fields = ("id", "role", "role_code", "scope", "scope_code", "granted_at")
