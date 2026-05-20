"""Pytest fixtures globales — JWT RS256, JWKS singleton override, fakeredis.

Estos fixtures se usan tanto por tests `pytest` puros como por TestCase Django
(via `pytest.fixture(autouse=True)` no aplica a TestCase, pero los helpers
`make_token` / `inject_jwks` se importan directo desde los tests TestCase).
"""

from __future__ import annotations

import json
import time
import uuid

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from jwt.algorithms import RSAAlgorithm


# ---------------------------------------------------------------- key helpers


def _generate_keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    jwk = json.loads(RSAAlgorithm.to_jwk(private_key.public_key()))
    jwk.update({"kid": "test-kid", "use": "sig", "alg": "RS256"})
    return pem, jwk


def inject_jwks(jwk_dict) -> None:
    """Inyecta un JWK en el singleton del cache (evita HTTP)."""
    from core_platform.auth import jwks_cache

    jwks_cache._singleton = None
    cache_inst = jwks_cache.JWKSCache(jwks_url="http://test-invalid", ttl_seconds=300)
    cache_inst._apply_jwks({"keys": [jwk_dict]})
    cache_inst._fetched_at = time.time()
    jwks_cache._singleton = cache_inst


def make_token(
    private_pem: bytes,
    *,
    sub: str | None = None,
    scopes=None,
    issuer: str | None = None,
    audience: str | None = None,
    kid: str = "test-kid",
    expired: bool = False,
) -> str:
    import jwt as pyjwt

    now = int(time.time())
    payload = {
        "sub": sub or str(uuid.uuid4()),
        "iat": now - 60,
        "exp": (now - 3600) if expired else (now + 3600),
        "iss": issuer or settings.JWT_ISSUER,
        "aud": audience or settings.JWT_AUDIENCE,
        "scopes": list(scopes or []),
    }
    return pyjwt.encode(payload, private_pem, algorithm="RS256", headers={"kid": kid})


# ---------------------------------------------------------------- pytest fixtures


@pytest.fixture(scope="session")
def jwt_keypair():
    return _generate_keypair()


@pytest.fixture(autouse=True)
def _setup_jwks(jwt_keypair):
    _, jwk = jwt_keypair
    inject_jwks(jwk)
    yield
    from core_platform.auth import jwks_cache
    jwks_cache._singleton = None


@pytest.fixture
def jwt_token(jwt_keypair):
    pem, _ = jwt_keypair
    return make_token(pem)
