"""Renderizado documental: Jinja2 + WeasyPrint (PDF) + python-docx (DOCX).

Diseño:

* Si las dependencias binarias están disponibles (``weasyprint``, ``python-docx``)
  se usan implementaciones reales con CSS, marca de agua, numeración de páginas,
  encabezados/pies y tablas dinámicas.
* Si no están instaladas (entornos de test ligeros), se devuelve un stub
  determinista que mantiene el contrato de la API: bytes binarios cuyo
  SHA-256 es estable para el mismo input.

Todo el módulo es puro: no toca BD ni outbox. Los use cases se encargan del
versionado y de emitir ``contratacion.documento.creado.v1``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import logging
from pathlib import Path
from typing import Any

from django.conf import settings
from jinja2 import (
    ChoiceLoader,
    Environment,
    FileSystemLoader,
    StrictUndefined,
    TemplateNotFound,
    select_autoescape,
)

logger = logging.getLogger(__name__)

_HAS_WEASYPRINT = importlib.util.find_spec("weasyprint") is not None
_HAS_DOCX = importlib.util.find_spec("docx") is not None


TEMPLATES_DIR: Path = Path(settings.BASE_DIR) / "templates_jinja2"


# ──────────────────────────────────────────────────────────────────────
# Estilos base (CSS para WeasyPrint con marca de agua + numeración)
# ──────────────────────────────────────────────────────────────────────

CSS_BASE = """
@page {
  size: Letter;
  margin: 2.5cm 2cm 2.5cm 2cm;
  @top-center {
    content: "República de Colombia — Contratación Pública";
    font-size: 9pt; color: #666;
  }
  @bottom-right {
    content: "Página " counter(page) " de " counter(pages);
    font-size: 9pt; color: #666;
  }
}
body {
  font-family: 'Helvetica', 'Arial', sans-serif;
  font-size: 11pt; color: #222; line-height: 1.45;
}
h1 {
  font-size: 18pt; color: #1a4d8a;
  border-bottom: 2px solid #1a4d8a; padding-bottom: 4px;
}
h2 { font-size: 14pt; color: #1a4d8a; margin-top: 1.3em; }
h3 { font-size: 12pt; color: #333; }
table { border-collapse: collapse; width: 100%; margin: 0.6em 0; }
th, td {
  border: 1px solid #999; padding: 5px 8px;
  font-size: 10pt; text-align: left; vertical-align: top;
}
th { background: #f0f4fa; }
.firma { margin-top: 4em; }
.firma .linea { border-top: 1px solid #333; width: 60%; margin-top: 2.5em; }
.watermark {
  position: fixed; top: 35%; left: 15%;
  font-size: 72pt; color: rgba(200, 0, 0, 0.10);
  transform: rotate(-30deg); z-index: -1;
  font-weight: bold; letter-spacing: 4px;
}
"""


# ──────────────────────────────────────────────────────────────────────
# Jinja2
# ──────────────────────────────────────────────────────────────────────

def _currency_cop(value: Any) -> str:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return str(value)
    entera = int(amount)
    return f"$ {entera:,.0f} COP".replace(",", ".")


def _build_env() -> Environment:
    loaders = []
    if TEMPLATES_DIR.exists():
        loaders.append(FileSystemLoader(str(TEMPLATES_DIR)))
    env = Environment(
        loader=ChoiceLoader(loaders) if loaders else None,
        autoescape=select_autoescape(["html", "xml", "jinja2"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters.setdefault("currency_cop", _currency_cop)
    return env


_env: Environment | None = None


def get_env() -> Environment:
    global _env
    if _env is None:
        _env = _build_env()
    return _env


class TemplateRendererService:
    """Renderiza Jinja2 (string o nombre de plantilla en disco)."""

    def render(self, *, template_source: str, context: dict[str, Any]) -> str:
        return get_env().from_string(template_source).render(**context)

    def render_named(self, *, template_name: str, context: dict[str, Any]) -> str:
        try:
            template = get_env().get_template(template_name)
        except TemplateNotFound as exc:
            raise FileNotFoundError(
                f"Plantilla Jinja2 no encontrada: {template_name}",
            ) from exc
        return template.render(**context)


def listar_plantillas() -> list[str]:
    """Lista las plantillas .jinja2 disponibles en ``TEMPLATES_DIR``."""
    if not TEMPLATES_DIR.exists():
        return []
    return sorted(p.name for p in TEMPLATES_DIR.glob("*.jinja2"))


# ──────────────────────────────────────────────────────────────────────
# PDF (WeasyPrint con fallback)
# ──────────────────────────────────────────────────────────────────────

def _wrap_html(html: str, *, marca_agua: str | None) -> str:
    wm = f'<div class="watermark">{marca_agua}</div>' if marca_agua else ""
    return (
        "<!DOCTYPE html>"
        "<html><head><meta charset=\"utf-8\">"
        f"<style>{CSS_BASE}</style></head>"
        f"<body>{wm}{html}</body></html>"
    )


class PDFGeneratorService:
    """Genera PDF binario con WeasyPrint, con stub determinista de respaldo."""

    def render_pdf(
        self,
        *,
        html: str,
        marca_agua: str | None = None,
    ) -> bytes:
        documento = _wrap_html(html, marca_agua=marca_agua)
        if _HAS_WEASYPRINT:
            try:
                from weasyprint import HTML  # type: ignore[import-not-found]

                resultado = HTML(string=documento).write_pdf()
                if resultado:
                    return resultado
            except Exception as exc:  # pragma: no cover - depende de libs nativas
                logger.warning("WeasyPrint falló, usando stub: %s", exc)
        # Stub determinista
        return b"%PDF-stub-1.0\n" + documento.encode("utf-8")


# ──────────────────────────────────────────────────────────────────────
# DOCX (python-docx con fallback)
# ──────────────────────────────────────────────────────────────────────

class WordGeneratorService:
    """Genera DOCX binario con python-docx, con stub determinista de respaldo."""

    def render_docx(
        self,
        *,
        html: str,
        titulo: str = "Documento contractual",
        encabezado: str | None = None,
        pie: str | None = None,
        tablas: list[list[list[str]]] | None = None,
    ) -> bytes:
        if _HAS_DOCX:
            try:
                import io

                from docx import Document  # type: ignore[import-not-found]

                doc = Document()
                section = doc.sections[0]
                if encabezado:
                    section.header.paragraphs[0].text = encabezado
                if pie:
                    section.footer.paragraphs[0].text = pie

                doc.add_heading(titulo, level=1)
                for line in html.splitlines():
                    text = line.strip()
                    if text:
                        doc.add_paragraph(text)

                for tabla in tablas or []:
                    if not tabla:
                        continue
                    rows = len(tabla)
                    cols = len(tabla[0])
                    t = doc.add_table(rows=rows, cols=cols)
                    t.style = "Table Grid"
                    for i, fila in enumerate(tabla):
                        for j, celda in enumerate(fila):
                            t.cell(i, j).text = str(celda)

                buf = io.BytesIO()
                doc.save(buf)
                return buf.getvalue()
            except Exception as exc:  # pragma: no cover
                logger.warning("python-docx falló, usando stub: %s", exc)

        # Stub determinista
        payload = [f"# {titulo}"]
        if encabezado:
            payload.append(f"[HEADER] {encabezado}")
        if pie:
            payload.append(f"[FOOTER] {pie}")
        payload.append(html)
        for tabla in tablas or []:
            payload.append("[TABLE]")
            for fila in tabla:
                payload.append(" | ".join(str(c) for c in fila))
        return ("DOCX-stub\n" + "\n".join(payload)).encode("utf-8")


# ──────────────────────────────────────────────────────────────────────
# Hash
# ──────────────────────────────────────────────────────────────────────

def hash_documento(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
