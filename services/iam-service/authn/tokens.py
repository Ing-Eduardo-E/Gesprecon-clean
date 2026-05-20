"""Servicio de emisión y validación de JWT RS256.

Tipos de token:
- ``access`` — self-contained, no se persiste. Verificado por core-platform
  contra el JWKS expuesto por iam-service. TTL corto.
- ``refresh`` — JWT firmado igual que el access pero su ``jti`` se persiste
  en ``RefreshToken``. Para revocar / rotar miramos el row, NO solo el JWT.

Claims comunes (RFC 7519):
    iss, aud, sub, iat, nbf, exp, jti
Claims propios:
    typ        — "access" | "refresh"
    tenant_id  — UUID del tenant del usuario (puede ser null para superadmin)
    email      — conveniencia para logs/UI; no es identidad
    scopes     — lista de códigos de rol (``UserRole.role.code``)

El header siempre lleva ``kid`` para que el validador (core-platform) sepa
qué clave pública usar al verificar.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Any

import jwt
from django.conf import settings
from django.utils import timezone

from authn.models import RefreshToken
from jwks.models import JWKSKey
from jwks.services import get_active_signing_key
from users.models import User

logger = logging.getLogger(__name__)


TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"


class TokenError(Exception):
    """Error genérico al emitir o validar un token."""


class RefreshTokenInvalid(TokenError):
    """El refresh token no es válido (firma, expirado, revocado o desconocido)."""


@dataclass(frozen=True)
class IssuedToken:
    jwt: str
    claims: dict[str, Any]


@dataclass(frozen=True)
class IssuedRefreshToken(IssuedToken):
    jti: uuid.UUID
    expires_at: datetime


# ---------------------------------------------------------------------------
# Claims helpers
# ---------------------------------------------------------------------------

def _user_scopes(user: User) -> list[str]:
    """Scopes efectivos del usuario (unión de scopes de sus roles)."""
    return user.effective_scopes()


def _base_claims(user: User, typ: str, ttl_seconds: int, jti: uuid.UUID) -> dict[str, Any]:
    now = datetime.now(tz=dt_timezone.utc)
    expires = now + timedelta(seconds=ttl_seconds)
    claims = {
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "sub": str(user.id),
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int(expires.timestamp()),
        "jti": str(jti),
        "typ": typ,
        "tenant_id": str(user.tenant_id) if user.tenant_id else None,
        "email": user.email,
    }
    # El refresh NO carga scopes: tras refrescar, el access nuevo los recalcula
    # (permite que cambios de scopes hagan efecto en ≤ TTL del access).
    if typ == TOKEN_TYPE_ACCESS:
        claims["scopes"] = _user_scopes(user)
    return claims


def _sign(claims: dict[str, Any], key: JWKSKey) -> str:
    return jwt.encode(
        claims,
        key.private_key_pem,
        algorithm=key.alg,
        headers={"kid": key.kid, "typ": "JWT"},
    )


# ---------------------------------------------------------------------------
# Emisión
# ---------------------------------------------------------------------------

def issue_access_token(user: User) -> IssuedToken:
    """Emite un access token JWT firmado con la clave activa."""
    key = get_active_signing_key()
    jti = uuid.uuid4()
    claims = _base_claims(
        user,
        typ=TOKEN_TYPE_ACCESS,
        ttl_seconds=settings.JWT_ACCESS_TTL_SECONDS,
        jti=jti,
    )
    return IssuedToken(jwt=_sign(claims, key), claims=claims)


def issue_refresh_token(
    user: User,
    *,
    client_ip: str | None = None,
    user_agent: str = "",
    replaces: RefreshToken | None = None,
) -> IssuedRefreshToken:
    """Emite un refresh token y lo persiste en ``RefreshToken``.

    Si ``replaces`` viene dado, el row del padre queda apuntando al nuevo vía
    ``replaced_by`` (rotación encadenada).
    """
    key = get_active_signing_key()
    jti = uuid.uuid4()
    claims = _base_claims(
        user,
        typ=TOKEN_TYPE_REFRESH,
        ttl_seconds=settings.JWT_REFRESH_TTL_SECONDS,
        jti=jti,
    )
    token = _sign(claims, key)

    expires_at = timezone.make_aware(
        datetime.fromtimestamp(claims["exp"]),
        timezone=dt_timezone.utc,
    )

    row = RefreshToken.objects.create(
        user=user,
        jti=jti,
        expires_at=expires_at,
        client_ip=client_ip,
        user_agent=(user_agent or "")[:512],
    )

    if replaces is not None and replaces.replaced_by_id is None:
        replaces.replaced_by = row
        replaces.revoked_at = replaces.revoked_at or timezone.now()
        replaces.save(update_fields=["replaced_by", "revoked_at"])

    return IssuedRefreshToken(
        jwt=token,
        claims=claims,
        jti=jti,
        expires_at=expires_at,
    )


# ---------------------------------------------------------------------------
# Validación de refresh
# ---------------------------------------------------------------------------

def _public_key_for(kid: str) -> str:
    try:
        return JWKSKey.objects.get(kid=kid, retired_at__isnull=True).public_key_pem
    except JWKSKey.DoesNotExist as exc:
        raise RefreshTokenInvalid(f"kid desconocido o retirado: {kid}") from exc


def decode_and_validate_refresh(token: str) -> tuple[RefreshToken, dict[str, Any]]:
    """Verifica firma, claims y estado del refresh token.

    Devuelve la fila ``RefreshToken`` viva y los claims. Lanza
    ``RefreshTokenInvalid`` ante cualquier problema.
    """
    try:
        unverified = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise RefreshTokenInvalid("header JWT inválido") from exc

    kid = unverified.get("kid")
    if not kid:
        raise RefreshTokenInvalid("falta `kid` en header")

    public_key = _public_key_for(kid)

    try:
        claims = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"require": ["exp", "iat", "iss", "aud", "jti", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise RefreshTokenInvalid("refresh token expirado") from exc
    except jwt.PyJWTError as exc:
        raise RefreshTokenInvalid(f"refresh token inválido: {exc}") from exc

    if claims.get("typ") != TOKEN_TYPE_REFRESH:
        raise RefreshTokenInvalid("tipo de token incorrecto (se esperaba 'refresh')")

    try:
        row = RefreshToken.objects.select_related("user").get(jti=claims["jti"])
    except RefreshToken.DoesNotExist as exc:
        raise RefreshTokenInvalid("refresh token no registrado") from exc

    if not row.is_active:
        raise RefreshTokenInvalid("refresh token revocado o expirado")

    if str(row.user_id) != claims["sub"]:
        raise RefreshTokenInvalid("sub del JWT no coincide con el dueño del refresh")

    return row, claims
