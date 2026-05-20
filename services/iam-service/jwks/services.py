"""Orquestación de JWKSKey — rotación y consulta de la clave activa.

Reglas de rotación:
- En cualquier instante existe **a lo sumo una** clave con ``is_active=True``
  (constraint ``uniq_jwks_active`` en el modelo).
- Al rotar:
    1. Se genera un nuevo par RSA.
    2. La clave activa actual pasa a ``is_active=False`` (permanece publicada
       en JWKS para validar tokens emitidos antes de la rotación).
    3. La clave nueva se crea con ``is_active=True`` y ``activated_at=now``.
- Una clave se considera *retirada* (no se publica en JWKS) cuando
  ``retired_at IS NOT NULL`` — fuera del alcance de B3.

``ensure_active_key()`` se llama en el bootstrap del servicio para garantizar
que siempre exista una clave para firmar (idempotente).
"""

from __future__ import annotations

import logging

from django.db import transaction
from django.utils import timezone

from .keys import GeneratedKey, generate_rsa_keypair, jwk_from_public_pem
from .models import JWKSKey

logger = logging.getLogger(__name__)


def get_active_signing_key() -> JWKSKey:
    """Devuelve la única ``JWKSKey`` activa o lanza ``JWKSKey.DoesNotExist``."""
    return JWKSKey.objects.get(is_active=True)


def list_published_keys() -> list[JWKSKey]:
    """Claves publicables en ``/.well-known/jwks.json`` (no retiradas)."""
    return list(
        JWKSKey.objects.filter(retired_at__isnull=True).order_by(
            "-is_active", "-created_at"
        )
    )


def build_jwks_payload() -> dict:
    """Estructura del documento JWKS — útil para vistas y tests."""
    keys = [jwk_from_public_pem(k.kid, k.public_key_pem, alg=k.alg, use=k.use)
            for k in list_published_keys()]
    return {"keys": keys}


@transaction.atomic
def rotate_active_key() -> JWKSKey:
    """Genera una nueva clave activa; la anterior queda como *previous*.

    Idempotencia: si no había clave activa (primer arranque), simplemente
    crea la nueva sin tocar nada más.
    """
    generated: GeneratedKey = generate_rsa_keypair()

    JWKSKey.objects.select_for_update().filter(is_active=True).update(
        is_active=False,
    )

    new_key = JWKSKey.objects.create(
        kid=generated.kid,
        alg="RS256",
        use="sig",
        public_key_pem=generated.public_pem,
        private_key_pem=generated.private_pem,
        is_active=True,
        activated_at=timezone.now(),
    )
    logger.info("JWKS rotated: nueva clave activa kid=%s", new_key.kid)
    return new_key


def ensure_active_key() -> JWKSKey:
    """Crea una clave activa si todavía no existe ninguna."""
    try:
        return get_active_signing_key()
    except JWKSKey.DoesNotExist:
        logger.info("No hay clave JWKS activa; generando primera clave.")
        return rotate_active_key()
