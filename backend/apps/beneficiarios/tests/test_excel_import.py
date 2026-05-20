"""
F3.6.4 — Tests del importador profesional de Excel.

Cubre:
- Importación exitosa con normalización automática.
- Errores fila por fila reportados con número de fila.
- Omisión de duplicados existentes (no cuenta como error).
- Rollback atómico cuando ``strict_atomic=True`` y aparece algún error.
- Modo ``strict=False`` persiste filas válidas y omite las inválidas.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_excel_import -v 2 --keepdb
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
    ExcelImportError,
    importar_beneficiarios_xlsx,
)
from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa

_User: Any = get_user_model()
_SEQ = [840_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F364-IMP {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"imp{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _construir_xlsx(filas: list[dict[str, Any]]) -> BytesIO:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Beneficiarios"
    for col_idx, header in enumerate(HEADERS, 1):
        ws.cell(row=1, column=col_idx, value=header)
    for row_idx, fila in enumerate(filas, 2):
        for col_idx, header in enumerate(HEADERS, 1):
            ws.cell(row=row_idx, column=col_idx, value=fila.get(header, ""))
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def _fila_empleado(nid: str = "12345678") -> dict[str, Any]:
    return {
        "tipo_beneficiario": "EMPLEADO",
        "tipo_persona": "NATURAL",
        "tipo_identificacion": "CC",
        "numero_identificacion": nid,
        "primer_nombre": "LUIS",
        "primer_apellido": "PEREZ",
        "direccion": "Calle 80 No 10-20 Bogotá",
        "clase_empleado": "CARRERA_ADMINISTRATIVA",
    }


def _fila_invalida() -> dict[str, Any]:
    # tipo_beneficiario vacío → serializer rechaza
    return {
        "tipo_beneficiario": "",
        "tipo_persona": "NATURAL",
        "tipo_identificacion": "CC",
        "numero_identificacion": "99999999",
        "primer_nombre": "INVALIDO",
        "primer_apellido": "TEST",
        "direccion": "Calle 80 No 10-20 Bogotá",
    }


class ExcelImportTests(TestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)

    def _request(self):
        request = self.factory.post("/beneficiarios/importar_excel/")
        force_authenticate(request, user=self.user)
        return request

    def test_import_exitoso_persiste_filas(self):
        archivo = _construir_xlsx(
            [
                _fila_empleado("11111111"),
                _fila_empleado("22222222"),
            ]
        )
        reporte = importar_beneficiarios_xlsx(
            file_obj=archivo,
            empresa=self.empresa,
            request=self._request(),
            created_by="tester",
        )
        self.assertEqual(reporte["creados"], 2)
        self.assertEqual(reporte["errores"], 0)
        self.assertFalse(reporte["rolled_back"])
        self.assertEqual(
            Beneficiario.objects.filter(empresa=self.empresa).count(),
            2,
        )

    def test_normalizacion_quita_puntos_en_identificacion(self):
        archivo = _construir_xlsx(
            [
                {**_fila_empleado(), "numero_identificacion": "12.345.678"},
            ]
        )
        importar_beneficiarios_xlsx(
            file_obj=archivo,
            empresa=self.empresa,
            request=self._request(),
            created_by="tester",
        )
        b = Beneficiario.objects.get(empresa=self.empresa)
        self.assertEqual(b.numero_identificacion, "12345678")

    def test_omite_duplicado_existente(self):
        Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_identificacion="CC",
            numero_identificacion="11111111",
            tipo_persona="NATURAL",
            tipo_beneficiario="EMPLEADO",
            clase_empleado="CARRERA_ADMINISTRATIVA",
            primer_nombre="EXISTE",
            primer_apellido="YA",
            direccion="Calle 80 No 10-20 Bogotá",
            created_by="test",
        )
        archivo = _construir_xlsx(
            [
                _fila_empleado("11111111"),
                _fila_empleado("22222222"),
            ]
        )
        reporte = importar_beneficiarios_xlsx(
            file_obj=archivo,
            empresa=self.empresa,
            request=self._request(),
            created_by="tester",
        )
        self.assertEqual(reporte["creados"], 1)
        self.assertEqual(reporte["omitidos"], 1)
        self.assertEqual(reporte["errores"], 0)

    def test_rollback_atomico_con_strict_true(self):
        archivo = _construir_xlsx(
            [
                _fila_empleado("33333333"),
                _fila_invalida(),
                _fila_empleado("44444444"),
            ]
        )
        reporte = importar_beneficiarios_xlsx(
            file_obj=archivo,
            empresa=self.empresa,
            request=self._request(),
            created_by="tester",
            strict_atomic=True,
        )
        self.assertEqual(reporte["errores"], 1)
        self.assertTrue(reporte["rolled_back"])
        self.assertEqual(reporte["creados"], 0)
        # Nada quedó persistido
        self.assertEqual(
            Beneficiario.objects.filter(empresa=self.empresa).count(),
            0,
        )

    def test_modo_no_estricto_persiste_validos(self):
        archivo = _construir_xlsx(
            [
                _fila_empleado("55555555"),
                _fila_invalida(),
                _fila_empleado("66666666"),
            ]
        )
        reporte = importar_beneficiarios_xlsx(
            file_obj=archivo,
            empresa=self.empresa,
            request=self._request(),
            created_by="tester",
            strict_atomic=False,
        )
        self.assertEqual(reporte["errores"], 1)
        self.assertFalse(reporte["rolled_back"])
        self.assertEqual(reporte["creados"], 2)
        self.assertEqual(
            Beneficiario.objects.filter(empresa=self.empresa).count(),
            2,
        )

    def test_archivo_sin_hoja_beneficiarios_levanta_error(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        assert ws is not None
        ws.title = "Otra"
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        with self.assertRaises(ExcelImportError):
            importar_beneficiarios_xlsx(
                file_obj=buf,
                empresa=self.empresa,
                request=self._request(),
                created_by="tester",
            )

    def test_reporte_incluye_numero_de_fila(self):
        archivo = _construir_xlsx(
            [
                _fila_empleado("77777777"),
                _fila_invalida(),
            ]
        )
        reporte = importar_beneficiarios_xlsx(
            file_obj=archivo,
            empresa=self.empresa,
            request=self._request(),
            created_by="tester",
            strict_atomic=False,
        )
        filas_error = [d for d in reporte["detalles"] if d["status"] == "error"]
        self.assertEqual(len(filas_error), 1)
        self.assertEqual(filas_error[0]["fila"], 3)  # encabezado=1, OK=2, error=3
