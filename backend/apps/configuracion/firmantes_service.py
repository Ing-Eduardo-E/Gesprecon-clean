"""
Servicio adaptador de firmantes — Etapa E3.

Permite a los consumidores (renderers PDF, generadores de comprobantes) obtener
una lista de firmantes uniforme (`[{nombre, cargo}, ...]`) sin acoplarse al
modelo de datos subyacente.

Durante la transición:
- Si `READ_FROM_RESPONSABLES_SISTEMA=True` → lee de `ResponsableSistema` (nuevo).
- Si está desactivado → lee de `presupuestal.ResponsableDocumento` (viejo).

En ambos casos hay un fallback final basado en `empresa.representante_legal`.

Cache (E3.5): los resultados se cachean con clave versionada por empresa.
Los signals de `configuracion.signals` incrementan la versión al cambiar el
estado de los responsables, invalidando todas las entradas de esa empresa.
"""
from __future__ import annotations

import logging
from typing import List, Dict, Optional

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

# TTL grande pero finito: 1 hora. La invalidación real viene de signals
# (versión incrementada) — el TTL es una red de seguridad por si Redis pierde el counter.
_CACHE_TTL_SECONDS = 60 * 60


def _read_from_new() -> bool:
    return getattr(settings, 'READ_FROM_RESPONSABLES_SISTEMA', False)


def _fallback(empresa) -> List[Dict[str, str]]:
    rep = getattr(empresa, 'representante_legal', None) if empresa else None
    return [
        {'nombre': rep or 'REPRESENTANTE LEGAL', 'cargo': 'Representante Legal'},
        {'nombre': 'TESORERO(A)', 'cargo': 'Tesorero(a)'},
    ]


def _firmante_dict_nuevo(r) -> Dict[str, str]:
    nombre = (
        r.nombre_manual
        or (r.beneficiario.nombre_completo if r.beneficiario else '')
        or r.get_tipo_responsable_display()
    )
    cargo = r.cargo_manual or r.get_tipo_responsable_display()
    return {'nombre': nombre, 'cargo': cargo}


def _firmante_dict_viejo(r) -> Dict[str, str]:
    nombre = (
        r.nombre_manual
        or (r.beneficiario.nombre_completo if r.beneficiario else '')
        or r.get_tipo_responsable_display()
    )
    cargo = r.cargo_manual or r.get_tipo_responsable_display()
    return {'nombre': nombre, 'cargo': cargo}


def obtener_firmantes(
    empresa,
    tipo_documento: Optional[str] = None,
    max_firmantes: int = 3,
    *,
    use_cache: bool = True,
) -> List[Dict[str, str]]:
    """Devuelve hasta `max_firmantes` firmantes activos para la empresa.

    Args:
        empresa: instancia de comun.Empresa (NO empresa_id).
        tipo_documento: opcional. Si se pasa y se está leyendo del modelo
            nuevo, filtra por rol en ese tipo de documento (CDP, RP, OP,
            COMPROBANTE_EGRESO, etc.). Ignorado por el modelo viejo.
        max_firmantes: tope de resultados.
        use_cache: por defecto True; los tests pueden desactivarlo.

    Returns:
        Lista de dicts `{nombre: str, cargo: str}`. Nunca lista vacía
        (cae a fallback con representante legal si no hay datos).
    """
    if empresa is None:
        return _fallback(empresa)

    cache_key = None
    if use_cache:
        version = cache.get(f'responsables:empresa:{empresa.pk}:version', 0)
        cache_key = (
            f'responsables:e{empresa.pk}:d{tipo_documento or "_"}:'
            f'm{max_firmantes}:v{version}:src{int(_read_from_new())}'
        )
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

    firmantes: List[Dict[str, str]] = []

    try:
        if _read_from_new():
            from apps.configuracion.models import ResponsableSistema
            qs = ResponsableSistema.objects.activos_de(empresa, tipo_documento=tipo_documento)
            for r in qs[:max_firmantes]:
                firmantes.append(_firmante_dict_nuevo(r))
        else:
            from apps.presupuestal.infrastructure.models import ResponsableDocumento
            qs = (
                ResponsableDocumento.objects
                .filter(empresa=empresa, es_activo=True)
                .select_related('beneficiario')
                .order_by('tipo_responsable')
            )
            for r in qs[:max_firmantes]:
                firmantes.append(_firmante_dict_viejo(r))
    except Exception as exc:  # pragma: no cover — defensa
        logger.exception(
            'obtener_firmantes(empresa=%s, tipo_documento=%s) falló: %s',
            getattr(empresa, 'pk', None), tipo_documento, exc,
        )

    if not firmantes:
        firmantes = _fallback(empresa)

    if cache_key is not None:
        cache.set(cache_key, firmantes, _CACHE_TTL_SECONDS)

    return firmantes
