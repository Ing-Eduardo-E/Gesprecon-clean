"""
ViewSet para Proceso de Contratación

Según SIA OBSERVA (Contraloría General de la República de Colombia):
- Los procesos de contratación se inician con CDP certificado (etapa pre-contractual)
- Endpoint crear_desde_cdp permite crear proceso + estudio previo desde CDP
"""
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.core.exceptions import ValidationError

from ....infrastructure.models import ProcesoContratacionModel
from ...serializers import ProcesoContratacionSerializer
from ....application.use_cases.crear_proceso_desde_cdp_use_case import CrearProcesoDesdeCDPUseCase
from ....application.use_cases.clonar_proceso_use_case import ClonarProcesoUseCase
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP


# Tipos de operación del CDP que corresponden a contratación (C1-C12)
TIPOS_OPERACION_CONTRACTUALES = [
    'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12'
]


class ProcesoContratacionViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de procesos de contratación
    
    Endpoints CRUD:
    - GET /api/contratacion/procesos/ - Listar procesos
    - POST /api/contratacion/procesos/ - Crear proceso
    - GET /api/contratacion/procesos/{id}/ - Detalle de proceso
    - PUT/PATCH /api/contratacion/procesos/{id}/ - Actualizar proceso
    - DELETE /api/contratacion/procesos/{id}/ - Eliminar proceso
    
    Endpoints SIA OBSERVA (Etapa Pre-Contractual):
    - POST /api/contratacion/procesos/crear_desde_cdp/ - Crear desde CDP certificado
    - GET /api/contratacion/procesos/validar_cdp/ - Validar CDP para contratación
    """

    queryset = ProcesoContratacionModel.objects.all()
    serializer_class = ProcesoContratacionSerializer
    permission_classes = [IsAuthenticated]

    # Filtros y búsqueda
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'tipo_contratacion', 'modalidad_seleccion', 'publicado_sec', 'cdp']
    search_fields = ['numero_proceso', 'objeto_contrato']
    ordering_fields = ['fecha_creacion', 'fecha_publicacion', 'numero_proceso']
    ordering = ['-fecha_creacion']

    def get_queryset(self):
        """Filtrar por empresa del usuario (multi-tenant)"""
        queryset = super().get_queryset()
        user = self.request.user

        if hasattr(user, 'empresa') and user.empresa:
            queryset = queryset.filter(empresa=user.empresa)

        # Optimizar consultas con select_related
        queryset = queryset.select_related(
            'empresa',
            'creado_por',
            'actualizado_por',
            'cdp'  # CDP asociado
        )

        return queryset

    def get_serializer_context(self):
        """Agregar empresa al contexto del serializer"""
        context = super().get_serializer_context()
        if hasattr(self.request.user, 'empresa'):
            context['empresa'] = self.request.user.empresa
        return context

    # -------------------------------------------------------------------------
    # Endpoints SIA OBSERVA - Etapa Pre-Contractual
    # -------------------------------------------------------------------------

    @action(detail=False, methods=['GET'])
    def validar_cdp(self, request):
        """
        Valida si un CDP puede usarse para crear un proceso de contratación.
        
        Query Params:
            cdp_id: ID del CDP a validar
            
        Response:
            {
                "valido": true/false,
                "cdp": {...},
                "errores": ["..."] si hay errores,
                "proceso_existente": {...} si ya existe proceso
            }
        """
        cdp_id = request.query_params.get('cdp_id')
        
        if not cdp_id:
            return Response(
                {'error': 'Se requiere el parámetro cdp_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            cdp_id = int(cdp_id)
        except ValueError:
            return Response(
                {'error': 'cdp_id debe ser un número entero'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener CDP
        try:
            cdp = CertificadoDisponibilidadPresupuestal.objects.select_related(
                'empresa'
            ).get(
                id=cdp_id,
                empresa=request.user.empresa
            )
        except CertificadoDisponibilidadPresupuestal.DoesNotExist:
            return Response(
                {
                    'valido': False,
                    'errores': ['CDP no encontrado o no pertenece a su empresa']
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Validar CDP
        errores = []
        
        # Estado
        if cdp.estado != EstadoCDP.CERTIFICADO:
            errores.append(
                f"El CDP debe estar CERTIFICADO. Estado actual: {cdp.estado}"
            )
        
        # Activo
        if not cdp.activo:
            errores.append("El CDP no está activo (anulado o expirado)")
        
        # Tipo de operación contractual
        if cdp.tipo_operacion not in TIPOS_OPERACION_CONTRACTUALES:
            errores.append(
                f"Tipo de operación '{cdp.tipo_operacion}' no es contractual. "
                f"Solo se permiten: {', '.join(TIPOS_OPERACION_CONTRACTUALES)}"
            )
        
        # Saldo disponible
        if cdp.disponible <= 0:
            errores.append("El CDP no tiene saldo disponible")
        
        # Verificar si ya existe proceso
        proceso_existente = ProcesoContratacionModel.objects.filter(
            cdp=cdp
        ).first()
        
        if proceso_existente:
            errores.append(
                f"Ya existe un proceso de contratación: {proceso_existente.numero_proceso}"
            )
        
        # Respuesta
        response_data = {
            'valido': len(errores) == 0,
            'cdp': {
                'id': cdp.id,
                'numero_cdp': cdp.numero_cdp,
                'objeto_gasto': cdp.objeto_gasto,
                'valor_total': str(cdp.valor_total),
                'disponible': str(cdp.disponible),
                'estado': cdp.estado,
                'tipo_operacion': cdp.tipo_operacion,
                'vigencia_fiscal': cdp.vigencia_fiscal,
            },
            'errores': errores if errores else None,
        }
        
        if proceso_existente:
            response_data['proceso_existente'] = {
                'id': proceso_existente.id,
                'numero_proceso': proceso_existente.numero_proceso,
                'estado': proceso_existente.estado,
            }
        
        return Response(response_data)

    @action(detail=False, methods=['GET'])
    def cdps_disponibles(self, request):
        """
        Lista los CDPs que pueden ser usados para iniciar un proceso de contratación.
        Deben estar CERTIFICADOS, ACTIVOS, ser de tipo OPERACION_CONTRACTUAL, y no
        tener un ProcesoContratacion asociado.
        """
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response([])

        # Filtrar CDPs base
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=request.user.empresa,
            estado=EstadoCDP.CERTIFICADO,
            activo=True,
            tipo_operacion__in=TIPOS_OPERACION_CONTRACTUALES
        )

        # Excluir los que ya tienen proceso
        procesos_cdp_ids = ProcesoContratacionModel.objects.filter(
            empresa=request.user.empresa,
            cdp__isnull=False
        ).values_list('cdp_id', flat=True)

        cdps = cdps.exclude(id__in=procesos_cdp_ids).order_by('-fecha_expedicion')

        data = []
        for cdp in cdps:
            if cdp.disponible > 0:
                data.append({
                    'id': cdp.id,
                    'numero_cdp': cdp.numero_cdp,
                    'objeto_gasto': cdp.objeto_gasto,
                    'valor_total': str(cdp.valor_total),
                    'disponible': str(cdp.disponible),
                    'fecha_expedicion': cdp.fecha_expedicion.isoformat() if hasattr(cdp, 'fecha_expedicion') and cdp.fecha_expedicion else None,
                })
        
        return Response(data)

    @action(detail=True, methods=['POST'])
    def clonar(self, request, pk=None):
        """
        Clona un proceso de contratación existente hacia un nuevo CDP.

        Copia tipo_contratacion, modalidad_seleccion, objeto y datos del
        estudio previo (si existe) al nuevo proceso.

        Body:
            {
                "cdp_id": 456,
                "generar_documentos": true,
                "overrides": {
                    "datos_proceso": {"descripcion": "Texto modificado..."},
                    "datos_estudio": {}
                }
            }
        """
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        cdp_id = request.data.get('cdp_id')
        if not cdp_id:
            return Response(
                {'error': 'Se requiere cdp_id para clonar el proceso.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            cdp_id = int(cdp_id)
        except (TypeError, ValueError):
            return Response(
                {'error': 'cdp_id debe ser un entero.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        generar_documentos = request.data.get('generar_documentos', True)
        overrides = request.data.get('overrides', {})

        try:
            use_case = ClonarProcesoUseCase()
            resultado = use_case.execute(
                proceso_base_id=int(pk),
                cdp_id=cdp_id,
                empresa_id=request.user.empresa.id,
                usuario_id=request.user.id,
                overrides=overrides,
                generar_documentos=generar_documentos,
            )

            from ...serializers import EstudioPrevioSerializer
            return Response(
                {
                    'success': True,
                    'message': 'Proceso clonado exitosamente.',
                    'data': {
                        'proceso': ProcesoContratacionSerializer(resultado['proceso']).data,
                        'estudio': EstudioPrevioSerializer(resultado['estudio']).data,
                        'proceso_base': resultado.get('proceso_base'),
                    },
                },
                status=status.HTTP_201_CREATED,
            )

        except PermissionDenied as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except ValidationError as e:
            return Response(
                {'error': str(e.message if hasattr(e, 'message') else e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {'error': f'Error al clonar proceso: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=False, methods=['POST'])
    def crear_desde_cdp(self, request):
        """
        Crea proceso de contratación y estudio previo desde CDP certificado.
        
        Según SIA OBSERVA, este es el inicio correcto de un proceso de
        contratación en la etapa pre-contractual.
        
        Body:
            {
                "cdp_id": 123,
                "datos_proceso": {
                    "tipo_contratacion": "PRESTACION_SERVICIOS",
                    "modalidad_seleccion": "MINIMA_CUANTIA",
                    "descripcion": "..."
                },
                "datos_estudio": {
                    "justificacion": "...",
                    "especificaciones_tecnicas": "...",
                    "criterios_evaluacion": "..."
                },
                "generar_documentos": true
            }
            
        Response:
            {
                "success": true,
                "message": "Proceso de contratación creado exitosamente",
                "data": {
                    "proceso": {...},
                    "estudio": {...},
                    "documentos": [...]
                }
            }
        """
        # Validar que el usuario tenga empresa
        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response(
                {'error': 'Usuario no tiene empresa asignada'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Obtener datos del request
        cdp_id = request.data.get('cdp_id')
        datos_proceso = request.data.get('datos_proceso', {})
        datos_estudio = request.data.get('datos_estudio', {})
        generar_documentos = request.data.get('generar_documentos', True)
        
        if not cdp_id:
            return Response(
                {'error': 'Se requiere cdp_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Ejecutar caso de uso
            use_case = CrearProcesoDesdeCDPUseCase()
            resultado = use_case.execute(
                cdp_id=int(cdp_id),
                empresa_id=request.user.empresa.id,
                usuario_id=request.user.id,
                datos_proceso=datos_proceso,
                datos_estudio=datos_estudio,
                generar_documentos=generar_documentos
            )
            
            # Serializar respuesta
            from ...serializers import EstudioPrevioSerializer
            
            response_data = {
                'success': True,
                'message': 'Proceso de contratación creado exitosamente desde CDP',
                'data': {
                    'proceso': ProcesoContratacionSerializer(resultado['proceso']).data,
                    'estudio': EstudioPrevioSerializer(resultado['estudio']).data,
                    'cdp': {
                        'id': resultado['cdp'].id,
                        'numero_cdp': resultado['cdp'].numero_cdp,
                    },
                    'documentos_generados': [
                        {
                            'id': doc.id if hasattr(doc, 'id') else None,
                            'tipo': str(doc),
                        }
                        for doc in resultado.get('documentos', [])
                    ]
                }
            }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            return Response(
                {
                    'success': False,
                    'error': str(e.message if hasattr(e, 'message') else e),
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {
                    'success': False,
                    'error': f'Error inesperado: {str(e)}',
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['GET'])
    def documentos(self, request, pk=None):
        """
        Lista los documentos contractuales asociados a un proceso.
        GET /api/contratacion/procesos/{id}/documentos/
        """
        proceso = self.get_object()
        from ....infrastructure.models.documento_contractual_model import DocumentoContractualModel

        docs = DocumentoContractualModel.objects.filter(
            proceso_contratacion=proceso,
            empresa=request.user.empresa,
            es_version_actual=True,
        ).order_by('-fecha_creacion')

        data = [
            {
                'id': d.id,
                'tipo_documento': d.tipo_documento,
                'tipo_documento_display': d.get_tipo_documento_display(),
                'nombre_archivo': d.nombre_documento,
                'archivo_url': request.build_absolute_uri(d.ruta_archivo.url) if d.ruta_archivo else None,
                'generado_automaticamente': True,
                'estado': d.estado,
                'fecha_creacion': d.fecha_creacion.isoformat(),
            }
            for d in docs
        ]
        return Response(data)

