"""
F3.6.2 — Paginación específica para Beneficiarios.

Hereda el comportamiento flexible global (``page_size_query_param='page_size'``)
y eleva el ``max_page_size`` a 1000 para permitir exportaciones internas
sin reventar el bundle inicial del frontend.
"""

from __future__ import annotations

from config.pagination import FlexiblePageNumberPagination


class BeneficiariosPagination(FlexiblePageNumberPagination):
    page_size = 50
    max_page_size = 1000
