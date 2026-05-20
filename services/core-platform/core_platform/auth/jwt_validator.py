"""Validador de JWT RS256 — core-platform.

Acepta token vía:
- Header `Authorization: Bearer <jwt>`
- Cookie HttpOnly `access_token` (preferido en navegador)

Verificaciones:
- Firma RS256 contra clave pública JWKS de iam-service (cacheada).
- Claims estándar: `exp`, `iat`, `nbf`, `iss`, `aud`.
- Header `kid` requerido y debe existir en JWKS.

Devuelve `(RemoteUser, payload)`. `RemoteUser` es un stub con campos comunes
(`id`, `tenant_id`, `email`, `rol`, `scopes`). NO consulta DB de Django auth —
iam-service es la fuente de verdad.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from typing import Any

import jwt
from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

from .jwks_cache import JWKSFetchError, get_jwks_cache

logger = logging.getLogger(__name__)


@dataclass
class RemoteUser:
    """Usuario inferido del JWT — NO existe en `auth.User` local."""

    id: uuid.UUID
    tenant_id: uuid.UUID | None
    email: str
    rol: str
    scopes: list[str] = field(default_factory=list)
    is_authenticated: bool = True
    is_anonymous: bool = False
    is_staff: bool = False
    is_superuser: bool = False

    @property
    def pk(self) -> uuid.UUID:
        return self.id

    def __str__(self) -> str:
        return f"RemoteUser({self.email})"

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes

    def has_any_scope(self, *scopes: str) -> bool:
        return any(s in self.scopes for s in scopes)


class JWTAuthentication(BaseAuthentication):
    """DRF authentication class — JWT RS256 con JWKS remoto."""

    keyword = "Bearer"
    cookie_name = "access_token"

    def authenticate(self, request: Request):
        token = self._extract_token(request)
        if not token:
            return None  # otros backends pueden intentar; DRF eventualmente 401

        try:
            unverified_header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(f"JWT header inválido: {exc}") from exc

        kid = unverified_header.get("kid")
        if not kid:
            raise AuthenticationFailed("JWT sin `kid` en header — rotación de claves obligatoria.")

        try:
            public_key = get_jwks_cache().get_key(kid)
        except JWKSFetchError as exc:
            logger.error("No se pudo obtener clave JWKS para kid=%s: %s", kid, exc)
            raise AuthenticationFailed("No se pudo verificar la firma del token.") from exc

        try:
            payload = jwt.decode(
                token,
                public_key,
                algorithms=["RS256"],
                issuer=settings.JWT_ISSUER,
                audience=settings.JWT_AUDIENCE,
                options={"require": ["exp", "iat", "iss", "aud"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationFailed("Token expirado.") from exc
        except jwt.InvalidAudienceError as exc:
            raise AuthenticationFailed("Audience inválida.") from exc
        except jwt.InvalidIssuerError as exc:
            raise AuthenticationFailed("Issuer inválido.") from exc
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(f"JWT inválido: {exc}") from exc

        user = _build_remote_user(payload)
        return (user, payload)

    def authenticate_header(self, _request: Request) -> str:
        return f'{self.keyword} realm="core-platform"'

    # ---- helpers ----
    def _extract_token(self, request: Request) -> str | None:
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if header.startswith(f"{self.keyword} "):
            return header[len(self.keyword) + 1:].strip()
        # Cookie HttpOnly fallback
        return request.COOKIES.get(self.cookie_name)


def _build_remote_user(payload: dict[str, Any]) -> RemoteUser:
    sub = payload.get("sub")
    if not sub:
        raise AuthenticationFailed("JWT sin claim `sub`.")
    try:
        user_id = uuid.UUID(str(sub))
    except (ValueError, TypeError) as exc:
        raise AuthenticationFailed("Claim `sub` no es UUID válido.") from exc

    tenant_id_raw = payload.get("tenant_id")
    tenant_id: uuid.UUID | None = None
    if tenant_id_raw:
        try:
            tenant_id = uuid.UUID(str(tenant_id_raw))
        except (ValueError, TypeError) as exc:
            raise AuthenticationFailed("Claim `tenant_id` no es UUID válido.") from exc

    scopes = payload.get("scopes") or []
    if isinstance(scopes, str):
        scopes = scopes.split()

    return RemoteUser(
        id=user_id,
        tenant_id=tenant_id,
        email=payload.get("email", ""),
        rol=payload.get("rol", ""),
        scopes=list(scopes),
        is_superuser=bool(payload.get("is_superuser", False)),
        is_staff=bool(payload.get("is_staff", False)),
    )


class JWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Registra `JWTAuthentication` en OpenAPI como bearer + cookie HttpOnly.

    Nombres únicos (`jwtBearer`, `jwtAccessCookie`) para evitar colisión con
    el `cookieAuth` por defecto de `SessionAuthentication`.
    """

    target_class = JWTAuthentication
    name = ["jwtBearer", "jwtAccessCookie"]

    def get_security_definition(self, _auto_schema):
        return [
            {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
            {"type": "apiKey", "in": "cookie", "name": "access_token"},
        ]
