"""Authentication DRF — JWT RS256 validado contra JWKS remoto."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from typing import Any

import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

from .jwks_cache import JWKSFetchError, get_jwks_cache

logger = logging.getLogger(__name__)


@dataclass
class RemoteUser:
    id: uuid.UUID
    tenant_id: uuid.UUID | None
    email: str
    scopes: list[str] = field(default_factory=list)
    is_authenticated: bool = True
    is_anonymous: bool = False
    is_staff: bool = False
    is_superuser: bool = False

    @property
    def pk(self) -> uuid.UUID:
        return self.id

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes


class RemoteJWTAuthentication(BaseAuthentication):
    """Valida `Authorization: Bearer <jwt>` con JWKS público de iam-service."""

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
            public_key = get_jwks_cache().get_key(kid)
        except JWKSFetchError as exc:
            raise AuthenticationFailed("No se pudo verificar la firma.") from exc

        try:
            payload = jwt.decode(
                token,
                public_key,
                algorithms=["RS256"],
                issuer=settings.JWT_ISSUER,
                audience=settings.JWT_AUDIENCE,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationFailed("Token expirado.") from exc
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(f"JWT inválido: {exc}") from exc

        return (_build_remote_user(payload), payload)

    def authenticate_header(self, _request: Request) -> str:
        return f'{self.keyword} realm="contabilidad-service"'

    def _extract_token(self, request: Request) -> str | None:
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if header.startswith(f"{self.keyword} "):
            return header[len(self.keyword) + 1:].strip()
        return None


def _build_remote_user(payload: dict[str, Any]) -> RemoteUser:
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise AuthenticationFailed("Claim `sub` ausente o inválido.") from exc

    tenant_raw = payload.get("tenant_id")
    tenant_id: uuid.UUID | None = None
    if tenant_raw:
        try:
            tenant_id = uuid.UUID(str(tenant_raw))
        except (ValueError, TypeError) as exc:
            raise AuthenticationFailed("Claim `tenant_id` inválido.") from exc

    scopes = payload.get("scopes") or []
    if isinstance(scopes, str):
        scopes = scopes.split()
    return RemoteUser(
        id=user_id,
        tenant_id=tenant_id,
        email=payload.get("email", ""),
        scopes=list(scopes),
    )
