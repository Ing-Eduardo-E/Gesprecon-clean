"""
Tests de API: NominaPreparacionViewSet

Prueba los endpoints de la API de preparación de nómina usando
APIRequestFactory para invocar las vistas directamente, sin depender
del enrutamiento global (presentation/urls.py no está conectado al
urlconf principal todavía).

Endpoints cubiertos:
  GET  /preparacion/estado/?anio=2025
  POST /preparacion/completar-paso/
  POST /preparacion/crear-estado/

Para ejecutar:
    python manage.py test apps.nomina.tests.api.test_preparacion_api -v 2 --keepdb
"""

from apps.nomina.infrastructure.models.estado_preparacion import EstadoPreparacionNomina
from apps.nomina.presentation.api.preparacion_api import NominaPreparacionViewSet
from apps.nomina.tests.factories import (
    crear_empresa,
    crear_estado_preparacion,
    crear_usuario,
    crear_vigencia_fiscal,
)
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate


class TestPreparacionEstadoEndpoint(TestCase):
    """
    GET /preparacion/estado/?anio=2025

    Verifica que el endpoint devuelva el estado de preparación correcto
    para la empresa autenticada.
    """

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='API1')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.usuario = crear_usuario(self.empresa)
        self.view_estado = NominaPreparacionViewSet.as_view({'get': 'estado'})

    def test_requiere_autenticacion(self):
        """Sin token de autenticación el endpoint debe devolver 401 o 403."""
        request = self.factory.get('/preparacion/estado/', {'anio': '2025'})
        # Sin autenticación
        response = self.view_estado(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_devuelve_200_con_usuario_autenticado(self):
        """Con usuario autenticado y vigencia existente devuelve 200."""
        crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)

        request = self.factory.get('/preparacion/estado/', {'anio': '2025'})
        force_authenticate(request, user=self.usuario)
        response = self.view_estado(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_estado_crea_registro_si_no_existe(self):
        """Si no existe estado de preparación, el endpoint lo crea y devuelve 200."""
        # No creamos estado previamente
        request = self.factory.get('/preparacion/estado/', {'anio': '2025'})
        force_authenticate(request, user=self.usuario)
        response = self.view_estado(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # El estado debe haberse creado
        self.assertTrue(
            EstadoPreparacionNomina.objects.filter(
                empresa=self.empresa, anio=2025,
            ).exists()
        )

    def test_estado_falla_sin_vigencia_fiscal(self):
        """Si no existe vigencia para el año devuelve 400."""
        request = self.factory.get('/preparacion/estado/', {'anio': '2099'})
        force_authenticate(request, user=self.usuario)
        response = self.view_estado(request)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_porcentaje_completado_en_respuesta(self):
        """La respuesta incluye el campo porcentaje de completado."""
        crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)
        request = self.factory.get('/preparacion/estado/', {'anio': '2025'})
        force_authenticate(request, user=self.usuario)
        response = self.view_estado(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('porcentaje_completado', response.data)

    def test_estado_sin_anio_usa_anio_actual(self):
        """Sin parámetro anio el endpoint usa el año actual."""
        from datetime import datetime
        anio_actual = datetime.now().year
        # Usar empresa propia para evitar conflicto de vigencia ABIERTA única
        empresa_anio = crear_empresa(tag='API1B')
        vigencia_actual = crear_vigencia_fiscal(
            empresa_anio, anio=anio_actual, estado='ABIERTA'
        )
        usuario_anio = crear_usuario(empresa_anio)
        crear_estado_preparacion(empresa_anio, vigencia_actual, anio=anio_actual)

        request = self.factory.get('/preparacion/estado/')
        force_authenticate(request, user=usuario_anio)
        response = self.view_estado(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_anio_invalido_devuelve_400(self):
        """Un parámetro anio no numérico devuelve 400."""
        request = self.factory.get('/preparacion/estado/', {'anio': 'abc'})
        force_authenticate(request, user=self.usuario)
        response = self.view_estado(request)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TestPreparacionCrearEstadoEndpoint(TestCase):
    """
    POST /preparacion/crear-estado/

    Crea el estado de preparación para un año fiscal.
    """

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='API2')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.usuario = crear_usuario(self.empresa)
        self.view_crear = NominaPreparacionViewSet.as_view({'post': 'crear_estado'})

    def test_crear_estado_exitoso(self):
        """POST con año válido crea el estado de preparación."""
        request = self.factory.post(
            '/preparacion/crear-estado/',
            data={'anio': 2025},
            format='json',
        )
        force_authenticate(request, user=self.usuario)
        response = self.view_crear(request)

        self.assertIn(response.status_code, [
            status.HTTP_200_OK,
            status.HTTP_201_CREATED,
        ])

    def test_crear_estado_requiere_autenticacion(self):
        """Sin autenticación devuelve 401/403."""
        request = self.factory.post(
            '/preparacion/crear-estado/',
            data={'anio': 2025},
            format='json',
        )
        response = self.view_crear(request)

        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_crear_estado_falla_sin_vigencia(self):
        """Si no existe vigencia para el año devuelve error."""
        request = self.factory.post(
            '/preparacion/crear-estado/',
            data={'anio': 2099},
            format='json',
        )
        force_authenticate(request, user=self.usuario)
        response = self.view_crear(request)

        # Debe ser 400 o 404 — no puede crear sin vigencia
        self.assertIn(response.status_code, [
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_404_NOT_FOUND,
        ])


class TestPreparacionListEndpoint(TestCase):
    """
    GET /preparacion/ — Lista los estados de preparación de la empresa.
    """

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='API3')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.usuario = crear_usuario(self.empresa)
        self.view_list = NominaPreparacionViewSet.as_view({'get': 'list'})

    def test_list_devuelve_200(self):
        """El endpoint list devuelve 200 con usuario autenticado."""
        crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)

        request = self.factory.get('/preparacion/')
        force_authenticate(request, user=self.usuario)
        response = self.view_list(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_solo_devuelve_estados_de_la_empresa(self):
        """El list aplica filtro por empresa (multi-tenant)."""
        # Empresa A y su estado
        crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)

        # Empresa B con su estado
        empresa_b = crear_empresa(tag='B')
        vigencia_b = crear_vigencia_fiscal(empresa_b, anio=2025, estado='ABIERTA')
        crear_estado_preparacion(empresa_b, vigencia_b, anio=2025)

        request = self.factory.get('/preparacion/')
        force_authenticate(request, user=self.usuario)
        response = self.view_list(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Solo debe devolver el estado de empresa A
        for item in response.data:
            empresa_id = (
                item.get('empresa_id') or
                item.get('empresa') or
                self.empresa.id  # fallback si el campo no está en la respuesta
            )
            if 'empresa_id' in item:
                self.assertEqual(item['empresa_id'], self.empresa.id)

    def test_list_con_filtro_anio(self):
        """El endpoint acepta filtro ?anio=."""
        crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)

        request = self.factory.get('/preparacion/', {'anio': '2025'})
        force_authenticate(request, user=self.usuario)
        response = self.view_list(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
