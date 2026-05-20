"""
Servicio IA ligero: sugiere objeto del contrato y obligaciones del contratista.

Diseñado para ser rápido (<5s) con un prompt mínimo (<500 tokens).
Soporta cadena de providers: Gemini → Groq → Mistral según disponibilidad.
"""
from __future__ import annotations

import json
import logging
import os
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from django.conf import settings

if TYPE_CHECKING:
    from apps.comun.models import Empresa

logger = logging.getLogger(__name__)


# ── Resultado ────────────────────────────────────────────────────────────────

class SugerenciaObjetoObligaciones:
    def __init__(self, objeto: str, obligaciones_contratista: list[str], provider: str):
        self.objeto = objeto
        self.obligaciones_contratista = obligaciones_contratista
        self.provider = provider

    def to_dict(self) -> dict:
        return {
            'objeto': self.objeto,
            'obligaciones_contratista': self.obligaciones_contratista,
            'provider': self.provider,
        }


# ── Interfaz provider ────────────────────────────────────────────────────────

class IAProvider(ABC):
    name: str

    @abstractmethod
    def disponible(self) -> bool: ...

    @abstractmethod
    def sugerir(self, prompt: str) -> dict: ...


# ── Gemini ───────────────────────────────────────────────────────────────────

class GeminiProvider(IAProvider):
    name = 'gemini'

    def disponible(self) -> bool:
        return bool(getattr(settings, 'GEMINI_API_KEY', ''))

    def sugerir(self, prompt: str) -> dict:
        from google import genai
        from google.genai import types as genai_types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        config = genai_types.GenerateContentConfig(
            temperature=0.6,
            max_output_tokens=1024,
        )
        model = getattr(settings, 'GEMINI_MODEL', 'gemini-1.5-flash')
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )
        return _parse_json_response(response.text)


# ── Groq (Llama 3, 30 rpm free) ──────────────────────────────────────────────

class GroqProvider(IAProvider):
    name = 'groq'

    def disponible(self) -> bool:
        return bool(getattr(settings, 'GROQ_API_KEY', '') or os.environ.get('GROQ_API_KEY', ''))

    def sugerir(self, prompt: str) -> dict:
        import httpx

        api_key = getattr(settings, 'GROQ_API_KEY', '') or os.environ.get('GROQ_API_KEY', '')
        payload = {
            'model': 'llama3-8b-8192',
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': 1024,
            'temperature': 0.6,
        }
        resp = httpx.post(
            'https://api.groq.com/openai/v1/chat/completions',
            json=payload,
            headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
            timeout=30,
        )
        resp.raise_for_status()
        content = resp.json()['choices'][0]['message']['content']
        return _parse_json_response(content)


# ── Mistral (free tier) ───────────────────────────────────────────────────────

class MistralProvider(IAProvider):
    name = 'mistral'

    def disponible(self) -> bool:
        return bool(getattr(settings, 'MISTRAL_API_KEY', '') or os.environ.get('MISTRAL_API_KEY', ''))

    def sugerir(self, prompt: str) -> dict:
        import httpx

        api_key = getattr(settings, 'MISTRAL_API_KEY', '') or os.environ.get('MISTRAL_API_KEY', '')
        payload = {
            'model': 'mistral-small-latest',
            'messages': [{'role': 'user', 'content': prompt}],
            'max_tokens': 1024,
            'temperature': 0.6,
        }
        resp = httpx.post(
            'https://api.mistral.ai/v1/chat/completions',
            json=payload,
            headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
            timeout=30,
        )
        resp.raise_for_status()
        content = resp.json()['choices'][0]['message']['content']
        return _parse_json_response(content)


# ── Parser común ──────────────────────────────────────────────────────────────

def _parse_json_response(raw: str) -> dict:
    text = raw.strip()
    if text.startswith('```'):
        lines = [l for l in text.split('\n') if not l.strip().startswith('```')]
        text = '\n'.join(lines).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find('{'), text.rfind('}')
        if start != -1 and end != -1:
            return json.loads(text[start:end + 1])
        raise ValueError(f'IA no retornó JSON válido: {raw[:300]}')


# ── Servicio principal ────────────────────────────────────────────────────────

_PRIORITY_ENV_KEY = 'IA_PROVIDER_PRIORITY'
_DEFAULT_PRIORITY = 'gemini,groq,mistral'

_PROVIDER_MAP: dict[str, type[IAProvider]] = {
    'gemini': GeminiProvider,
    'groq': GroqProvider,
    'mistral': MistralProvider,
}


class IAObjetoObligacionesService:
    """
    Sugiere objeto del contrato y obligaciones del contratista.

    Usa chain-of-responsibility: primer provider disponible en IA_PROVIDER_PRIORITY.
    """

    def sugerir(
        self,
        empresa: 'Empresa',
        tipo_contratacion: str,
        rol_contratista: str,
        contexto_breve: str,
    ) -> SugerenciaObjetoObligaciones:
        """
        Args:
            empresa: instancia Empresa (para régimen y tipo de entidad)
            tipo_contratacion: código ej. 'PRESTACION_SERVICIOS'
            rol_contratista: ej. 'Contador Público'
            contexto_breve: descripción libre (<200 chars)

        Returns:
            SugerenciaObjetoObligaciones con objeto y obligaciones_contratista.

        Raises:
            RuntimeError si ningún provider está disponible o todos fallan.
        """
        prompt = self._construir_prompt(empresa, tipo_contratacion, rol_contratista, contexto_breve)
        priority_str = getattr(settings, _PRIORITY_ENV_KEY, None) or os.environ.get(_PRIORITY_ENV_KEY, _DEFAULT_PRIORITY)
        providers_order = [p.strip() for p in priority_str.split(',') if p.strip()]

        last_error: Exception | None = None
        for provider_name in providers_order:
            cls = _PROVIDER_MAP.get(provider_name)
            if not cls:
                continue
            provider = cls()
            if not provider.disponible():
                continue
            try:
                data = provider.sugerir(prompt)
                return SugerenciaObjetoObligaciones(
                    objeto=str(data.get('objeto', '')),
                    obligaciones_contratista=[str(o) for o in data.get('obligaciones_contratista', []) if o],
                    provider=provider.name,
                )
            except Exception as e:
                logger.warning('Provider %s falló: %s', provider_name, e)
                last_error = e

        raise RuntimeError(
            f'Ningún provider IA disponible pudo generar la sugerencia. '
            f'Último error: {last_error}'
        )

    def _construir_prompt(
        self,
        empresa: 'Empresa',
        tipo_contratacion: str,
        rol_contratista: str,
        contexto_breve: str,
    ) -> str:
        regimen = getattr(empresa, 'regimen_contractual', 'ESTATUTO_GENERAL')
        subtipo = getattr(empresa, 'subtipo_entidad', '') or ''
        nombre_entidad = getattr(empresa, 'razon_social', '') or getattr(empresa, 'nombre', 'la entidad')

        if regimen == 'DERECHO_PRIVADO_SPD':
            marco_legal = 'Ley 142 de 1994 (art. 31) — derecho privado, empresa de servicios públicos domiciliarios'
        else:
            marco_legal = 'Ley 80 de 1993 — Estatuto General de Contratación Pública colombiana'

        return f"""Eres experto en contratacion colombiana. Genera objeto y obligaciones para un contrato.

CONTEXTO:
- Entidad contratante: {nombre_entidad} ({subtipo or 'entidad pública'})
- Marco legal: {marco_legal}
- Tipo de contrato: {tipo_contratacion}
- Rol del contratista: {rol_contratista}
- Descripcion: {contexto_breve}

Responde SOLO con JSON valido, sin texto adicional:
{{
  "objeto": "texto del objeto del contrato (1 parrafo formal, hasta 200 palabras)",
  "obligaciones_contratista": [
    "Obligacion especifica 1",
    "Obligacion especifica 2",
    "Obligacion especifica 3",
    "Obligacion especifica 4",
    "Obligacion especifica 5"
  ]
}}"""
