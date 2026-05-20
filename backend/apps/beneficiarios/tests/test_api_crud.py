"""
F3.6.2 — Tests de API CRUD para ``BeneficiarioViewSet``.

Verifica:
- Crear NATURAL y JURIDICA (201).
- Listar (200, paginado).
- Recuperar detalle con campos bancarios expuestos.
- Actualizar parcialmente.
- Activar / inactivar vía acciones.
- Parámetro ``page_size`` honrado por la paginación.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_api_crud -v 2 --keepdb
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa

_User: Any = get_user_model()
_SEQ = [800_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa(tag: str = "") -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F362-API {tag} {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"api{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _beneficiario(empresa: Empresa, **overrides) -> Beneficiario:
    n = _nxt()
    defaults = dict(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        clase_empleado="CARRERA_ADMINISTRATIVA",
        primer_nombre="JUAN",
        primer_apellido="PEREZ",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )
    defaults.update(overrides)
    return Beneficiario.objects.create(**defaults)


class BeneficiarioAPICRUDTests(TestCase):
    """CRUD básico vía ViewSet."""

    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa("CRUD")
        self.user = _usuario(self.empresa)
        self.list_view = BeneficiarioViewSet.as_view({"get": "list", "post": "create"})
        self.detail_view = BeneficiarioViewSet.as_view(
            {
                "get": "retrieve",
                "patch": "partial_update",
                "delete": "destroy",
            }
        )
        self.activar_view = BeneficiarioViewSet.as_view({"post": "activar"})
        self.inactivar_view = BeneficiarioViewSet.as_view({"post": "inactivar"})

    # ---------- crear ----------

    def test_crear_persona_natural_devuelve_201(self):
        payload = {
            "tipo_beneficiario": "EMPLEADO",
            "tipo_persona": "NATURAL",
            "tipo_identificacion": "CC",
            "numero_identificacion": str(_nxt()),
            "primer_nombre": "ANA",
            "primer_apellido": "GOMEZ",
            "clase_empleado": "CARRERA_ADMINISTRATIVA",
            "direccion": "Calle 100 No 5-30 Bogotá",
            "estado": "ACTIVO",
        }
        request = self.factory.post("/beneficiarios/", payload, format="json")
        force_authenticate(request, user=self.user)
        response = self.list_view(request)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_crear_persona_juridica_devuelve_201(self):
        payload = {
            "tipo_beneficiario": "PROVEEDOR",
            "tipo_persona": "JURIDICA",
            "tipo_identificacion": "NIT",
            "numero_identificacion": "900123456-8",
            "razon_social": "EMPRESA EJEMPLO SAS",
            "direccion": "Carrera 7 No 30-40 Bogotá",
            "estado": "ACTIVO",
        }
        request = self.factory.post("/beneficiarios/", payload, format="json")
        force_authenticate(request, user=self.user)
        response = self.list_view(request)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    # ---------- listar ----------

    def test_listar_devuelve_solo_beneficiarios_de_la_empresa(self):
        otra = _empresa("OTRA")
        _beneficiario(self.empresa)
        _beneficiario(otra)

        request = self.factory.get("/beneficiarios/")
        force_authenticate(request, user=self.user)
        response = self.list_view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 1)

    def test_listar_respeta_page_size_personalizado(self):
        for _ in range(6):
            _beneficiario(self.empresa)

        request = self.factory.get("/beneficiarios/?page_size=2")
        force_authenticate(request, user=self.user)
        response = self.list_view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertEqual(response.data["count"], 6)

    # ---------- detalle ----------

    def test_detalle_expone_campos_bancarios(self):
        beneficiario = _beneficiario(
            self.empresa,
            metodo_pago="TRANSFERENCIA",
            tipo_cuenta="AHORROS",
            numero_cuenta="1234567890",
        )
        request = self.factory.get(f"/beneficiarios/{beneficiario.pk}/")
        force_authenticate(request, user=self.user)
        response = self.detail_view(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["metodo_pago"], "TRANSFERENCIA")
        self.assertEqual(response.data["tipo_cuenta"], "AHORROS")
        self.assertEqual(response.data["numero_cuenta"], "1234567890")
        self.assertIn("banco_nombre", response.data)

    # ---------- actualizar ----------

    def test_actualizar_parcial_cambia_direccion(self):
        beneficiario = _beneficiario(self.empresa)
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"direccion": "Calle 200 No 50-10 Bogotá"},
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.detail_view(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        beneficiario.refresh_from_db()
        # validate_direccion convierte a mayúsculas
        self.assertEqual(beneficiario.direccion, "CALLE 200 NO 50-10 BOGOTÁ")

    # ---------- activar / inactivar ----------

    def test_inactivar_y_activar(self):
        beneficiario = _beneficiario(self.empresa, estado="ACTIVO")

        # Inactivar
        request = self.factory.post(f"/beneficiarios/{beneficiario.pk}/inactivar/")
        force_authenticate(request, user=self.user)
        response = self.inactivar_view(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        beneficiario.refresh_from_db()
        self.assertEqual(beneficiario.estado, "INACTIVO")

        # Activar
        request = self.factory.post(f"/beneficiarios/{beneficiario.pk}/activar/")
        force_authenticate(request, user=self.user)
        response = self.activar_view(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        beneficiario.refresh_from_db()
        self.assertEqual(beneficiario.estado, "ACTIVO")
