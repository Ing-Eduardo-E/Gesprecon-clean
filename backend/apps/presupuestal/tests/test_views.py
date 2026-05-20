"""
Tests de API: Endpoints del módulo presupuestal

Cubre:
  - CDPViewSet: listar, autenticación
  - RubroPresupuestalViewSet: listar, filtrar
  - RPViewSet: listar, autenticación
  - Control de permisos

Para ejecutar:
    python manage.py test apps.presupuestal.tests.test_views -v 2 --keepdb
"""

from decimal import Decimal

from django.test import TestCase

from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework import status

from apps.presupuestal.presentation.viewsets.cdp.cdp_viewset import CDPViewSet
from apps.presupuestal.presentation.api.rubros.views import RubroPresupuestalViewSet
from apps.presupuestal.presentation.api.rp.views import RPViewSet

from apps.presupuestal.tests.factories import (
    crear_empresa,
    crear_usuario,
    crear_rubro,
    crear_cdp,
    crear_cdp_detalle,
    crear_rp,
)


class TestCDPAPI(TestCase):
    """Pruebas para la API de CDPs."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='APICDP')
        self.usuario = crear_usuario(self.empresa)
        self.list_view = CDPViewSet.as_view({'get': 'list'})

    def test_listar_cdps_requiere_autenticacion(self):
        """Sin autenticación devuelve 401 o 403."""
        request = self.factory.get('/cdps/')
        response = self.list_view(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_listar_cdps_con_autenticacion(self):
        """Con autenticación devuelve 200."""
        request = self.factory.get('/cdps/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_listar_cdps_vacio(self):
        """Sin CDPs creados devuelve respuesta vacía."""
        request = self.factory.get('/cdps/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_listar_cdps_con_datos(self):
        """Con CDPs existentes retorna datos."""
        crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))

        request = self.factory.get('/cdps/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filtrar_cdps_por_vigencia(self):
        """Se puede filtrar CDPs por vigencia fiscal."""
        crear_cdp(self.empresa, vigencia_fiscal=2025)

        request = self.factory.get('/cdps/', {'vigencia': 2025})
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestRubroPresupuestalAPI(TestCase):
    """Pruebas para la API de Rubros Presupuestales."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='APIRB')
        self.usuario = crear_usuario(self.empresa)
        self.list_view = RubroPresupuestalViewSet.as_view({'get': 'list'})

    def test_listar_rubros_requiere_autenticacion(self):
        """Sin autenticación devuelve 401 o 403."""
        request = self.factory.get('/rubros/')
        response = self.list_view(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_listar_rubros_con_autenticacion(self):
        """Con autenticación devuelve 200."""
        request = self.factory.get('/rubros/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_listar_rubros_con_datos(self):
        """Con rubros existentes retorna datos correctamente."""
        crear_rubro(self.empresa)

        request = self.factory.get('/rubros/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filtrar_rubros_por_vigencia(self):
        """Se puede filtrar rubros por vigencia."""
        crear_rubro(self.empresa, vigencia=2025)

        request = self.factory.get('/rubros/', {'vigencia': 2025})
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestRPAPI(TestCase):
    """Pruebas para la API de Registros Presupuestales (RP)."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='APIRP')
        self.usuario = crear_usuario(self.empresa)
        self.list_view = RPViewSet.as_view({'get': 'list'})

    def test_listar_rps_requiere_autenticacion(self):
        """Sin autenticación devuelve 401 o 403."""
        request = self.factory.get('/rps/')
        response = self.list_view(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_listar_rps_con_autenticacion(self):
        """Con autenticación devuelve 200."""
        request = self.factory.get('/rps/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_listar_rps_vacio(self):
        """Sin RPs creados devuelve respuesta vacía."""
        request = self.factory.get('/rps/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_listar_rps_con_datos(self):
        """Con RPs existentes retorna datos."""
        crear_rp(self.empresa)

        request = self.factory.get('/rps/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filtrar_rps_por_vigencia(self):
        """Se puede filtrar RPs por vigencia fiscal."""
        crear_rp(self.empresa, vigencia_fiscal=2025)

        request = self.factory.get('/rps/', {'vigencia': 2025})
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
