"""
Test: NormativaAplicableService filtra correctamente por régimen y tipo/modalidad.
"""
from unittest.mock import MagicMock

from django.test import TestCase

from apps.comun.models import Empresa
from apps.contratacion.infrastructure.models import NormativaContractual


class NormativaAplicableServiceTest(TestCase):
    """Pruebas de integración ligera con BD real (SQLite de pruebas)."""

    @classmethod
    def setUpTestData(cls):
        # Crear normas de prueba
        NormativaContractual.objects.create(
            codigo='TEST_LEY_80',
            titulo_corto='Ley 80 de 1993',
            descripcion='Estatuto General Contratación',
            cita_texto='Artículo 1',
            regimen_contractual='ESTATUTO_GENERAL',
            tipo_contratacion_aplicable=['*'],
            modalidad_aplicable=['*'],
            vigente=True,
            orden=1,
        )
        NormativaContractual.objects.create(
            codigo='TEST_LEY_142',
            titulo_corto='Ley 142 de 1994 Art. 31',
            descripcion='Contratos EICE bajo derecho privado',
            cita_texto='Artículo 31',
            regimen_contractual='DERECHO_PRIVADO_SPD',
            tipo_contratacion_aplicable=['*'],
            modalidad_aplicable=['*'],
            vigente=True,
            orden=1,
        )
        NormativaContractual.objects.create(
            codigo='TEST_AMBOS',
            titulo_corto='Ley 594/2000 Gestión Documental',
            descripcion='Aplica a todos los regímenes',
            cita_texto='Artículo 5',
            regimen_contractual='AMBOS',
            tipo_contratacion_aplicable=['*'],
            modalidad_aplicable=['*'],
            vigente=True,
            orden=5,
        )
        NormativaContractual.objects.create(
            codigo='TEST_INACTIVA',
            titulo_corto='Norma inactiva',
            descripcion='No debe aparecer',
            cita_texto='X',
            regimen_contractual='AMBOS',
            tipo_contratacion_aplicable=['*'],
            modalidad_aplicable=['*'],
            vigente=False,
            orden=1,
        )
        NormativaContractual.objects.create(
            codigo='TEST_TIPO_ESPECIFICO',
            titulo_corto='Solo para OBRA',
            descripcion='Solo aplica a contratos de obra',
            cita_texto='Y',
            regimen_contractual='ESTATUTO_GENERAL',
            tipo_contratacion_aplicable=['OBRA'],
            modalidad_aplicable=['*'],
            vigente=True,
            orden=2,
        )

    def _empresa(self, subtipo: str | None) -> MagicMock:
        e = MagicMock(spec=Empresa)
        e.subtipo_entidad = subtipo
        eice_set = {'EICE_ACUEDUCTO', 'EICE_ALCANTARILLADO', 'EICE_ASEO',
                    'EICE_GAS', 'EICE_ENERGIA', 'EICE_MULTIPLE'}
        e.regimen_contractual = (
            'DERECHO_PRIVADO_SPD' if subtipo in eice_set else 'ESTATUTO_GENERAL'
        )
        return e

    def test_publica_recibe_ley_80_y_ambos(self):
        from apps.contratacion.application.services import NormativaAplicableService
        empresa = self._empresa('ALCALDIA')
        normas = NormativaAplicableService().obtener(empresa, 'PRESTACION_SERVICIOS', 'CONTRATACION_DIRECTA')
        codigos = [n.codigo for n in normas]
        self.assertIn('TEST_LEY_80', codigos)
        self.assertIn('TEST_AMBOS', codigos)
        self.assertNotIn('TEST_LEY_142', codigos)

    def test_eice_recibe_ley_142_y_ambos(self):
        from apps.contratacion.application.services import NormativaAplicableService
        empresa = self._empresa('EICE_ACUEDUCTO')
        normas = NormativaAplicableService().obtener(empresa, 'PRESTACION_SERVICIOS', 'CONTRATACION_DIRECTA')
        codigos = [n.codigo for n in normas]
        self.assertIn('TEST_LEY_142', codigos)
        self.assertIn('TEST_AMBOS', codigos)
        self.assertNotIn('TEST_LEY_80', codigos)

    def test_normas_inactivas_excluidas(self):
        from apps.contratacion.application.services import NormativaAplicableService
        empresa = self._empresa('ALCALDIA')
        normas = NormativaAplicableService().obtener(empresa, 'PRESTACION_SERVICIOS', 'CONTRATACION_DIRECTA')
        self.assertNotIn('TEST_INACTIVA', [n.codigo for n in normas])

    def test_norma_tipo_especifico_filtrada_por_tipo(self):
        from apps.contratacion.application.services import NormativaAplicableService
        empresa = self._empresa('ALCALDIA')
        # No aplica para PRESTACION_SERVICIOS
        normas_ps = NormativaAplicableService().obtener(empresa, 'PRESTACION_SERVICIOS', 'CONTRATACION_DIRECTA')
        self.assertNotIn('TEST_TIPO_ESPECIFICO', [n.codigo for n in normas_ps])
        # Sí aplica para OBRA
        normas_obra = NormativaAplicableService().obtener(empresa, 'OBRA', 'CONTRATACION_DIRECTA')
        self.assertIn('TEST_TIPO_ESPECIFICO', [n.codigo for n in normas_obra])

    def test_obtener_codigos_retorna_lista_strings(self):
        from apps.contratacion.application.services import NormativaAplicableService
        empresa = self._empresa('ALCALDIA')
        codigos = NormativaAplicableService().obtener_codigos(empresa, 'PRESTACION_SERVICIOS', 'CONTRATACION_DIRECTA')
        self.assertIsInstance(codigos, list)
        self.assertTrue(all(isinstance(c, str) for c in codigos))
