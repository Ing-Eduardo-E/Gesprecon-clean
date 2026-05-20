"""
Test: IAObjetoObligacionesService con mock de providers.

Prueba la cadena de responsabilidad, el parsing de JSON y el manejo de errores.
"""
from unittest.mock import MagicMock, patch

from django.test import TestCase

from apps.contratacion.application.services import IAObjetoObligacionesService, SugerenciaObjetoObligaciones
from apps.comun.models import Empresa


def _make_empresa(regimen: str = 'ESTATUTO_GENERAL') -> MagicMock:
    e = MagicMock(spec=Empresa)
    e.regimen_contractual = regimen
    e.subtipo_entidad = 'EICE_ACUEDUCTO' if regimen == 'DERECHO_PRIVADO_SPD' else 'ALCALDIA'
    e.razon_social = 'Entidad Test'
    return e


class ParseJsonResponseTest(TestCase):
    """Tests del parser de respuesta JSON."""

    def _parse(self, raw: str) -> dict:
        from apps.contratacion.application.services.ia_objeto_obligaciones_service import _parse_json_response
        return _parse_json_response(raw)

    def test_json_limpio(self):
        raw = '{"objeto": "O", "obligaciones_contratista": ["A", "B"]}'
        result = self._parse(raw)
        self.assertEqual(result['objeto'], 'O')
        self.assertEqual(result['obligaciones_contratista'], ['A', 'B'])

    def test_json_con_backticks(self):
        raw = '```json\n{"objeto": "X", "obligaciones_contratista": []}\n```'
        result = self._parse(raw)
        self.assertEqual(result['objeto'], 'X')

    def test_json_con_texto_previo(self):
        raw = 'Aquí está el resultado:\n{"objeto": "Z", "obligaciones_contratista": ["C"]}'
        result = self._parse(raw)
        self.assertEqual(result['objeto'], 'Z')

    def test_json_invalido_lanza_error(self):
        from apps.contratacion.application.services.ia_objeto_obligaciones_service import _parse_json_response
        with self.assertRaises(ValueError):
            _parse_json_response('esto no es json')


class IAObjetoObligacionesServiceTest(TestCase):
    """Tests de la cadena de providers y el servicio principal."""

    def setUp(self):
        self.service = IAObjetoObligacionesService()
        self.empresa_publica = _make_empresa('ESTATUTO_GENERAL')
        self.empresa_eice = _make_empresa('DERECHO_PRIVADO_SPD')

    @patch('apps.contratacion.application.services.ia_objeto_obligaciones_service.GeminiProvider')
    def test_usa_gemini_cuando_disponible(self, MockGemini):
        mock_provider = MagicMock()
        mock_provider.name = 'gemini'
        mock_provider.disponible.return_value = True
        mock_provider.sugerir.return_value = {
            'objeto': 'Prestar servicios de contabilidad',
            'obligaciones_contratista': ['Obligacion 1', 'Obligacion 2'],
        }
        MockGemini.return_value = mock_provider

        with patch('apps.contratacion.application.services.ia_objeto_obligaciones_service._PROVIDER_MAP',
                   {'gemini': MockGemini}):
            with patch('apps.contratacion.application.services.ia_objeto_obligaciones_service.os') as mock_os:
                mock_os.environ.get.return_value = 'gemini'
                from django.conf import settings
                with self.settings(IA_PROVIDER_PRIORITY='gemini'):
                    result = self.service.sugerir(
                        self.empresa_publica, 'PRESTACION_SERVICIOS', 'Contador Público', 'Servicios contables'
                    )

        self.assertIsInstance(result, SugerenciaObjetoObligaciones)

    @patch('apps.contratacion.application.services.ia_objeto_obligaciones_service.GeminiProvider')
    @patch('apps.contratacion.application.services.ia_objeto_obligaciones_service.GroqProvider')
    def test_fallback_a_groq_cuando_gemini_falla(self, MockGroq, MockGemini):
        mock_gemini = MagicMock()
        mock_gemini.name = 'gemini'
        mock_gemini.disponible.return_value = True
        mock_gemini.sugerir.side_effect = Exception('Gemini quota exceeded')
        MockGemini.return_value = mock_gemini

        mock_groq = MagicMock()
        mock_groq.name = 'groq'
        mock_groq.disponible.return_value = True
        mock_groq.sugerir.return_value = {
            'objeto': 'Objeto desde Groq',
            'obligaciones_contratista': ['Ob1'],
        }
        MockGroq.return_value = mock_groq

        provider_map = {'gemini': MockGemini, 'groq': MockGroq}
        with patch('apps.contratacion.application.services.ia_objeto_obligaciones_service._PROVIDER_MAP', provider_map):
            with patch('apps.contratacion.application.services.ia_objeto_obligaciones_service.os') as mock_os:
                mock_os.environ.get.return_value = 'gemini,groq'
                with self.settings(IA_PROVIDER_PRIORITY='gemini,groq'):
                    result = self.service.sugerir(
                        self.empresa_publica, 'PRESTACION_SERVICIOS', 'Contador', 'contabilidad'
                    )

        self.assertEqual(result.provider, 'groq')

    def test_error_cuando_ningun_provider_disponible(self):
        with patch('apps.contratacion.application.services.ia_objeto_obligaciones_service._PROVIDER_MAP', {}):
            with self.settings(IA_PROVIDER_PRIORITY='gemini,groq,mistral'):
                with self.assertRaises(RuntimeError):
                    self.service.sugerir(
                        self.empresa_publica, 'PRESTACION_SERVICIOS', 'Contador', 'X'
                    )

    def test_prompt_incluye_ley_142_para_eice(self):
        prompt = self.service._construir_prompt(
            self.empresa_eice, 'PRESTACION_SERVICIOS', 'Contador', 'Servicios contables'
        )
        self.assertIn('142', prompt)
        self.assertIn('servicios públicos domiciliarios', prompt)

    def test_prompt_incluye_ley_80_para_publica(self):
        prompt = self.service._construir_prompt(
            self.empresa_publica, 'PRESTACION_SERVICIOS', 'Contador', 'Servicios contables'
        )
        self.assertIn('Ley 80', prompt)

    def test_resultado_tiene_atributos_correctos(self):
        sugerencia = SugerenciaObjetoObligaciones(
            objeto='Prestar servicios',
            obligaciones_contratista=['Ob 1', 'Ob 2'],
            provider='gemini',
        )
        d = sugerencia.to_dict()
        self.assertIn('objeto', d)
        self.assertIn('obligaciones_contratista', d)
        self.assertIn('provider', d)
        self.assertEqual(d['provider'], 'gemini')
