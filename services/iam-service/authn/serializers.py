"""Serializers DRF para los endpoints de autenticación."""

from __future__ import annotations

from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class RefreshSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(trim_whitespace=True)


class LogoutSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(trim_whitespace=True, required=False)
    all_sessions = serializers.BooleanField(default=False)


class TokenPairResponseSerializer(serializers.Serializer):
    """Solo para documentación OpenAPI."""

    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    token_type = serializers.CharField(default="Bearer")
    expires_in = serializers.IntegerField(help_text="TTL del access en segundos.")
