"""Tests de inventario de plantillas Jinja2."""

from __future__ import annotations

import pytest

from procurement import rendering


PLANTILLAS_ESPERADAS = {
    # Contratos
    "contrato_obra.jinja2",
    "contrato_consultoria.jinja2",
    "contrato_servicios.jinja2",
    "contrato_suministro.jinja2",
    # Estudios previos
    "estudio_previo_obra.jinja2",
    "estudio_previo_consultoria.jinja2",
    "estudio_previo_servicios.jinja2",
    "estudio_previo_suministro.jinja2",
    # Actas
    "acta_inicio.jinja2",
    "acta_suspension.jinja2",
    "acta_reinicio.jinja2",
    "acta_liquidacion.jinja2",
    "acta_recepcion.jinja2",
    # Administrativos
    "resolucion_apertura.jinja2",
    "resolucion_adjudicacion.jinja2",
    "otrosi_modificatorio.jinja2",
    "otrosi_prorroga.jinja2",
    "otrosi_adicion.jinja2",
    "informe_evaluacion.jinja2",
    "pliego_condiciones.jinja2",
    "minuta_garantia.jinja2",
}


def test_total_plantillas_minimo_20():
    plantillas = set(rendering.listar_plantillas())
    assert len(plantillas) >= 20
    assert PLANTILLAS_ESPERADAS <= plantillas


def test_todas_las_plantillas_compilan():
    """Cada .jinja2 debe parsear sin SyntaxError."""
    env = rendering.get_env()
    for nombre in rendering.listar_plantillas():
        env.get_template(nombre)  # raise TemplateSyntaxError si está mal


@pytest.mark.parametrize("nombre", sorted(PLANTILLAS_ESPERADAS))
def test_plantilla_compila_individual(nombre):
    rendering.get_env().get_template(nombre)
