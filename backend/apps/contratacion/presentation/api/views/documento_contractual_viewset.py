"""
ViewSet para Documento Contractual
"""
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse

from ....infrastructure.models import DocumentoContractualModel
from ...serializers import DocumentoContractualSerializer
from ....application.use_cases.generar_documento_use_case import GenerarDocumentoUseCase
from ....application.use_cases.exportar_pdf_use_case import ExportarPDFUseCase
from ....application.use_cases.exportar_word_use_case import ExportarWordUseCase


class DocumentoContractualViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de documentos contractuales

    Endpoints:
    - GET /api/contratacion/documentos/ - Listar documentos
    - POST /api/contratacion/documentos/ - Crear documento
    - GET /api/contratacion/documentos/{id}/ - Detalle
    - PUT/PATCH /api/contratacion/documentos/{id}/ - Actualizar
    - DELETE /api/contratacion/documentos/{id}/ - Eliminar

    Acciones custom (Fase 3):
    - POST /api/contratacion/documentos/generar/ - Generar documento
    - POST /api/contratacion/documentos/{id}/exportar_pdf/ - Exportar a PDF
    - POST /api/contratacion/documentos/{id}/exportar_word/ - Exportar a Word
    - GET /api/contratacion/documentos/{id}/preview/ - Vista previa HTML
    - POST /api/contratacion/documentos/{id}/nueva_version/ - Nueva versión
    - POST /api/contratacion/documentos/{id}/publicar_sec/ - Publicar en SEC
    """

    queryset = DocumentoContractualModel.objects.all()
    serializer_class = DocumentoContractualSerializer
    permission_classes = [IsAuthenticated]

    # Filtros y búsqueda
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'tipo_documento',
        'estado',
        'es_version_actual',
        'publicado_sec',
        'proceso_contratacion',
        'contrato',
        'estudio_previo'
    ]
    search_fields = ['numero_documento', 'nombre_documento']
    ordering_fields = ['fecha_creacion', 'numero_documento', 'version']
    ordering = ['-fecha_creacion']

    def get_queryset(self):
        """Filtrar por empresa del usuario (multi-tenant)"""
        queryset = super().get_queryset()
        user = self.request.user

        if hasattr(user, 'empresa') and user.empresa:
            queryset = queryset.filter(empresa=user.empresa)

        # Optimizar consultas
        queryset = queryset.select_related(
            'empresa',
            'proceso_contratacion',
            'estudio_previo',
            'contrato',
            'garantia',
            'creado_por',
            'aprobado_por',
            'documento_original'
        )

        return queryset

    def get_serializer_context(self):
        """Agregar empresa al contexto"""
        context = super().get_serializer_context()
        if hasattr(self.request.user, 'empresa'):
            context['empresa'] = self.request.user.empresa
        return context

    @action(detail=False, methods=['post'])
    def generar(self, request):
        """
        POST /api/contratacion/documentos/generar/
        Generar documento desde plantilla

        Body: {
            "tipo_documento": "ESTUDIO_PREVIO",
            "proceso_contratacion_id": 123,  # opcional
            "contrato_id": 456,              # opcional
            "estudio_previo_id": 789,        # opcional
            "datos_adicionales": {...},      # opcional
            "numero_documento": "EP-2025-001" # opcional (se genera automáticamente)
        }
        """
        # Validar autenticación y empresa
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Extraer parámetros del request
        tipo_documento = request.data.get('tipo_documento')
        proceso_contratacion_id = request.data.get('proceso_contratacion_id')
        contrato_id = request.data.get('contrato_id')
        estudio_previo_id = request.data.get('estudio_previo_id')
        datos_adicionales = request.data.get('datos_adicionales')
        numero_documento = request.data.get('numero_documento')

        # Validar tipo_documento requerido
        if not tipo_documento:
            return Response(
                {'error': 'El campo tipo_documento es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Ejecutar use case
        try:
            use_case = GenerarDocumentoUseCase()
            documento = use_case.execute(
                tipo_documento=tipo_documento,
                empresa_id=request.user.empresa.id,
                usuario_id=request.user.id,
                proceso_contratacion_id=proceso_contratacion_id,
                contrato_id=contrato_id,
                estudio_previo_id=estudio_previo_id,
                datos_adicionales=datos_adicionales,
                numero_documento=numero_documento
            )

            # Serializar respuesta
            serializer = self.get_serializer(documento)
            return Response(
                {
                    'success': True,
                    'message': 'Documento generado exitosamente',
                    'data': serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        except DjangoValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error inesperado al generar documento: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def exportar_pdf(self, request, pk=None):
        """
        POST /api/contratacion/documentos/{id}/exportar_pdf/
        Exportar documento a PDF

        Body (opcional): {
            "watermark": "BORRADOR",  # Marca de agua opcional
            "save_to_storage": true    # Guardar en storage (default: true)
        }
        """
        # Validar empresa
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Extraer parámetros
        watermark = request.data.get('watermark')
        save_to_storage = request.data.get('save_to_storage', True)

        # Ejecutar use case
        try:
            use_case = ExportarPDFUseCase()
            pdf_bytes = use_case.execute(
                documento_id=pk,
                empresa_id=request.user.empresa.id,
                watermark=watermark,
                save_to_storage=save_to_storage
            )

            # Obtener documento actualizado
            documento = self.get_object()

            # Retornar PDF como descarga
            response = HttpResponse(pdf_bytes, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{documento.numero_documento}.pdf"'
            response['Content-Length'] = len(pdf_bytes)

            return response

        except DjangoValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error inesperado al exportar PDF: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def exportar_word(self, request, pk=None):
        """
        POST /api/contratacion/documentos/{id}/exportar_word/
        Exportar documento a Word/DOCX

        Body (opcional): {
            "save_to_storage": true,  # Guardar en storage (default: true)
            "use_context": false       # Usar contexto JSON en vez de HTML (default: false)
        }
        """
        # Validar empresa
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Extraer parámetros
        save_to_storage = request.data.get('save_to_storage', True)
        use_context = request.data.get('use_context', False)

        # Ejecutar use case
        try:
            use_case = ExportarWordUseCase()
            docx_bytes = use_case.execute(
                documento_id=pk,
                empresa_id=request.user.empresa.id,
                save_to_storage=save_to_storage,
                use_context=use_context
            )

            # Obtener documento actualizado
            documento = self.get_object()

            # Retornar DOCX como descarga
            response = HttpResponse(
                docx_bytes,
                content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            )
            response['Content-Disposition'] = f'attachment; filename="{documento.numero_documento}.docx"'
            response['Content-Length'] = len(docx_bytes)

            return response

        except DjangoValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error inesperado al exportar Word: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        """
        GET /api/contratacion/documentos/{id}/preview/
        Vista previa del documento en HTML.
        Re-renderiza la plantilla desde el contexto JSON almacenado.
        """
        documento = self.get_object()

        if not documento.plantilla_usada or not documento.contenido_json:
            return Response(
                {'error': 'El documento no tiene plantilla o contexto registrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            from ....application.services.template_renderer_service import TemplateRendererService
            renderer = TemplateRendererService()
            html = renderer.render_template(
                template_name=documento.plantilla_usada,
                context=documento.contenido_json
            )
            return HttpResponse(html, content_type='text/html; charset=utf-8')
        except Exception as e:
            return Response(
                {'error': f'Error al renderizar documento: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def nueva_version(self, request, pk=None):
        """
        POST /api/contratacion/documentos/{id}/nueva_version/
        Crear nueva versión del documento
        """
        documento = self.get_object()

        # Marcar versión anterior como no actual
        if documento.es_version_actual:
            documento.es_version_actual = False
            documento.save()

        # Crear nueva versión
        nueva_version = DocumentoContractualModel.objects.create(
            numero_documento=documento.numero_documento,
            nombre_documento=documento.nombre_documento,
            tipo_documento=documento.tipo_documento,
            proceso_contratacion=documento.proceso_contratacion,
            estudio_previo=documento.estudio_previo,
            contrato=documento.contrato,
            garantia=documento.garantia,
            contenido_json=request.data.get('contenido_json', documento.contenido_json),
            plantilla_usada=documento.plantilla_usada,
            version=documento.version + 1,
            documento_original=documento.documento_original or documento,
            es_version_actual=True,
            estado='BORRADOR',
            empresa=documento.empresa,
            creado_por=request.user
        )

        serializer = self.get_serializer(nueva_version)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def publicar_sec(self, request, pk=None):
        """
        POST /api/contratacion/documentos/{id}/publicar_sec/
        Publicar documento en SEC Colombia Compra Eficiente
        """
        # TODO: Implementar integración con SEC - Futuro
        return Response(
            {"detail": "Funcionalidad en desarrollo - Integración futura con SEC"},
            status=status.HTTP_501_NOT_IMPLEMENTED
        )
