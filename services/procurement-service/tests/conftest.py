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
        pem,
        sub=user_id,
        scopes=["iam.read", "iam.admin"],
        tenant_id=tenant_id,
    )
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


@pytest.fixture
def reader_client(jwt_keypair, tenant_id, user_id):
    pem, _ = jwt_keypair
    token = make_token(
        pem, sub=user_id, scopes=["iam.read"], tenant_id=tenant_id,
    )
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


# ──────────────────────────────────────────────────────────────────────
# Factories de dominio (vía use cases) — Fase C
# ──────────────────────────────────────────────────────────────────────

@pytest.fixture
def secciones_validas():
    """≥12 secciones canónicas con contenido (Decreto 1082/2015)."""
    return {
        "descripcion_necesidad": "x",
        "objeto": "x",
        "modalidad_seleccion": "x",
        "valor_estimado": "x",
        "justificacion_valor": "x",
        "plazo_ejecucion": "x",
        "lugar_ejecucion": "x",
        "analisis_riesgos": "x",
        "garantias": "x",
        "obligaciones_contratista": "x",
        "obligaciones_contratante": "x",
        "perfil_contratista": "x",
    }


@pytest.fixture
def crear_proceso_factory(tenant_id, user_id):
    """Crea ProcesoContratacion en BD vía use case."""
    def _make(*, objeto="Suministro de equipos", modalidad="LICITACION_PUBLICA",
              valor_estimado="100000.00", cdp_id=None, estado=None):
        from procurement.use_cases import crear_proceso
        p = crear_proceso(
            tenant_id=tenant_id, user_id=user_id,
            objeto=objeto, modalidad=modalidad,
            valor_estimado=valor_estimado, cdp_id=cdp_id,
        )
        if estado is not None:
            p.estado = estado
            p.save(update_fields=["estado"])
        return p
    return _make


@pytest.fixture
def crear_contrato_factory(tenant_id, user_id, crear_proceso_factory):
    """Crea Contrato perfeccionado vía use case."""
    def _make(*, proceso=None, valor="100000.00", estado=None):
        from datetime import date
        from procurement.use_cases import crear_contrato_desde_rp
        p = proceso or crear_proceso_factory()
        c = crear_contrato_desde_rp(
            tenant_id=tenant_id, user_id=user_id,
            proceso_id=p.id, rp_id=uuid.uuid4(),
            contratista_id=uuid.uuid4(), supervisor_id=None,
            valor=valor, fecha_inicio=date(2026, 1, 1),
            fecha_fin=date(2026, 12, 31),
        )
        if estado is not None:
            c.estado = estado
            c.save(update_fields=["estado"])
        return c
    return _make
