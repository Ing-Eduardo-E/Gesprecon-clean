"""Tests de rendering — Jinja2, PDF, DOCX, hash."""

from __future__ import annotations

import pytest

from procurement import rendering


def test_template_renderer_render_string():
    svc = rendering.TemplateRendererService()
    out = svc.render(template_source="Hola {{ nombre }}", context={"nombre": "Eduardo"})
    assert "Hola Eduardo" in out


def test_template_renderer_render_named():
    svc = rendering.TemplateRendererService()
    contexto = {
        "contrato": {
            "numero": "CTO-001",
            "objeto": "Obra pública municipal",
            "valor": 100000000,
            "plazo_meses": 6,
            "forma_pago": "Mensual",
            "obligaciones": ["A", "B"],
        },
        "entidad": {"nombre": "Alcaldía", "nit": "899999999-1",
                    "representante": "Juan"},
        "contratista": {"nombre": "ACME SAS", "nit": "900000000-1"},
    }
    html = svc.render_named(
        template_name="contrato_obra.jinja2", context=contexto,
    )
    assert "CTO-001" in html
    assert "Obra pública" in html


def test_template_renderer_named_no_existe():
    svc = rendering.TemplateRendererService()
    with pytest.raises(FileNotFoundError):
        svc.render_named(template_name="no_existe.jinja2", context={})


def test_currency_filter():
    svc = rendering.TemplateRendererService()
    out = svc.render(
        template_source="{{ v | currency_cop }}", context={"v": 1234567},
    )
    assert "1.234.567" in out
    assert "COP" in out


def test_hash_documento_determinista():
    h1 = rendering.hash_documento(b"contenido x")
    h2 = rendering.hash_documento(b"contenido x")
    assert h1 == h2
    assert len(h1) == 64


def test_hash_documento_cambia_con_contenido():
    assert rendering.hash_documento(b"a") != rendering.hash_documento(b"b")


def test_pdf_generator_genera_bytes():
    svc = rendering.PDFGeneratorService()
    pdf = svc.render_pdf(html="<p>Hola</p>")
    assert isinstance(pdf, bytes)
    assert len(pdf) > 50


def test_pdf_generator_con_marca_agua_difiere():
    svc = rendering.PDFGeneratorService()
    sin = svc.render_pdf(html="<p>Hola</p>")
    con = svc.render_pdf(html="<p>Hola</p>", marca_agua="BORRADOR")
    assert sin != con


def test_pdf_stub_contiene_marca_agua_en_html_envuelto():
    # _wrap_html aplica la clase .watermark cuando se pasa marca_agua
    html = rendering._wrap_html("<p>x</p>", marca_agua="BORRADOR")
    assert "watermark" in html
    assert "BORRADOR" in html


def test_pdf_wrap_incluye_css_pagina():
    html = rendering._wrap_html("<p>x</p>", marca_agua=None)
    assert "@page" in html
    assert "counter(page)" in html


def test_word_generator_genera_bytes():
    svc = rendering.WordGeneratorService()
    docx = svc.render_docx(html="Cuerpo del documento")
    assert isinstance(docx, bytes)
    assert len(docx) > 10


def test_word_generator_con_tablas_difiere():
    svc = rendering.WordGeneratorService()
    sin = svc.render_docx(html="Cuerpo")
    con = svc.render_docx(
        html="Cuerpo", tablas=[[["a", "b"], ["1", "2"]]],
    )
    assert sin != con


def test_listar_plantillas_cuenta_minimo():
    plantillas = rendering.listar_plantillas()
    assert len(plantillas) >= 20
    assert all(p.endswith(".jinja2") for p in plantillas)
