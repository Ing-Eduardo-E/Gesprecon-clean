"""
Tests para la máquina de estados de EstadoComision.
"""
from django.test import TestCase

from apps.viaticos.domain.enums.estado_comision import EstadoComision


class TestEstadoComisionTransiciones(TestCase):
    """Verifica la máquina de estados de comisiones."""

    def test_borrador_puede_ir_a_solicitado(self):
        self.assertTrue(EstadoComision.puede_transitar('BORRADOR', 'SOLICITADO'))

    def test_solicitado_puede_ir_a_aprobado(self):
        self.assertTrue(EstadoComision.puede_transitar('SOLICITADO', 'APROBADO'))

    def test_solicitado_puede_ir_a_anulado_from_solicitado(self):
        self.assertTrue(EstadoComision.puede_transitar('SOLICITADO', 'ANULADO'))

    def test_aprobado_puede_ir_a_en_comision(self):
        self.assertTrue(EstadoComision.puede_transitar('APROBADO', 'EN_COMISION'))

    def test_en_comision_puede_ir_a_pendiente_legalizacion(self):
        self.assertTrue(EstadoComision.puede_transitar('EN_COMISION', 'PENDIENTE_LEGALIZACION'))

    def test_pendiente_legalizacion_puede_ir_a_legalizado(self):
        self.assertTrue(EstadoComision.puede_transitar('PENDIENTE_LEGALIZACION', 'LEGALIZADO'))

    def test_borrador_no_puede_ir_a_aprobado(self):
        """No se puede saltar pasos: BORRADOR → APROBADO no está permitido."""
        self.assertFalse(EstadoComision.puede_transitar('BORRADOR', 'APROBADO'))

    def test_legalizado_no_puede_ir_a_borrador(self):
        self.assertFalse(EstadoComision.puede_transitar('LEGALIZADO', 'BORRADOR'))

    def test_anulado_no_tiene_transiciones(self):
        """ANULADO es un estado terminal, no puede transitar a nada."""
        # ANULADO no aparece como clave en TRANSICIONES
        self.assertFalse(EstadoComision.puede_transitar('ANULADO', 'BORRADOR'))
        self.assertFalse(EstadoComision.puede_transitar('ANULADO', 'SOLICITADO'))

    def test_borrador_puede_ir_a_anulado(self):
        self.assertTrue(EstadoComision.puede_transitar('BORRADOR', 'ANULADO'))

    def test_solicitado_puede_ir_a_anulado(self):
        self.assertTrue(EstadoComision.puede_transitar('SOLICITADO', 'ANULADO'))

    def test_aprobado_puede_ir_a_anulado(self):
        self.assertTrue(EstadoComision.puede_transitar('APROBADO', 'ANULADO'))


class TestEstadoComisionEditable(TestCase):
    def test_borrador_es_editable(self):
        self.assertTrue(EstadoComision.es_editable('BORRADOR'))

    def test_solicitado_no_es_editable(self):
        self.assertFalse(EstadoComision.es_editable('SOLICITADO'))

    def test_aprobado_no_es_editable(self):
        self.assertFalse(EstadoComision.es_editable('APROBADO'))

    def test_en_comision_no_es_editable(self):
        self.assertFalse(EstadoComision.es_editable('EN_COMISION'))

    def test_pendiente_legalizacion_no_es_editable(self):
        self.assertFalse(EstadoComision.es_editable('PENDIENTE_LEGALIZACION'))

    def test_legalizado_no_es_editable(self):
        self.assertFalse(EstadoComision.es_editable('LEGALIZADO'))

    def test_anulado_no_es_editable(self):
        self.assertFalse(EstadoComision.es_editable('ANULADO'))
