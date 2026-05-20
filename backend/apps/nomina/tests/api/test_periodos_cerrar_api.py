"""
Tests para el endpoint POST /api/nomina/periodos/{id}/cerrar/

Cubre:
- Autenticacion requerida
- Validacion de estado del periodo
- Cierre exitoso desde estado 'aprobado'
- Cierre exitoso desde estado 'pagado'

Sigue el patron de APIRequestFactory + force_authenticate establecido en
test_preparacion_api.py, sin depender del enrutamiento global.

Para ejecutar:
    python manage.py test apps.nomina.tests.api.test_periodos_cerrar_api -v 2 --keepdb
    pytest apps/nomina/tests/api/test_periodos_cerrar_api.py -v
"""

from datetime import date
from unittest.mock import MagicMock, patch

from apps.nomina.infrastructure.models.nomina import PeriodoNomina
from apps.nomina.presentation.api.nomina_views import PeriodoNominaViewSet
from apps.nomina.tests.factories import (
    crear_empresa,
    crear_usuario,
    crear_vigencia_fiscal,
)
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

# Ruta de importacion del servicio tal como lo usa la vista
_NOMINA_SERVICE_PATH = (
    'apps.nomina.application.services.nomina_service.NominaService.cerrar_periodo'
)


def _crear_periodo(empresa, estado):
    """
    Crea un PeriodoNomina con el estado indicado, sin pasar por el flujo
    de calculo.  Suficiente para probar la logica de transicion de estado
    en el endpoint.
    """
    n = empresa.pk
    return PeriodoNomina.objects.create(
        empresa=empresa,
        anio=2025,
        mes=1,
        tipo_periodo=PeriodoNomina.TipoPeriodo.MENSUAL,
        codigo=f'2025-01-M-{n}-{estado}',
        fecha_inicio=date(2025, 1, 1),
        fecha_fin=date(2025, 1, 31),
        estado=estado,
    )


class TestCerrarPeriodoEndpoint(TestCase):
    """
    POST /api/nomina/periodos/{id}/cerrar/

    Usa APIRequestFactory para invocar la vista directamente sin necesidad
    de que el urlconf global incluya las rutas de nomina.
    """

    def setUp(self):
        self.factory = APIRequestFactory()
        self.empresa = crear_empresa(tag='cerrar')
        crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.usuario = crear_usuario(self.empresa)
        # Vista para la accion 'cerrar' (detail=True → necesita pk)
        self.view_cerrar = PeriodoNominaViewSet.as_view({'post': 'cerrar'})

    # ------------------------------------------------------------------
    # Test 1: Sin autenticacion -> 401
    # ------------------------------------------------------------------

    def test_cerrar_sin_autenticacion_retorna_401(self):
        """Endpoint protegido: requiere JWT valido."""
        periodo = _crear_periodo(self.empresa, PeriodoNomina.EstadoPeriodo.APROBADO)

        request = self.factory.post(f'/nomina/periodos/{periodo.pk}/cerrar/')
        # NO se llama a force_authenticate
        response = self.view_cerrar(request, pk=periodo.pk)

        self.assertIn(
            response.status_code,
            [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN],
            msg=(
                f'Se esperaba 401 o 403 sin autenticacion, '
                f'se obtuvo {response.status_code}'
            ),
        )

    # ------------------------------------------------------------------
    # Test 2: Estado invalido (borrador) -> 400
    # ------------------------------------------------------------------

    def test_cerrar_estado_invalido_retorna_400(self):
        """No se puede cerrar un periodo en estado 'borrador'."""
        periodo = _crear_periodo(self.empresa, PeriodoNomina.EstadoPeriodo.BORRADOR)

        request = self.factory.post(
            f'/nomina/periodos/{periodo.pk}/cerrar/',
            format='json',
        )
        force_authenticate(request, user=self.usuario)
        # El servicio real lanzara ValidationError porque el estado no es valido;
        # no necesitamos mock aqui — la vista debe devolver 400.
        response = self.view_cerrar(request, pk=periodo.pk)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            msg=(
                f'Se esperaba 400 para periodo en borrador, '
                f'se obtuvo {response.status_code}. '
                f'Respuesta: {getattr(response, "data", None)}'
            ),
        )
        # El mensaje de error debe mencionar el estado
        error_text = str(getattr(response, 'data', ''))
        self.assertTrue(
            'borrador' in error_text.lower() or 'estado' in error_text.lower(),
            msg=f'El mensaje de error no menciona el estado. Respuesta: {error_text}',
        )

    # ------------------------------------------------------------------
    # Test 3: Cierre exitoso desde estado 'aprobado' -> 200
    # ------------------------------------------------------------------

    def test_cerrar_estado_aprobado_retorna_200(self):
        """Cierre normal desde el flujo estandar (estado 'aprobado')."""
        periodo = _crear_periodo(self.empresa, PeriodoNomina.EstadoPeriodo.APROBADO)

        # Mock del servicio para aislar de la infraestructura presupuestal
        periodo_cerrado = MagicMock()
        periodo_cerrado.pk = periodo.pk
        periodo_cerrado.estado = PeriodoNomina.EstadoPeriodo.CERRADO

        with patch(_NOMINA_SERVICE_PATH, return_value=periodo_cerrado):
            request = self.factory.post(
                f'/nomina/periodos/{periodo.pk}/cerrar/',
                format='json',
            )
            force_authenticate(request, user=self.usuario)
            response = self.view_cerrar(request, pk=periodo.pk)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            msg=(
                f'Se esperaba 200 al cerrar periodo aprobado, '
                f'se obtuvo {response.status_code}. '
                f'Respuesta: {getattr(response, "data", None)}'
            ),
        )

    # ------------------------------------------------------------------
    # Test 4: Estado 'pagado' tambien permite cierre -> 200
    # ------------------------------------------------------------------

    def test_cerrar_estado_pagado_tambien_permite_cierre(self):
        """El backend acepta tanto 'aprobado' como 'pagado' para cerrar."""
        periodo = _crear_periodo(self.empresa, PeriodoNomina.EstadoPeriodo.PAGADO)

        periodo_cerrado = MagicMock()
        periodo_cerrado.pk = periodo.pk
        periodo_cerrado.estado = PeriodoNomina.EstadoPeriodo.CERRADO

        with patch(_NOMINA_SERVICE_PATH, return_value=periodo_cerrado):
            request = self.factory.post(
                f'/nomina/periodos/{periodo.pk}/cerrar/',
                format='json',
            )
            force_authenticate(request, user=self.usuario)
            response = self.view_cerrar(request, pk=periodo.pk)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            msg=(
                f'Se esperaba 200 al cerrar periodo pagado, '
                f'se obtuvo {response.status_code}. '
                f'Respuesta: {getattr(response, "data", None)}'
            ),
        )
