"""
Vistas DRF para el Cierre de Vigencia Fiscal
Módulo Presupuestal - GESPRECON

Endpoints:
- GET  preview/  → Resumen de lo que ocurrirá al cerrar la vigencia
- POST ejecutar/ → Ejecuta el cierre completo (transacción atómica)
"""
import logging

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.comun.models.vigencia_fiscal import VigenciaFiscal
from apps.comun.permissions import HasPermiso
from apps.presupuestal.application.use_cases.cierre_vigencia.cierre_vigencia_use_case import (
    CierreVigenciaError,
    CierreVigenciaUseCase,
)

logger = logging.getLogger('apps.presupuestal.cierre_vigencia')


class CierreVigenciaPreviewView(APIView):
    """
    GET /api/presupuestal/cierre-vigencia/preview/?vigencia_cierre_id=<id>&vigencia_nueva_id=<id>

    Retorna un resumen de la situación presupuestal antes del cierre:
    - CDPs certificados sin RP (se anularán)
    - CDPs elaborados pendientes (advertencia)
    - RPs con saldo que se convertirán en Reservas
    - OPs causadas que se convertirán en Cuentas por Pagar
    - PPs en estado ELABORADO (bloqueante)
    - Reservas vencidas que se fenecerán
    - Estado de límites Art. 78
    """
    permission_classes = [IsAuthenticated, HasPermiso('presupuesto.aprobar')]

    def get(self, request):
        empresa = request.user.empresa
        if not empresa:
            return Response(
                {'error': 'El usuario no tiene empresa asociada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        vigencia_cierre_id = request.query_params.get('vigencia_cierre_id')
        vigencia_nueva_id = request.query_params.get('vigencia_nueva_id')

        if not vigencia_cierre_id or not vigencia_nueva_id:
            return Response(
                {'error': 'Se requieren los parámetros vigencia_cierre_id y vigencia_nueva_id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            vigencia_cierre = VigenciaFiscal.objects.get(
                id=vigencia_cierre_id, empresa=empresa
            )
        except VigenciaFiscal.DoesNotExist:
            return Response(
                {'error': f'Vigencia de cierre con id {vigencia_cierre_id} no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            vigencia_nueva = VigenciaFiscal.objects.get(
                id=vigencia_nueva_id, empresa=empresa
            )
        except VigenciaFiscal.DoesNotExist:
            return Response(
                {'error': f'Vigencia nueva con id {vigencia_nueva_id} no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            use_case = CierreVigenciaUseCase(
                empresa=empresa,
                vigencia_cierre=vigencia_cierre,
                vigencia_nueva=vigencia_nueva,
                usuario=request.user,
            )
            # Solo validar precondiciones y generar preview (sin ejecutar)
            use_case._validar_precondiciones()
            resumen = use_case.generar_resumen_preview()
        except CierreVigenciaError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.exception('Error al generar preview de cierre de vigencia')
            return Response(
                {'error': f'Error interno al generar preview: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response({
            'vigencia_cierre': {
                'id': vigencia_cierre.id,
                'anio': vigencia_cierre.anio,
                'estado': vigencia_cierre.estado,
            },
            'vigencia_nueva': {
                'id': vigencia_nueva.id,
                'anio': vigencia_nueva.anio,
                'estado': vigencia_nueva.estado,
            },
            'resumen': resumen,
        })


class CierreVigenciaExecuteView(APIView):
    """
    POST /api/presupuestal/cierre-vigencia/ejecutar/

    Body JSON:
    {
        "vigencia_cierre_id": <int>,
        "vigencia_nueva_id": <int>,
        "acto_administrativo_id": <int|null>  (opcional)
    }

    Ejecuta el cierre completo de la vigencia fiscal dentro de una
    transacción atómica. Retorna un resumen detallado de cada paso.
    """
    permission_classes = [IsAuthenticated, HasPermiso('presupuesto.aprobar')]

    def post(self, request):
        empresa = request.user.empresa
        if not empresa:
            return Response(
                {'error': 'El usuario no tiene empresa asociada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        vigencia_cierre_id = request.data.get('vigencia_cierre_id')
        vigencia_nueva_id = request.data.get('vigencia_nueva_id')
        acto_administrativo_id = request.data.get('acto_administrativo_id')

        if not vigencia_cierre_id or not vigencia_nueva_id:
            return Response(
                {'error': 'Se requieren vigencia_cierre_id y vigencia_nueva_id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Obtener vigencias
        try:
            vigencia_cierre = VigenciaFiscal.objects.get(
                id=vigencia_cierre_id, empresa=empresa
            )
        except VigenciaFiscal.DoesNotExist:
            return Response(
                {'error': f'Vigencia de cierre con id {vigencia_cierre_id} no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            vigencia_nueva = VigenciaFiscal.objects.get(
                id=vigencia_nueva_id, empresa=empresa
            )
        except VigenciaFiscal.DoesNotExist:
            return Response(
                {'error': f'Vigencia nueva con id {vigencia_nueva_id} no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Obtener acto administrativo (opcional)
        acto_administrativo = None
        if acto_administrativo_id:
            from apps.presupuestal.infrastructure.models.acto_administrativo_model import (
                ActoAdministrativo,
            )
            try:
                acto_administrativo = ActoAdministrativo.objects.get(
                    id=acto_administrativo_id, empresa=empresa
                )
            except ActoAdministrativo.DoesNotExist:
                return Response(
                    {'error': f'Acto administrativo con id {acto_administrativo_id} no encontrado.'},
                    status=status.HTTP_404_NOT_FOUND,
                )

        # Ejecutar cierre
        try:
            use_case = CierreVigenciaUseCase(
                empresa=empresa,
                vigencia_cierre=vigencia_cierre,
                vigencia_nueva=vigencia_nueva,
                usuario=request.user,
                acto_administrativo=acto_administrativo,
            )
            resultado = use_case.ejecutar()
        except CierreVigenciaError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.exception('Error al ejecutar cierre de vigencia')
            return Response(
                {'error': f'Error durante el cierre de vigencia: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(resultado, status=status.HTTP_200_OK)
