"""DRF authentication backend que valida JWT RS256 emitidos por este servicio.

Se usa cuando iam-service necesita autorizar llamadas a su propia API
(CRUD de roles/scopes, asignaciones). Para el resto del ecosistema, los
servicios consumidores (core-platform, etc.) validan vía JWKS público.
"""

from __future__ import annotations

import logging
import uuid

import jwt
from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

from jwks.models import JWKSKey
from users.models import User

logger = logging.getLogger(__name__)


class IAMJWTAuthentication(BaseAuthentication):
    """Valida ``Authorization: Bearer <jwt>`` contra la JWKSKey local."""

    keyword = "Bearer"

    def authenticate(self, request: Request):
        token = self._extract_token(request)
        if not token:
            return None

        try:
            unverified = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(f"JWT header inválido: {exc}") from exc

        kid = unverified.get("kid")
        if not kid:
            raise AuthenticationFailed("JWT sin `kid`.")

        try:
            key = JWKSKey.objects.get(kid=kid, retired_at__isnull=True)
        except JWKSKey.DoesNotExist as exc:
            raise AuthenticationFailed("kid desconocido o retirado.") from exc

        try:
            payload = jwt.decode(
                token,
                key.public_key_pem,
                algorithms=["RS256"],
                issuer=settings.JWT_ISSUER,
                audience=settings.JWT_AUDIENCE,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationFailed("Token expirado.") from exc
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(f"JWT inválido: {exc}") from exc

        if payload.get("typ") != "access":
            raise AuthenticationFailed("Se requiere un access token.")

        try:
            user_id = uuid.UUID(str(payload["sub"]))
        except (ValueError, TypeError) as exc:
            raise AuthenticationFailed("Claim `sub` no es UUID.") from exc

        try:
            user = User.objects.get(id=user_id, is_active=True)
        except User.DoesNotExist as exc:
            raise AuthenticationFailed("Usuario no encontrado o inactivo.") from exc

        # Adjuntamos los scopes del JWT para que HasScope los lea de aquí
        # (no de la DB) — el JWT es la fuente de verdad de la sesión.
        user.token_scopes = list(payload.get("scopes") or [])
        return (user, payload)

    def authenticate_header(self, _request: Request) -> str:
        return f'{self.keyword} realm="iam-service"'

    def _extract_token(self, request: Request) -> str | None:
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if header.startswith(f"{self.keyword} "):
            return header[len(self.keyword) + 1:].strip()
        return None


class IAMJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Expone ``IAMJWTAuthentication`` como ``bearer`` JWT en OpenAPI."""

    target_class = IAMJWTAuthentication
    name = "jwtBearer"

    def get_security_definition(self, _auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": (
                "JWT RS256 emitido por `POST /api/iam/auth/login/`. "
                "Validar firma contra `/.well-known/jwks.json` usando el `kid` del header."
            ),
        }
