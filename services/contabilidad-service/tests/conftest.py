"""Fixtures comunes — JWT RS256 + JWKS inyectado + APIClient autenticado."""

from __future__ import annotations

import json
import time
import uuid

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from jwt.algorithms import RSAAlgorithm
from rest_framework.test import APIClient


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
    from common import jwks_cache

    jwks_cache._singleton = None
    cache = jwks_cache.JWKSCache(jwks_url="http://test-invalid", ttl_seconds=300)
    cache._apply_jwks({"keys": [jwk_dict]})
    cache._fetched_at = time.time()
    jwks_cache._singleton = cache


def make_token(
    private_pem: bytes,
    *,
    sub: str | None = None,
    scopes=None,
    tenant_id: str | None = None,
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
    if tenant_id:
        payload["tenant_id"] = tenant_id
    return pyjwt.encode(payload, private_pem, algorithm="RS256", headers={"kid": kid})


@pytest.fixture(scope="session")
def jwt_keypair():
    return _generate_keypair()


@pytest.fixture(autouse=True)
def _setup_jwks(jwt_keypair):
    _, jwk = jwt_keypair
    inject_jwks(jwk)
    yield
    from common import jwks_cache
    jwks_cache._singleton = None


@pytest.fixture
def tenant_id():
    return str(uuid.uuid4())


@pytest.fixture
def user_id():
    return str(uuid.uuid4())


@pytest.fixture
def client(jwt_keypair, tenant_id, user_id):
    """APIClient autenticado con scopes iam.read + iam.admin."""
    pem, _ = jwt_keypair
    token = make_token(
        pem, sub=user_id,
        scopes=["iam.read", "iam.admin"],
        tenant_id=tenant_id,
    )
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


@pytest.fixture
def reader_client(jwt_keypair, tenant_id, user_id):
    pem, _ = jwt_keypair
    token = make_token(pem, sub=user_id, scopes=["iam.read"], tenant_id=tenant_id)
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


# ----------------------------------------------------------------------
# Fixtures específicos del núcleo contable (F3.5.b)
# ----------------------------------------------------------------------


@pytest.fixture
def contab_client(jwt_keypair, tenant_id, user_id):
    """APIClient con scopes contabilidad.read + contabilidad.write."""
    pem, _ = jwt_keypair
    token = make_token(
        pem, sub=user_id,
        scopes=["contabilidad.read", "contabilidad.write"],
        tenant_id=tenant_id,
    )
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


@pytest.fixture
def contab_reader_client(jwt_keypair, tenant_id, user_id):
    pem, _ = jwt_keypair
    token = make_token(
        pem, sub=user_id,
        scopes=["contabilidad.read"],
        tenant_id=tenant_id,
    )
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


@pytest.fixture
def otro_tenant_client(jwt_keypair, user_id):
    """Cliente autenticado en un tenant DIFERENTE — para tests de aislamiento."""
    pem, _ = jwt_keypair
    token = make_token(
        pem, sub=user_id,
        scopes=["contabilidad.read", "contabilidad.write"],
        tenant_id=str(uuid.uuid4()),
    )
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c
