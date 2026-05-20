"""
F3.6.5 — Evento ``beneficiarios.importacion_masiva.v1``.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_evento_importacion_masiva -v 2 --keepdb
"""

from __future__ import annotations

from io import BytesIO
from typing import Any

import openpyxl
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.domain.services.excel import HEADERS
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa, OutboxEvent

_User: Any = get_user_model()
_SEQ = [854_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F365-IMP {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"imp{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _xlsx(rows: list[dict]) -> BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Beneficiarios"
    for col_idx, header in enumerate(HEADERS, 1):
        ws.cell(row=1, column=col_idx, value=header)
    for row_idx, fila in enumerate(rows, 2):
        for col_idx, header in enumerate(HEADERS, 1):
            ws.cell(row=row_idx, column=col_idx, value=fila.get(header, ""))
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    buf.name = "import.xlsx"
    return buf


def _fila_proveedor(nid: str) -> dict:
    return {
        "tipo_beneficiario": "PROVEEDOR",
        "tipo_persona": "JURIDICA",
        "tipo_identificacion": "NIT",
        "numero_identificacion": nid,
        "razon_social": f"Proveedor {nid}",
        "direccion": "Calle 80 No 10-20 Bogotá",
    }


class EventoImportacionMasivaTests(TransactionTestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _User.objects.create_user(
            email=f"u{_nxt()}@test.co",
            password="Pass1234!",
            empresa=self.empresa,
        )
        self.importar = BeneficiarioViewSet.as_view({"post": "importar_excel"})
        OutboxEvent.objects.all().delete()

    def test_importacion_exitosa_emite_evento_con_resumen(self):
        archivo = _xlsx([_fila_proveedor(str(_nxt())), _fila_proveedor(str(_nxt()))])
        request = self.factory.post(
            "/beneficiarios/importar_excel/",
            {"file": archivo},
            format="multipart",
        )
        force_authenticate(request, user=self.user)
        response = self.importar(request)
        self.assertEqual(response.status_code, 200, response.data)

        eventos = OutboxEvent.objects.filter(topic="beneficiarios.importacion_masiva.v1")
        self.assertEqual(eventos.count(), 1)
        resumen = eventos.first().payload["resumen"]
        self.assertEqual(resumen["creados"], 2)
        self.assertEqual(resumen["errores"], 0)
        self.assertFalse(resumen["rolled_back"])

    def test_importacion_con_rollback_tambien_emite_resumen(self):
        archivo = _xlsx(
            [
                _fila_proveedor(str(_nxt())),
                {"tipo_beneficiario": "", "numero_identificacion": "99999999"},  # inválido
            ]
        )
        request = self.factory.post(
            "/beneficiarios/importar_excel/",
            {"file": archivo},
            format="multipart",
        )
        force_authenticate(request, user=self.user)
        response = self.importar(request)
        self.assertEqual(response.status_code, 200, response.data)

        evento = OutboxEvent.objects.get(topic="beneficiarios.importacion_masiva.v1")
        self.assertTrue(evento.payload["resumen"]["rolled_back"])
        self.assertEqual(evento.payload["resumen"]["creados"], 0)
        self.assertEqual(evento.payload["resumen"]["errores"], 1)
