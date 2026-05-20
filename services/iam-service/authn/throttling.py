"""Throttles para los endpoints sensibles de autenticación."""

from __future__ import annotations

from rest_framework.throttling import AnonRateThrottle


class LoginThrottle(AnonRateThrottle):
    """5 intentos por minuto por IP — protege ``POST /auth/login/``."""

    scope = "login"


class RefreshThrottle(AnonRateThrottle):
    """20 refreshes por minuto por IP — evita stampede de rotación."""

    scope = "refresh"
