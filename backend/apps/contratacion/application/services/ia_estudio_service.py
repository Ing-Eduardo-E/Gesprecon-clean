"""
Servicio de Inteligencia Artificial para autocompletar Estudios Previos
usando Google Gemini API.
"""
import json
import logging
from decimal import Decimal

from django.conf import settings

logger = logging.getLogger(__name__)


class IAEstudioPrevioService:
    """
    Servicio que usa Google Gemini para sugerir contenido de un Estudio Previo
    basándose en el objeto del contrato y la información básica del proceso.
    """

    def __init__(self):
        self.api_key = getattr(settings, 'GEMINI_API_KEY', '')
        self.model_name = getattr(settings, 'GEMINI_MODEL', 'gemini-1.5-flash')

    def completar_estudio(self, estudio, proceso) -> dict:
        """
        Llama a Gemini y retorna un dict con sugerencias para los campos vacíos.

        Args:
            estudio: instancia de EstudioPrevioModel
            proceso: instancia de ProcesoContratacionModel

        Returns:
            dict con los campos sugeridos (sin guardar)

        Raises:
            ValueError: Si no hay API key configurada
            RuntimeError: Si ocurre un error en la llamada a Gemini
        """
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY no está configurada. "
                "Agrega la clave en el archivo .env del backend."
            )

        try:
            from google import genai
            from google.genai import types as genai_types
        except ImportError:
            raise RuntimeError(
                "La librería google-genai no está instalada. "
                "Ejecuta: pip install google-genai"
            )

        # ── Construir el contexto del proceso ──────────────────────────────────
        valor_str = f"${float(estudio.valor_estimado):,.0f} COP" if estudio.valor_estimado else "No definido"
        nombre_empresa = proceso.empresa.nombre if hasattr(proceso, 'empresa') and proceso.empresa else "Entidad pública colombiana"
        tipo_empresa = getattr(proceso.empresa, 'tipo_entidad', '') or "Entidad pública"

        # Subtipo de entidad para redacción correcta (Alcaldía, Persenía, EICE, etc.)
        subtipo_entidad = ''
        if hasattr(proceso.empresa, 'get_subtipo_entidad_display') and getattr(proceso.empresa, 'subtipo_entidad', ''):
            subtipo_entidad = proceso.empresa.get_subtipo_entidad_display()
        elif hasattr(proceso.empresa, 'get_tipo_display'):
            subtipo_entidad = proceso.empresa.get_tipo_display()

        contexto = {
            "objeto_contrato": estudio.objeto_estudio,
            "tipo_contratacion": estudio.get_tipo_contratacion_display(),
            "tipo_contratacion_raw": getattr(estudio, 'tipo_contratacion', ''),
            "modalidad_seleccion": estudio.get_modalidad_seleccion_display(),
            "valor_estimado": valor_str,
            "nombre_entidad": nombre_empresa,
            "tipo_entidad": subtipo_entidad or tipo_empresa,
            "ciudad_entidad": getattr(proceso.empresa, 'ciudad', ''),
            "departamento_entidad": getattr(proceso.empresa, 'departamento', ''),
            "numero_proceso": proceso.numero_proceso,
        }

        prompt = self._construir_prompt(contexto)

        # ── Llamar a Gemini ────────────────────────────────────────────────────────────────
        try:
            client = genai.Client(api_key=self.api_key)

            config = genai_types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=8192,
            )

            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=config,
            )

            raw_text = response.text
            return self._parsear_respuesta(raw_text)

        except Exception as e:
            logger.error(f"Error al llamar a Gemini API: {e}")
            raise RuntimeError(f"Error al conectar con la IA: {str(e)}")

    # ── Prompt ────────────────────────────────────────────────────────────────────────

    def _construir_prompt(self, ctx: dict) -> str:
        return f"""Eres un experto en contratacion publica colombiana con amplio conocimiento
del Estatuto General de Contratacion (Ley 80/1993, Ley 1150/2007, Decreto 1082/2015)
y del Manual de Contratacion del Estado.

Debes redactar el contenido de un Estudio Previo para el siguiente proceso:

**DATOS DEL PROCESO:**
- Entidad: {ctx['nombre_entidad']} ({ctx['tipo_entidad']})
- Ciudad / Municipio: {ctx.get('ciudad_entidad', 'por definir')}
- Departamento: {ctx.get('departamento_entidad', 'por definir')}
- Numero de proceso: {ctx['numero_proceso']}
- Objeto del contrato: {ctx['objeto_contrato']}
- Tipo de contratacion: {ctx['tipo_contratacion']} ({ctx.get('tipo_contratacion_raw', '')})
- Modalidad de seleccion: {ctx['modalidad_seleccion']}
- Valor estimado: {ctx['valor_estimado']}

**INSTRUCCIONES:**
Genera contenido formal, tecnico-juridico, en espanol colombiano, en tercera persona.
Usa denominacion generica para la entidad ('la Entidad' o el tipo real proporcionado).
NO uses 'Alcaldia' o 'Municipio' salvo que el tipo de entidad lo indique explicitamente.
Responde UNICAMENTE con un JSON valido (sin bloques de codigo markdown, sin texto adicional).

**FORMATO DE RESPUESTA (JSON exacto):**
{{
  "descripcion_necesidad": "Descripcion detallada de la necesidad institucional que motiva la contratacion (Seccion II). Minimo 2 parrafos contextualizando el problema institucional y como este contrato lo resuelve.",
  "justificacion_tecnica": "Texto detallado de la justificacion tecnica (minimo 3 parrafos). Explica la necesidad tecnica, especificaciones requeridas y por que es indispensable para cumplir las funciones institucionales.",
  "justificacion_legal": "Texto detallado con fundamentos juridicos (minimo 2 parrafos). Cita articulos especificos de la Ley 80/1993, Ley 1150/2007, Decreto 1082/2015 aplicables al tipo de contratacion.",
  "justificacion_economica": "Texto del analisis economico (minimo 2 parrafos). Metodologia de estimacion del valor, analisis de mercado y conclusion de precio justo.",
  "especificaciones_tecnicas": "Especificaciones tecnicas detalladas del bien o servicio. Caracteristicas minimas, condiciones de entrega, estandares de calidad.",
  "criterios_evaluacion": "Criterios de evaluacion segun la modalidad. Factores habilitantes y criterios de seleccion.",
  "idoneidad_contratista": "Descripcion de la idoneidad requerida: nivel educativo, experiencia, certificaciones o habilitaciones especificas para el tipo de contrato.",
  "lugar_ejecucion": "{ctx.get('ciudad_entidad', 'municipio por definir')}",
  "analisis_mercado": "Analisis del sector economico y del mercado. Identifica proveedores, precios de referencia, condiciones del sector.",
  "justificacion_plazo": "Justificacion del plazo de ejecucion propuesto segun la complejidad tecnica y logistica.",
  "forma_pago": "Forma de pago conforme al tipo de contrato y normativa vigente (forma de pago, periodicidad, requisitos por cuota).",
  "plazo_dias": 30,
  "obligaciones_contratista": [
    "Obligacion especifica 1",
    "Obligacion especifica 2",
    "Obligacion especifica 3",
    "Obligacion especifica 4",
    "Obligacion especifica 5"
  ],
  "obligaciones_contratante": [
    "Obligacion especifica 1",
    "Obligacion especifica 2",
    "Obligacion especifica 3"
  ],
  "requisitos_juridicos": "Requisitos juridicos habilitantes para los oferentes (RUT, camara de comercio, certificados de antecedentes, etc.).",
  "requisitos_tecnicos": "Requisitos tecnicos habilitantes (experiencia, capacidad tecnica, certificaciones, etc.).",
  "requisitos_financieros": "Requisitos financieros habilitantes (capacidad financiera, indicadores, garantias, etc.)."
}}

IMPORTANTE:
- Devuelve SOLO el JSON, sin texto antes ni despues
- No uses bloques de codigo (sin ```)
- plazo_dias debe ser un numero entero
- Los campos de obligaciones deben ser arrays de strings
- El contenido debe ser especifico para el objeto del contrato indicado
- Usa denominaciones genericas para la entidad segun el tipo proporcionado"""

    # ── Parser ────────────────────────────────────────────────────────────────

    def _parsear_respuesta(self, raw_text: str) -> dict:
        """Extrae y valida el JSON de la respuesta de Gemini."""
        text = raw_text.strip()

        # Remover bloques de código markdown si Gemini los incluye
        if text.startswith("```"):
            lines = text.split("\n")
            # Quitar primera y última línea de marcadores ```
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines).strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            # Intentar extraer el JSON si hay texto antes/después
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1:
                try:
                    data = json.loads(text[start:end + 1])
                except json.JSONDecodeError:
                    raise RuntimeError(
                        f"La IA no retornó un JSON válido: {str(e)}\n"
                        f"Respuesta: {raw_text[:500]}"
                    )
            else:
                raise RuntimeError(
                    f"La IA no retornó un JSON válido: {str(e)}\n"
                    f"Respuesta: {raw_text[:500]}"
                )

        # Campos esperados con sus defaults
        campos_texto = [
            'justificacion_tecnica', 'justificacion_legal', 'justificacion_economica',
            'especificaciones_tecnicas', 'criterios_evaluacion',
            'descripcion_necesidad', 'analisis_mercado', 'justificacion_plazo',
            'forma_pago', 'requisitos_juridicos', 'requisitos_tecnicos',
            'requisitos_financieros',
            # Nuevos campos plantilla 20 secciones
            'idoneidad_contratista', 'lugar_ejecucion',
        ]
        campos_lista = ['obligaciones_contratista', 'obligaciones_contratante']

        resultado = {}

        for campo in campos_texto:
            valor = data.get(campo, '')
            resultado[campo] = str(valor) if valor else ''

        for campo in campos_lista:
            valor = data.get(campo, [])
            if isinstance(valor, list):
                resultado[campo] = [str(item) for item in valor if item]
            elif isinstance(valor, str):
                # Si viene como texto, convertir a lista
                resultado[campo] = [line.strip() for line in valor.split('\n') if line.strip()]
            else:
                resultado[campo] = []

        # plazo_dias debe ser entero
        plazo = data.get('plazo_dias', 30)
        try:
            resultado['plazo_dias'] = int(plazo)
        except (TypeError, ValueError):
            resultado['plazo_dias'] = 30

        return resultado
