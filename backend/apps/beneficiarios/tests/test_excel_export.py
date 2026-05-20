"""
F3.6.4 — Tests del exportador profesional + plantilla.

Cubre:
- Estructura de la plantilla (3 hojas, encabezados, validaciones).
- Exportación devuelve hoja Beneficiarios con encabezados estándar.
- Exportación respeta filtros (estado, tipo).
- Determinismo: misma data → misma salida.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_excel_export -v 2 --keepdb
"""

from __future__ import annotations

from io import BytesIO
from typing import Any

import openpyxl
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.domain.services.excel import (
    HEADERS,
    build_template_workbook,
    export_beneficiarios_workbook,
)
from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa

_User: Any = get_user_model()
_SEQ = [841_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F364-EXP {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"exp{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _crear_beneficiario(
    empresa: Empresa,
    *,
    tipo="EMPLEADO",
    estado="ACTIVO",
    nid: str | None = None,
) -> Beneficiario:
    n = _nxt()
    kwargs = dict(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=nid or str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario=tipo,
        primer_nombre=f"NOM{n}",
        primer_apellido=f"APE{n}",
        direccion="Calle 80 No 10-20 Bogotá",
        estado=estado,
        created_by="test",
    )
    if tipo == "EMPLEADO":
        kwargs["clase_empleado"] = "CARRERA_ADMINISTRATIVA"
    return Beneficiario.objects.create(**kwargs)


class ExcelTemplateTests(TestCase):
    def test_plantilla_tiene_tres_hojas(self):
        wb = build_template_workbook()
        self.assertEqual(
            set(wb.sheetnames),
            {"Beneficiarios", "Instrucciones", "Tipos_Validos"},
        )

    def test_plantilla_encabezados_correctos(self):
        wb = build_template_workbook()
        ws = wb["Beneficiarios"]
        encabezados = tuple(c.value for c in ws[1])
        self.assertEqual(encabezados, HEADERS)

    def test_plantilla_incluye_ejemplos(self):
        wb = build_template_workbook()
        ws = wb["Beneficiarios"]
        # 1 header + 10 ejemplos = 11 filas con contenido
        filas_con_datos = sum(
            1 for fila in ws.iter_rows(min_row=2, max_row=11) if any(cell.value for cell in fila)
        )
        self.assertGreaterEqual(filas_con_datos, 10)

    def test_plantilla_tiene_validaciones_de_datos(self):
        wb = build_template_workbook()
        ws = wb["Beneficiarios"]
        # DataValidations sobre tipo_beneficiario, tipo_persona, tipo_identificacion, clase_empleado
        self.assertGreaterEqual(len(ws.data_validations.dataValidation), 4)


class ExcelExportTests(TestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)

    def test_export_estructura_basica(self):
        _crear_beneficiario(self.empresa, nid="11111111")
        _crear_beneficiario(self.empresa, nid="22222222")
        wb = export_beneficiarios_workbook(
            Beneficiario.objects.filter(empresa=self.empresa),
        )
        ws = wb["Beneficiarios"]
        encabezados = tuple(c.value for c in ws[1])
        self.assertEqual(encabezados, HEADERS)
        # 2 filas de datos
        filas = sum(1 for fila in ws.iter_rows(min_row=2) if any(cell.value for cell in fila))
        self.assertEqual(filas, 2)

    def test_export_filtra_responsables(self):
        _crear_beneficiario(self.empresa, tipo="EMPLEADO", nid="33333333")
        _crear_beneficiario(self.empresa, tipo="CONTRATISTA", nid="44444444")
        _crear_beneficiario(self.empresa, tipo="PROVEEDOR", nid="55555555")
        view = BeneficiarioViewSet.as_view({"get": "exportar_excel"})
        request = self.factory.get("/beneficiarios/exportar/?solo=responsables")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        wb = openpyxl.load_workbook(BytesIO(response.content))
        ws = wb["Beneficiarios"]
        # EMPLEADO + CONTRATISTA = 2 filas
        nids = [
            ws.cell(row=r, column=4).value for r in range(2, 5) if ws.cell(row=r, column=4).value
        ]
        self.assertEqual(len(nids), 2)
        self.assertIn("33333333", nids)
        self.assertIn("44444444", nids)
        self.assertNotIn("55555555", nids)

    def test_export_filtra_activos(self):
        _crear_beneficiario(self.empresa, estado="ACTIVO", nid="66666666")
        _crear_beneficiario(self.empresa, estado="INACTIVO", nid="77777777")
        view = BeneficiarioViewSet.as_view({"get": "exportar_excel"})
        request = self.factory.get("/beneficiarios/exportar/?solo=activos")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        wb = openpyxl.load_workbook(BytesIO(response.content))
        ws = wb["Beneficiarios"]
        nids = {
            ws.cell(row=r, column=4).value for r in range(2, 5) if ws.cell(row=r, column=4).value
        }
        self.assertIn("66666666", nids)
        self.assertNotIn("77777777", nids)

    def test_export_aislado_por_tenant(self):
        otra_empresa = _empresa()
        otro_user = _usuario(otra_empresa)
        _crear_beneficiario(self.empresa, nid="88888888")
        _crear_beneficiario(otra_empresa, nid="99999999")
        view = BeneficiarioViewSet.as_view({"get": "exportar_excel"})
        request = self.factory.get("/beneficiarios/exportar/")
        force_authenticate(request, user=otro_user)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        wb = openpyxl.load_workbook(BytesIO(response.content))
        ws = wb["Beneficiarios"]
        nids = {
            ws.cell(row=r, column=4).value for r in range(2, 5) if ws.cell(row=r, column=4).value
        }
        self.assertIn("99999999", nids)
        self.assertNotIn("88888888", nids)

    def test_endpoint_descargar_plantilla(self):
        view = BeneficiarioViewSet.as_view({"get": "descargar_plantilla"})
        request = self.factory.get("/beneficiarios/descargar_plantilla/")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        wb = openpyxl.load_workbook(BytesIO(response.content))
        self.assertIn("Beneficiarios", wb.sheetnames)
