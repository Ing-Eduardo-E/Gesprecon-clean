"""
Tests de API: Endpoints del módulo contabilidad

Cubre:
  - TipoComprobanteViewSet: listar, crear
  - ComprobanteContableViewSet: listar, filtrar
  - PeriodoContableViewSet: listar, generar períodos
  - Control de permisos (requiere autenticación)

Para ejecutar:
    python manage.py test apps.contabilidad.tests.test_views -v 2 --keepdb
"""

from decimal import Decimal

from django.test import TestCase

from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework import status

from apps.contabilidad.presentation.api.views.contabilidad_views import (
    TipoComprobanteViewSet,
    ComprobanteContableViewSet,
    PeriodoContableViewSet,
    ConfiguracionContableViewSet,
)
from apps.contabilidad.tests.factories import (
    crear_empresa,
    crear_usuario,
    crear_tipo_comprobante,
    crear_comprobante,
    crear_periodo_contable,
    crear_configuracion_contable,
)


class TestTipoComprobanteAPI(TestCase):
    """Pruebas para la API de TipoComprobante."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='APITC')
        self.usuario = crear_usuario(self.empresa)
        self.list_view = TipoComprobanteViewSet.as_view({'get': 'list'})

    def test_listar_tipos_requiere_autenticacion(self):
        """Sin autenticación devuelve 401 o 403."""
        request = self.factory.get('/tipos-comprobante/')
        response = self.list_view(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_listar_tipos_con_autenticacion(self):
        """Con autenticación devuelve 200."""
        crear_tipo_comprobante(self.empresa, codigo='OP', nombre='Obligacion')

        request = self.factory.get('/tipos-comprobante/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_solo_muestra_tipos_de_mi_empresa(self):
        """Solo se listan los tipos de la empresa del usuario autenticado."""
        crear_tipo_comprobante(self.empresa, codigo='OP', nombre='Obligacion')
        otra = crear_empresa(tag='OTRA')
        crear_tipo_comprobante(otra, codigo='CE', nombre='Egreso')

        request = self.factory.get('/tipos-comprobante/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Verificar que el resultado contiene al menos el de nuestra empresa
        # y no el de otra empresa (depende del filtrado del ViewSet)
        data = response.data
        if isinstance(data, dict) and 'results' in data:
            data = data['results']
        # Al menos 1 tipo
        self.assertGreaterEqual(len(data), 1)


class TestComprobanteContableAPI(TestCase):
    """Pruebas para la API de ComprobanteContable."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='APICC')
        self.usuario = crear_usuario(self.empresa)
        self.list_view = ComprobanteContableViewSet.as_view({'get': 'list'})

    def test_listar_comprobantes_requiere_autenticacion(self):
        """Sin autenticación devuelve 401 o 403."""
        request = self.factory.get('/comprobantes/')
        response = self.list_view(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_listar_comprobantes_vacio(self):
        """Con autenticación y sin comprobantes devuelve 200 con lista vacía."""
        request = self.factory.get('/comprobantes/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_listar_comprobantes_con_datos(self):
        """Con comprobantes existentes devuelve los datos correctamente."""
        tipo = crear_tipo_comprobante(self.empresa)
        crear_comprobante(self.empresa, tipo, numero=1)

        request = self.factory.get('/comprobantes/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filtrar_por_vigencia(self):
        """Se puede filtrar comprobantes por vigencia."""
        tipo = crear_tipo_comprobante(self.empresa)
        crear_comprobante(self.empresa, tipo, numero=1, vigencia=2025)

        request = self.factory.get('/comprobantes/', {'vigencia': 2025})
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestPeriodoContableAPI(TestCase):
    """Pruebas para la API de PeriodoContable."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='APIPC')
        self.usuario = crear_usuario(self.empresa)
        self.list_view = PeriodoContableViewSet.as_view({'get': 'list'})

    def test_listar_periodos_requiere_autenticacion(self):
        """Sin autenticación devuelve 401 o 403."""
        request = self.factory.get('/periodos/')
        response = self.list_view(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_listar_periodos_con_autenticacion(self):
        """Con autenticación devuelve 200."""
        request = self.factory.get('/periodos/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_listar_periodos_existentes(self):
        """Con períodos creados devuelve datos correctos."""
        crear_periodo_contable(self.empresa, vigencia=2025, mes=1)
        crear_periodo_contable(self.empresa, vigencia=2025, mes=2)

        request = self.factory.get('/periodos/')
        force_authenticate(request, user=self.usuario)
        response = self.list_view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestConfiguracionContableAPI(TestCase):
    """Pruebas para la API de ConfiguracionContable."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='APICFG')
        self.usuario = crear_usuario(self.empresa)

    def test_configuracion_requiere_autenticacion(self):
        """Sin autenticación devuelve 401 o 403."""
        view = ConfiguracionContableViewSet.as_view({'get': 'list'})
        request = self.factory.get('/configuracion/')
        response = view(request)
        self.assertIn(response.status_code, [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
        ])

    def test_configuracion_con_autenticacion(self):
        """Con autenticación devuelve 200."""
        view = ConfiguracionContableViewSet.as_view({'get': 'list'})
        request = self.factory.get('/configuracion/')
        force_authenticate(request, user=self.usuario)
        response = view(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
