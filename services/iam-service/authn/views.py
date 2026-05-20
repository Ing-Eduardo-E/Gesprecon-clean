"""APIViews de autenticación.

Endpoints expuestos:
    POST /auth/login/    — credenciales → (access, refresh)
    POST /auth/refresh/  — refresh → nuevo access (+ rotación del refresh)
    POST /auth/logout/   — revoca refresh (o todas las sesiones del usuario)
    POST /auth/jwks/rotate/   — admin/staff: rota la clave activa

El emisor de tokens vive en ``authn/tokens.py``; estas vistas solo orquestan
serialización, throttling y construcción de la respuesta JSON.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.contrib.auth import authenticate
from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from authn.models import RefreshToken
from authn.serializers import (
    LoginSerializer,
    LogoutSerializer,
    RefreshSerializer,
    TokenPairResponseSerializer,
)
from authn.throttling import LoginThrottle, RefreshThrottle
from authn.tokens import (
    RefreshTokenInvalid,
    decode_and_validate_refresh,
    issue_access_token,
    issue_refresh_token,
)
from jwks.services import rotate_active_key

logger = logging.getLogger(__name__)


def _client_ip(request: Request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip() or None
    return request.META.get("REMOTE_ADDR") or None


def _build_token_pair_response(user, request: Request, *, replaces=None) -> Response:
    access = issue_access_token(user)
    refresh = issue_refresh_token(
        user,
        client_ip=_client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", ""),
        replaces=replaces,
    )
    return Response(
        {
            "access_token": access.jwt,
            "refresh_token": refresh.jwt,
            "token_type": "Bearer",
            "expires_in": settings.JWT_ACCESS_TTL_SECONDS,
        },
        status=status.HTTP_200_OK,
    )


class LoginView(APIView):
    """``POST /auth/login/`` — emite el par (access, refresh)."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    @extend_schema(
        summary="Login con email + password",
        description=(
            "Verifica credenciales y emite un par `(access_token, refresh_token)` JWT RS256. "
            "El header del JWT incluye `kid` para que el consumidor seleccione la clave "
            "pública correspondiente en `/.well-known/jwks.json`. "
            "Throttling: 5 intentos/min por IP."
        ),
        request=LoginSerializer,
        responses={
            200: OpenApiResponse(
                response=TokenPairResponseSerializer,
                description="Login exitoso — par de tokens emitido.",
            ),
            401: OpenApiResponse(description="Credenciales inválidas o usuario inactivo."),
            429: OpenApiResponse(description="Throttling — demasiados intentos."),
        },
        examples=[
            OpenApiExample(
                "Login estándar",
                request_only=True,
                value={"email": "eduardo@gesprecon.local", "password": "P4ssw0rd-Larga-2026!"},
            ),
            OpenApiExample(
                "Respuesta exitosa",
                response_only=True,
                value={
                    "access_token": "eyJhbGciOiJSUzI1NiIsImtpZCI6IlRXX2h0Uk...",
                    "refresh_token": "eyJhbGciOiJSUzI1NiIsImtpZCI6IlRXX2h0Uk...",
                    "token_type": "Bearer",
                    "expires_in": 900,
                },
            ),
        ],
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        user = authenticate(
            request,
            username=ser.validated_data["email"],
            password=ser.validated_data["password"],
        )
        if user is None or not user.is_active:
            logger.info(
                "login failed email=%s ip=%s",
                ser.validated_data["email"],
                _client_ip(request),
            )
            return Response(
                {"detail": "Credenciales inválidas."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        with transaction.atomic():
            user.last_login_at = timezone.now()
            user.save(update_fields=["last_login_at"])

        logger.info("login ok user_id=%s ip=%s", user.id, _client_ip(request))
        return _build_token_pair_response(user, request)


class RefreshView(APIView):
    """``POST /auth/refresh/`` — rota el refresh y emite un nuevo access."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [RefreshThrottle]

    @extend_schema(
        summary="Rotar refresh_token y obtener nuevo access_token",
        description=(
            "Verifica el `refresh_token`, lo marca como rotado (encadenado con "
            "`replaced_by`) y emite un par nuevo. El refresh viejo queda revocado."
        ),
        request=RefreshSerializer,
        responses={
            200: OpenApiResponse(response=TokenPairResponseSerializer),
            401: OpenApiResponse(description="Refresh inválido, expirado o revocado."),
        },
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        ser = RefreshSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            row, _claims = decode_and_validate_refresh(ser.validated_data["refresh_token"])
        except RefreshTokenInvalid as exc:
            logger.info("refresh rejected: %s", exc)
            return Response(
                {"detail": "Refresh token inválido."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user = row.user
        if not user.is_active:
            return Response(
                {"detail": "Usuario inactivo."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return _build_token_pair_response(user, request, replaces=row)


class LogoutView(APIView):
    """``POST /auth/logout/`` — revoca un refresh (o todos los del usuario)."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Logout — revocar refresh_token",
        description=(
            "Revoca el refresh recibido. Si `all_sessions=true`, revoca todos los "
            "refresh activos del usuario dueño. Idempotente: si el token ya no es "
            "válido la respuesta sigue siendo 204."
        ),
        request=LogoutSerializer,
        responses={
            204: OpenApiResponse(description="Refresh revocado (o no existía ya)."),
            400: OpenApiResponse(description="Falta `refresh_token` en el body."),
        },
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        ser = LogoutSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        token = ser.validated_data.get("refresh_token")
        if not token:
            return Response(
                {"detail": "Se requiere refresh_token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            row, _claims = decode_and_validate_refresh(token)
        except RefreshTokenInvalid:
            # Logout es idempotente: no revelamos si el token existía.
            return Response(status=status.HTTP_204_NO_CONTENT)

        now = timezone.now()
        if ser.validated_data.get("all_sessions"):
            RefreshToken.objects.filter(
                user=row.user, revoked_at__isnull=True,
            ).update(revoked_at=now)
        else:
            row.revoked_at = now
            row.save(update_fields=["revoked_at"])

        return Response(status=status.HTTP_204_NO_CONTENT)


class RotateJWKSView(APIView):
    """``POST /auth/jwks/rotate/`` — rota la clave activa (solo staff)."""

    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Rotar la clave activa de firma JWT (admin)",
        description=(
            "Genera un nuevo par RSA 2048 y lo marca como `is_active`. La clave "
            "anterior queda como *previous* (sigue publicada en JWKS para validar "
            "tokens ya emitidos). Requiere sesión de staff Django."
        ),
        request=None,
        responses={
            200: OpenApiResponse(description="Clave rotada. Respuesta: `{kid, alg, activated_at}`."),
            403: OpenApiResponse(description="No autorizado — solo staff."),
        },
        tags=["auth"],
    )
    def post(self, _request: Request) -> Response:
        key = rotate_active_key()
        return Response(
            {
                "kid": key.kid,
                "alg": key.alg,
                "activated_at": key.activated_at.isoformat() if key.activated_at else None,
            },
            status=status.HTTP_200_OK,
        )
