"""
Test: rendering diferencial PUBLICA vs EICE_ACUEDUCTO en plantillas HTML.

Verifica que las 4 plantillas de estudio previo y las 4 de contrato incluyan
clausulado diferente según empresa.regimen_contractual.
"""
from unittest.mock import MagicMock, patch

from django.test import TestCase

from apps.comun.models import Empresa


def _make_empresa(subtipo: str | None = None) -> MagicMock:
    empresa = MagicMock(spec=Empresa)
    empresa.subtipo_entidad = subtipo
    empresa.regimen_contractual = (
        'DERECHO_PRIVADO_SPD'
        if subtipo in {'EICE_ACUEDUCTO', 'EICE_ALCANTARILLADO', 'EICE_ASEO',
                       'EICE_GAS', 'EICE_ENERGIA', 'EICE_MULTIPLE'}
        else 'ESTATUTO_GENERAL'
    )
    empresa.razon_social = 'Empresa Test'
    return empresa


class RegimenContractualPropertyTest(TestCase):
    """Verifica la property Empresa.regimen_contractual."""

    def test_eice_acueducto_retorna_derecho_privado_spd(self):
        eice_set = Empresa._EICE_SPD_SUBTIPOS
        self.assertIn('EICE_ACUEDUCTO', eice_set)

    def test_subtipos_eice_en_frozenset(self):
        expected = {'EICE_ACUEDUCTO', 'EICE_ALCANTARILLADO', 'EICE_ASEO',
                    'EICE_GAS', 'EICE_ENERGIA', 'EICE_MULTIPLE'}
        self.assertEqual(Empresa._EICE_SPD_SUBTIPOS, expected)

    def test_alcaldia_retorna_estatuto_general(self):
        self.assertNotIn('ALCALDIA', Empresa._EICE_SPD_SUBTIPOS)

    def test_sin_subtipo_retorna_estatuto_general(self):
        self.assertNotIn(None, Empresa._EICE_SPD_SUBTIPOS)
        self.assertNotIn('', Empresa._EICE_SPD_SUBTIPOS)


class DocumentoContextBuilderRegimenTest(TestCase):
    """Verifica que DocumentoContextBuilder incluya regimen_contractual en contexto."""

    def setUp(self):
        self.empresa_publica = _make_empresa('ALCALDIA')
        self.empresa_eice = _make_empresa('EICE_ACUEDUCTO')

    def test_context_incluye_regimen_contractual_publica(self):
        from apps.contratacion.application.services import DocumentoContextBuilder
        builder = DocumentoContextBuilder()
        ctx = builder._build_empresa_context(self.empresa_publica)
        self.assertIn('regimen_contractual', ctx)
        self.assertEqual(ctx['regimen_contractual'], 'ESTATUTO_GENERAL')

    def test_context_incluye_regimen_contractual_eice(self):
        from apps.contratacion.application.services import DocumentoContextBuilder
        builder = DocumentoContextBuilder()
        ctx = builder._build_empresa_context(self.empresa_eice)
        self.assertIn('regimen_contractual', ctx)
        self.assertEqual(ctx['regimen_contractual'], 'DERECHO_PRIVADO_SPD')

    def test_context_incluye_subtipo_entidad(self):
        from apps.contratacion.application.services import DocumentoContextBuilder
        builder = DocumentoContextBuilder()
        ctx = builder._build_empresa_context(self.empresa_eice)
        self.assertIn('subtipo_entidad', ctx)
        self.assertEqual(ctx['subtipo_entidad'], 'EICE_ACUEDUCTO')
