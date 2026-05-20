"""Generación y serialización de claves RSA para JWT RS256.

Responsabilidades:
- Crear pares RSA 2048 bits.
- Calcular ``kid`` estable a partir del thumbprint JWK (RFC 7638).
- Exponer (n, e) en base64url para el endpoint ``/.well-known/jwks.json``.

No accede a la base de datos. ``services.py`` orquesta la persistencia en
``JWKSKey``.
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey

RSA_KEY_SIZE_BITS = 2048
RSA_PUBLIC_EXPONENT = 65537


@dataclass(frozen=True)
class GeneratedKey:
    """Par RSA recién generado, listo para persistir en ``JWKSKey``."""

    kid: str
    public_pem: str
    private_pem: str
    n_b64u: str
    e_b64u: str


def _b64url_uint(value: int) -> str:
    """Codifica un entero como base64url sin padding (RFC 7518, §6.3)."""
    if value < 0:
        raise ValueError("Solo enteros no negativos.")
    byte_length = (value.bit_length() + 7) // 8 or 1
    return base64.urlsafe_b64encode(value.to_bytes(byte_length, "big")).rstrip(b"=").decode("ascii")


def public_key_to_jwk_components(public_key: RSAPublicKey) -> tuple[str, str]:
    """Devuelve ``(n_b64u, e_b64u)`` listos para un JWK RSA."""
    numbers = public_key.public_numbers()
    return _b64url_uint(numbers.n), _b64url_uint(numbers.e)


def compute_kid(n_b64u: str, e_b64u: str) -> str:
    """``kid`` = base64url(SHA-256(JWK thumbprint canónico)) — RFC 7638.

    Estable: misma clave pública → mismo ``kid``, sin importar dónde se genera.
    """
    canonical = json.dumps(
        {"e": e_b64u, "kty": "RSA", "n": n_b64u},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    digest = hashlib.sha256(canonical).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def generate_rsa_keypair() -> GeneratedKey:
    """Genera un par RSA 2048/e=65537 y devuelve ``GeneratedKey``."""
    private_key: RSAPrivateKey = rsa.generate_private_key(
        public_exponent=RSA_PUBLIC_EXPONENT,
        key_size=RSA_KEY_SIZE_BITS,
    )
    public_key = private_key.public_key()
    n_b64u, e_b64u = public_key_to_jwk_components(public_key)

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("ascii")

    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")

    return GeneratedKey(
        kid=compute_kid(n_b64u, e_b64u),
        public_pem=public_pem,
        private_pem=private_pem,
        n_b64u=n_b64u,
        e_b64u=e_b64u,
    )


def load_public_key_pem(pem: str) -> RSAPublicKey:
    key = serialization.load_pem_public_key(pem.encode("ascii"))
    if not isinstance(key, RSAPublicKey):
        raise ValueError("PEM no contiene una clave pública RSA.")
    return key


def jwk_from_public_pem(kid: str, pem: str, *, alg: str = "RS256", use: str = "sig") -> dict:
    """Construye el dict JWK a publicar en ``/.well-known/jwks.json``."""
    public_key = load_public_key_pem(pem)
    n_b64u, e_b64u = public_key_to_jwk_components(public_key)
    return {
        "kid": kid,
        "kty": "RSA",
        "alg": alg,
        "use": use,
        "n": n_b64u,
        "e": e_b64u,
    }
