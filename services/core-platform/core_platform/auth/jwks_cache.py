"""Cache de JWKS (claves públicas RS256 de iam-service).

Estrategia:
- Single-instance memory cache + django.core.cache (Redis) como fallback compartido entre workers.
- TTL configurable (default 5 min).
- Si el fetch falla, sirve la última copia válida + log warning. NO bloquea la app.
- Hash por `kid` (key id) — JWKS puede tener varias claves (rotación).
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

import httpx
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from django.conf import settings
from django.core.cache import cache
from jwt.algorithms import RSAAlgorithm

logger = logging.getLogger(__name__)

_CACHE_KEY = "core_platform:jwks:keys"


class JWKSFetchError(RuntimeError):
    """No se pudo obtener el JWKS y no hay copia en cache."""


class JWKSCache:
    """Cache thread-safe de claves públicas JWKS."""

    def __init__(self, jwks_url: str, ttl_seconds: int = 300, timeout_seconds: float = 5.0):
        self.jwks_url = jwks_url
        self.ttl_seconds = ttl_seconds
        self.timeout_seconds = timeout_seconds
        self._lock = threading.Lock()
        self._keys: dict[str, RSAPublicKey] = {}
        self._fetched_at: float = 0.0

    def get_key(self, kid: str) -> RSAPublicKey:
        """Devuelve la clave pública RSA correspondiente al `kid`.

        Refresca el cache si está vencido o si el kid no se encuentra.
        Lanza `JWKSFetchError` si no hay forma de obtener una clave.
        """
        with self._lock:
            if self._is_stale() or kid not in self._keys:
                self._refresh()
            if kid not in self._keys:
                # Segundo intento forzando refresh (clave nueva tras rotación).
                self._fetched_at = 0
                self._refresh()
            if kid not in self._keys:
                raise JWKSFetchError(f"kid {kid!r} no encontrado en JWKS de {self.jwks_url}")
            return self._keys[kid]

    def refresh(self) -> None:
        with self._lock:
            self._fetched_at = 0
            self._refresh()

    # ---- internals ----
    def _is_stale(self) -> bool:
        return (time.time() - self._fetched_at) >= self.ttl_seconds

    def _refresh(self) -> None:
        # 1. intentar cache compartido (Redis)
        shared = cache.get(_CACHE_KEY)
        if shared and not self._is_stale_shared(shared):
            self._apply_jwks(shared["jwks"])
            self._fetched_at = shared["fetched_at"]
            return

        # 2. fetch HTTP
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.get(self.jwks_url)
                resp.raise_for_status()
                jwks = resp.json()
            self._apply_jwks(jwks)
            self._fetched_at = time.time()
            cache.set(_CACHE_KEY, {"jwks": jwks, "fetched_at": self._fetched_at}, self.ttl_seconds)
        except Exception as exc:
            logger.warning("Fallo al obtener JWKS desde %s: %s", self.jwks_url, exc)
            if not self._keys:
                # No teníamos copia previa.
                raise JWKSFetchError(str(exc)) from exc
            # Mantener cache local previa; intentar de nuevo en la próxima ventana.

    def _is_stale_shared(self, payload: dict[str, Any]) -> bool:
        return (time.time() - payload.get("fetched_at", 0)) >= self.ttl_seconds

    def _apply_jwks(self, jwks: dict[str, Any]) -> None:
        keys: dict[str, RSAPublicKey] = {}
        for jwk in jwks.get("keys", []):
            if jwk.get("kty") != "RSA" or jwk.get("alg") not in (None, "RS256"):
                continue
            kid = jwk.get("kid")
            if not kid:
                continue
            keys[kid] = RSAAlgorithm.from_jwk(jwk)
        self._keys = keys


# Instancia global (lazy)
_singleton: JWKSCache | None = None


def get_jwks_cache() -> JWKSCache:
    global _singleton
    if _singleton is None:
        _singleton = JWKSCache(
            jwks_url=settings.JWKS_URL,
            ttl_seconds=settings.JWKS_CACHE_TTL_SECONDS,
        )
    return _singleton


def reset_jwks_cache() -> None:
    """Reset para tests."""
    global _singleton
    _singleton = None
    cache.delete(_CACHE_KEY)
