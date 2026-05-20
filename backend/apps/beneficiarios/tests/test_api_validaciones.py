"""
F3.6.2 — Tests de validación y filtros para ``BeneficiarioViewSet``.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_api_validaciones -v 2 --keepdb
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
_SEQ = [810_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F362-VAL {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"val{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"v{n}@test.co",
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
        primer_nombre="JUAN",
        primer_apellido="PEREZ",
        direccion="Calle 80 No 10-20 Bogotá",
        ciudad="Bogotá",
        departamento="Cundinamarca",
        estado="ACTIVO",
        created_by="test",
    )
    defaults.update(overrides)
    return Beneficiario.objects.create(**defaults)


class BeneficiarioValidacionesTests(TestCase):
    """Validaciones cruzadas a nivel de serializer."""

    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.create_view = BeneficiarioViewSet.as_view({"post": "create"})

    def _post(self, payload: dict):
        request = self.factory.post("/beneficiarios/", payload, format="json")
        force_authenticate(request, user=self.user)
        return self.create_view(request)

    def test_natural_sin_nombres_devuelve_400(self):
        response = self._post(
            {
                "tipo_beneficiario": "EMPLEADO",
                "tipo_persona": "NATURAL",
                "tipo_identificacion": "CC",
                "numero_identificacion": str(_nxt()),
                "direccion": "Calle 80 No 10-20 Bogotá",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_juridica_sin_razon_social_devuelve_400(self):
        response = self._post(
            {
                "tipo_beneficiario": "PROVEEDOR",
                "tipo_persona": "JURIDICA",
                "tipo_identificacion": "NIT",
                "numero_identificacion": "900111222-1",
                "direccion": "Calle 80 No 10-20 Bogotá",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("razon_social", response.data)

    def test_identificacion_con_puntos_es_rechazada_por_regex(self):
        """El RegexValidator del modelo (heredado por el serializer) rechaza
        puntos antes de normalizar — esto es deseado: el frontend ya muestra
        un input que solo acepta dígitos/guion. La normalización por puntos
        sigue cubierta a nivel modelo en test_identificacion_unique."""
        response = self._post(
            {
                "tipo_beneficiario": "PROVEEDOR",
                "tipo_persona": "JURIDICA",
                "tipo_identificacion": "NIT",
                "numero_identificacion": "900.123.456-8",
                "razon_social": "EMPRESA X SAS",
                "direccion": "Carrera 7 No 30-40 Bogotá",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("numero_identificacion", response.data)

    def test_identificacion_bien_formada_se_persiste(self):
        response = self._post(
            {
                "tipo_beneficiario": "PROVEEDOR",
                "tipo_persona": "JURIDICA",
                "tipo_identificacion": "NIT",
                "numero_identificacion": "900123456-8",
                "razon_social": "EMPRESA X SAS",
                "direccion": "Carrera 7 No 30-40 Bogotá",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["numero_identificacion"], "900123456-8")


class BeneficiarioFiltrosTests(TestCase):
    """FilterSet avanzado + SearchFilter."""

    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.list_view = BeneficiarioViewSet.as_view({"get": "list"})

        _beneficiario(
            self.empresa,
            primer_nombre="ALICE",
            primer_apellido="GARCIA",
            ciudad="Medellín",
            departamento="Antioquia",
        )
        _beneficiario(
            self.empresa,
            primer_nombre="BOB",
            primer_apellido="LOPEZ",
            ciudad="Bogotá",
            departamento="Cundinamarca",
            tipo_beneficiario="PROVEEDOR",
            tipo_persona="JURIDICA",
            razon_social="BOB SAS",
            numero_identificacion="900999888-5",
            tipo_identificacion="NIT",
            estado="ACTIVO",
        )
        _beneficiario(
            self.empresa,
            primer_nombre="CARLOS",
            primer_apellido="MARTINEZ",
            ciudad="Bogotá",
            departamento="Cundinamarca",
            estado="INACTIVO",
        )

    def _get(self, qs: str = ""):
        request = self.factory.get(f"/beneficiarios/{qs}")
        force_authenticate(request, user=self.user)
        return self.list_view(request)

    def test_filtro_ciudad_icontains(self):
        response = self._get("?ciudad=medel")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["primer_nombre"], "ALICE")

    def test_filtro_departamento_icontains(self):
        response = self._get("?departamento=cundin")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    def test_filtro_responsable_solo_empleados_activos(self):
        response = self._get("?responsable=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # ALICE (EMPLEADO + ACTIVO) sí; CARLOS (INACTIVO) no; BOB (PROVEEDOR) no
        results = response.data["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["primer_nombre"], "ALICE")

    def test_search_por_apellido(self):
        response = self._get("?search=lopez")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_search_por_numero_identificacion(self):
        response = self._get("?search=900999")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_filtro_estado_combinado_con_tipo_beneficiario(self):
        response = self._get("?estado=ACTIVO&tipo_beneficiario=PROVEEDOR")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["primer_nombre"], "BOB")
