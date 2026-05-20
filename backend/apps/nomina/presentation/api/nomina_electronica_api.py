"""
API de Nómina Electrónica Colombia.

Endpoints para gestión de documentos de nómina electrónica DIAN.

Endpoints disponibles:
    GET    /api/nomina/nomina-electronica/                  Lista documentos
    GET    /api/nomina/nomina-electronica/{id}/             Detalle documento
    POST   /api/nomina/nomina-electronica/generar/          Genera para un empleado
    POST   /api/nomina/nomina-electronica/generar-periodo/  Genera masivamente
    POST   /api/nomina/nomina-electronica/{id}/enviar/      Envía a DIAN
    POST   /api/nomina/nomina-electronica/enviar-pendientes/ Envía todos pendientes
    GET    /api/nomina/nomina-electronica/{id}/consultar-estado/ Consulta estado DIAN
    POST   /api/nomina/nomina-electronica/nota-ajuste/      Genera nota de ajuste
    GET    /api/nomina/nomina-electronica/configuracion/    Ver configuración
    PATCH  /api/nomina/nomina-electronica/configuracion/    Actualizar configuración
    GET    /api/nomina/nomina-electronica/estadisticas/     Estadísticas por periodo
    GET    /api/nomina/nomina-electronica/{id}/descargar-xml/ Descarga XML
"""

import logging

from apps.nomina.application.services.nomina_electronica_service import (
    NominaElectronicaService,
)
from apps.nomina.infrastructure.models import (
    ConfigNominaElectronica,
    DocumentoNominaElectronica,
    NominaEmpleado,
    PeriodoNomina,
)
from apps.nomina.presentation.serializers.nomina_electronica_serializers import (
    ConfigNESerializer,
    DocumentoNEDetailSerializer,
    DocumentoNEListSerializer,
    GenerarDocumentoSerializer,
    GenerarPeriodoSerializer,
    NotaAjusteSerializer,
)
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

logger = logging.getLogger(__name__)


class NominaElectronicaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para gestión de Documentos de Nómina Electrónica.

    Proporciona operaciones de lectura y acciones personalizadas
    para generar, enviar y consultar documentos electrónicos.
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['estado_dian', 'tipo_documento', 'periodo']
    search_fields = ['numero_completo', 'empleado__codigo', 'cune']
    ordering_fields = ['numero', 'fecha_generacion', 'estado_dian', 'total_pagar']
    ordering = ['-numero']

    def get_queryset(self):
        """Filtra documentos por empresa del usuario."""
        empresa = getattr(self.request.user, 'empresa', None)
        if not empresa:
            return DocumentoNominaElectronica.objects.none()

        return DocumentoNominaElectronica.objects.filter(
            empresa=empresa
        ).select_related(
            'empleado',
            'empleado__beneficiario',
            'periodo',
        ).order_by('-numero')

    def get_serializer_class(self):
        """Retorna serializer según la acción."""
        if self.action == 'retrieve':
            return DocumentoNEDetailSerializer
        return DocumentoNEListSerializer

    def _get_service(self) -> NominaElectronicaService:
        """Obtiene instancia del servicio."""
        empresa = getattr(self.request.user, 'empresa', None)
        if not empresa:
            raise ValueError('Usuario sin empresa asignada')
        return NominaElectronicaService(empresa.id)

    @action(detail=False, methods=['post'], url_path='generar')
    def generar(self, request):
        """
        Genera documento electrónico para un empleado específico.

        POST /api/nomina/nomina-electronica/generar/
        {
            "nomina_empleado_id": 123
        }
        """
        serializer = GenerarDocumentoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        nomina_empleado_id = serializer.validated_data['nomina_empleado_id']

        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            nomina = NominaEmpleado.objects.get(
                id=nomina_empleado_id,
                empresa=empresa,
            )
        except NominaEmpleado.DoesNotExist:
            return Response(
                {'error': 'Nómina de empleado no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            service = self._get_service()
            resultado = service.generar_documento(
                nomina_empleado=nomina,
                usuario=request.user,
            )

            if resultado.exitoso:
                return Response({
                    'mensaje': resultado.mensaje,
                    'documento_id': resultado.documento_id,
                    'numero_documento': resultado.numero_documento,
                    'cune': resultado.cune,
                })
            else:
                return Response({
                    'error': resultado.mensaje,
                    'errores': resultado.errores,
                }, status=status.HTTP_400_BAD_REQUEST)

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'], url_path='generar-periodo')
    def generar_periodo(self, request):
        """
        Genera documentos electrónicos para todos los empleados de un periodo.

        POST /api/nomina/nomina-electronica/generar-periodo/
        {
            "periodo_id": 123,
            "empleados_ids": [1, 2, 3]  // Opcional
        }
        """
        serializer = GenerarPeriodoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        periodo_id = serializer.validated_data['periodo_id']
        empleados_ids = serializer.validated_data.get('empleados_ids')

        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validar periodo
        try:
            PeriodoNomina.objects.get(id=periodo_id, empresa=empresa)
        except PeriodoNomina.DoesNotExist:
            return Response(
                {'error': 'Periodo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            service = self._get_service()
            resumen = service.generar_documentos_periodo(
                periodo_id=periodo_id,
                usuario=request.user,
                empleados_ids=empleados_ids,
            )

            return Response({
                'mensaje': f'{resumen.exitosos} documentos generados, {resumen.fallidos} fallidos',
                'total_procesados': resumen.total_procesados,
                'exitosos': resumen.exitosos,
                'fallidos': resumen.fallidos,
                'resultados': [
                    {
                        'exitoso': r.exitoso,
                        'documento_id': r.documento_id,
                        'numero_documento': r.numero_documento,
                        'mensaje': r.mensaje,
                        'errores': r.errores,
                    }
                    for r in resumen.resultados
                ]
            })

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='enviar')
    def enviar(self, request, pk=None):
        """
        Envía un documento específico a DIAN.

        POST /api/nomina/nomina-electronica/{id}/enviar/
        """
        try:
            service = self._get_service()
            resultado = service.enviar_documento(int(pk))

            if resultado.exitoso:
                return Response({
                    'mensaje': resultado.mensaje,
                    'documento_id': resultado.documento_id,
                    'numero_documento': resultado.numero_documento,
                    'cune': resultado.cune,
                    'track_id': resultado.track_id,
                    'estado_dian': resultado.estado_dian,
                    'tiempo_ms': resultado.tiempo_ms,
                })
            else:
                return Response({
                    'error': resultado.mensaje,
                    'errores': resultado.errores,
                    'estado_dian': resultado.estado_dian,
                }, status=status.HTTP_400_BAD_REQUEST)

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'], url_path='enviar-pendientes')
    def enviar_pendientes(self, request):
        """
        Envía todos los documentos pendientes a DIAN.

        POST /api/nomina/nomina-electronica/enviar-pendientes/
        {
            "limite": 50,
            "periodo_id": 123  // Opcional
        }
        """
        limite = int(request.data.get('limite', 50))
        periodo_id = request.data.get('periodo_id')

        try:
            service = self._get_service()
            resultados = service.enviar_pendientes(
                limite=limite,
                periodo_id=periodo_id,
            )

            exitosos = sum(1 for r in resultados if r.exitoso)
            fallidos = len(resultados) - exitosos

            return Response({
                'mensaje': f'{exitosos} enviados correctamente, {fallidos} fallidos',
                'total': len(resultados),
                'exitosos': exitosos,
                'fallidos': fallidos,
                'resultados': [
                    {
                        'documento_id': r.documento_id,
                        'numero_documento': r.numero_documento,
                        'exitoso': r.exitoso,
                        'estado_dian': r.estado_dian,
                        'mensaje': r.mensaje,
                    }
                    for r in resultados
                ]
            })

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'], url_path='consultar-estado')
    def consultar_estado(self, request, pk=None):
        """
        Consulta el estado de un documento en DIAN.

        GET /api/nomina/nomina-electronica/{id}/consultar-estado/
        """
        try:
            service = self._get_service()
            resultado = service.consultar_estado_dian(int(pk))

            return Response({
                'documento_id': resultado.documento_id,
                'numero_documento': resultado.numero_documento,
                'cune': resultado.cune,
                'track_id': resultado.track_id,
                'estado_dian': resultado.estado_dian,
                'mensaje': resultado.mensaje,
                'errores': resultado.errores,
                'tiempo_ms': resultado.tiempo_ms,
            })

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'], url_path='nota-ajuste')
    def nota_ajuste(self, request):
        """
        Genera una nota de ajuste para un documento existente.

        POST /api/nomina/nomina-electronica/nota-ajuste/
        {
            "documento_original_id": 123,
            "nomina_empleado_id": 456  // Con valores corregidos
        }
        """
        serializer = NotaAjusteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        documento_original_id = serializer.validated_data['documento_original_id']
        nomina_empleado_id = serializer.validated_data['nomina_empleado_id']
        tipo_nota = serializer.validated_data.get('tipo_nota', 'reemplazo')

        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            nomina = NominaEmpleado.objects.get(
                id=nomina_empleado_id,
                empresa=empresa,
            )
        except NominaEmpleado.DoesNotExist:
            return Response(
                {'error': 'Nómina de empleado no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            service = self._get_service()
            resultado = service.generar_nota_ajuste(
                documento_original_id=documento_original_id,
                nomina_empleado=nomina,
                usuario=request.user,
                tipo_nota=tipo_nota,
            )

            if resultado.exitoso:
                return Response({
                    'mensaje': resultado.mensaje,
                    'documento_id': resultado.documento_id,
                    'numero_documento': resultado.numero_documento,
                    'cune': resultado.cune,
                })
            else:
                return Response({
                    'error': resultado.mensaje,
                    'errores': resultado.errores,
                }, status=status.HTTP_400_BAD_REQUEST)

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get', 'patch'], url_path='configuracion')
    def configuracion(self, request):
        """
        Ver o actualizar configuración de nómina electrónica.

        GET /api/nomina/nomina-electronica/configuracion/
        PATCH /api/nomina/nomina-electronica/configuracion/
        """
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        config, created = ConfigNominaElectronica.objects.get_or_create(
            empresa=empresa,
            defaults={
                'ambiente': 'pruebas',
                'proveedor': 'dian',
            }
        )

        if request.method == 'PATCH':
            serializer = ConfigNESerializer(config, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

        serializer = ConfigNESerializer(config)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='estadisticas')
    def estadisticas(self, request):
        """
        Obtiene estadísticas de documentos electrónicos por periodo.

        GET /api/nomina/nomina-electronica/estadisticas/?periodo_id=123
        """
        periodo_id = request.query_params.get('periodo_id')
        if not periodo_id:
            return Response(
                {'error': 'Se requiere periodo_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            service = self._get_service()
            stats = service.obtener_estadisticas_periodo(int(periodo_id))
            return Response(stats)

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'], url_path='descargar-xml')
    def descargar_xml(self, request, pk=None):
        """
        Descarga el XML de un documento.

        GET /api/nomina/nomina-electronica/{id}/descargar-xml/
        """
        documento = self.get_object()

        if not documento.xml_url:
            return Response(
                {'error': 'Documento sin XML generado'},
                status=status.HTTP_404_NOT_FOUND
            )

        from django.http import HttpResponse

        response = HttpResponse(
            documento.xml_url,
            content_type='application/xml'
        )
        response['Content-Disposition'] = (
            f'attachment; filename="{documento.numero_completo}.xml"'
        )
        return response

    @action(detail=False, methods=['get'], url_path='validar-configuracion')
    def validar_configuracion(self, request):
        """
        Valida que la configuración de nómina electrónica esté completa.

        GET /api/nomina/nomina-electronica/validar-configuracion/
        """
        try:
            service = self._get_service()
            valido, errores = service.validar_configuracion()

            return Response({
                'valido': valido,
                'errores': errores,
            })

        except ValueError as e:
            return Response({
                'valido': False,
                'errores': [str(e)],
            })
