"""Helpers compartidos por TestCase Django (no dependen de pytest)."""

from __future__ import annotations

import json
import time
import uuid

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from jwt.algorithms import RSAAlgorithm
import jwt as pyjwt


_KEYPAIR = None  # cache de proceso


def get_test_keypair():
    global _KEYPAIR
    if _KEYPAIR is None:
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        jwk = json.loads(RSAAlgorithm.to_jwk(private_key.public_key()))
        jwk.update({"kid": "test-kid", "use": "sig", "alg": "RS256"})
        _KEYPAIR = (pem, jwk)
    return _KEYPAIR


def inject_jwks_singleton():
    """Reemplaza el singleton del JWKS cache por uno con la clave de test."""
    from core_platform.auth import jwks_cache

    _, jwk = get_test_keypair()
    jwks_cache._singleton = None
    cache_inst = jwks_cache.JWKSCache(jwks_url="http://test-invalid", ttl_seconds=300)
    cache_inst._apply_jwks({"keys": [jwk]})
    cache_inst._fetched_at = time.time()
    jwks_cache._singleton = cache_inst


def make_jwt(
    *,
    sub: str | None = None,
    scopes=None,
    issuer: str | None = None,
    audience: str | None = None,
    kid: str = "test-kid",
    expired: bool = False,
    tenant_id: str | None = None,
    extra: dict | None = None,
) -> str:
    pem, _ = get_test_keypair()
    now = int(time.time())
    payload = {
        "sub": sub or str(uuid.uuid4()),
        "iat": now - 60,
        "exp": (now - 3600) if expired else (now + 3600),
        "iss": issuer if issuer is not None else settings.JWT_ISSUER,
        "aud": audience if audience is not None else settings.JWT_AUDIENCE,
        "scopes": list(scopes or []),
    }
    if tenant_id:
        payload["tenant_id"] = tenant_id
    if extra:
        payload.update(extra)
    return pyjwt.encode(payload, pem, algorithm="RS256", headers={"kid": kid})


def auth_header(token: str, host: str = "public.localhost") -> dict:
    return {"HTTP_AUTHORIZATION": f"Bearer {token}", "HTTP_HOST": host}


def ensure_public_tenant():
    """Asegura tenant `public` + dominio `public.localhost` (idempotente)."""
    from tenants.models import Empresa, EmpresaDomain

    pub, _ = Empresa.objects.get_or_create(
        schema_name="public",
        defaults={
            "nombre": "Public",
            "nit": "000000000-0",
            "tipo": "PUBLICA",
            "departamento": "CUNDINAMARCA",
            "ciudad": "Bogotá",
            "codigo_dane_municipio": "11001",
            "email": "public@gesprecon.local",
        },
    )
    EmpresaDomain.objects.get_or_create(
        domain="public.localhost",
        defaults={"tenant": pub, "is_primary": True},
    )
    return pub
