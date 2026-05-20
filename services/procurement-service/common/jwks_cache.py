"""Cache de JWKS (claves públicas RS256 de iam-service).

Mismo patrón que core-platform: singleton process-local + django.core.cache
como fallback compartido entre workers. Si el fetch falla, se sirve la
última copia válida. Soporta inyección manual para tests.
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

_CACHE_KEY = "procurement-service:jwks:keys"


class JWKSFetchError(RuntimeError):
    """No se pudo obtener JWKS y no hay copia en cache."""


class JWKSCache:
    def __init__(self, jwks_url: str, ttl_seconds: int = 300, timeout_seconds: float = 5.0):
        self.jwks_url = jwks_url
        self.ttl_seconds = ttl_seconds
        self.timeout_seconds = timeout_seconds
        self._lock = threading.Lock()
        self._keys: dict[str, RSAPublicKey] = {}
        self._fetched_at: float = 0.0

    def get_key(self, kid: str) -> RSAPublicKey:
        with self._lock:
            if self._is_stale():
                self._refresh()
            key = self._keys.get(kid)
            if key is None:
                # Forzar refresh (rotación reciente).
                self._refresh(force=True)
                key = self._keys.get(kid)
            if key is None:
                raise JWKSFetchError(f"kid {kid} no encontrado en JWKS.")
            return key

    def _is_stale(self) -> bool:
        return (time.time() - self._fetched_at) > self.ttl_seconds or not self._keys

    def _refresh(self, *, force: bool = False) -> None:
        # 1) intento de caché compartido
        cached = cache.get(_CACHE_KEY)
        if cached and not force:
            self._apply_jwks(cached)
            self._fetched_at = time.time()
            return
        # 2) fetch HTTP
        try:
            response = httpx.get(self.jwks_url, timeout=self.timeout_seconds)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("[jwks_cache] fallo fetch %s: %s", self.jwks_url, exc)
            if not self._keys:
                raise JWKSFetchError(f"No se pudo obtener JWKS: {exc}") from exc
            return
        self._apply_jwks(data)
        cache.set(_CACHE_KEY, data, timeout=self.ttl_seconds)
        self._fetched_at = time.time()

    def _apply_jwks(self, jwks: dict[str, Any]) -> None:
        new_keys: dict[str, RSAPublicKey] = {}
        for jwk in jwks.get("keys", []):
            kid = jwk.get("kid")
            if not kid:
                continue
            try:
                pem = RSAAlgorithm.from_jwk(jwk)
                if isinstance(pem, RSAPublicKey):
                    new_keys[kid] = pem
            except Exception as exc:  # noqa: BLE001
                logger.warning("[jwks_cache] JWK %s inválido: %s", kid, exc)
        self._keys = new_keys


_singleton: JWKSCache | None = None


def get_jwks_cache() -> JWKSCache:
    global _singleton
    if _singleton is None:
        _singleton = JWKSCache(
            jwks_url=settings.JWKS_URL,
            ttl_seconds=settings.JWKS_CACHE_TTL_SECONDS,
        )
    return _singleton
