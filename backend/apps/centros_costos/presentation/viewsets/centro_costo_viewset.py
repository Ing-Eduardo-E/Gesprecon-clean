"""
ViewSet: CentroCostoViewSet

ViewSet para la API de Centros de Costos.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from django.db.models import Q

from ...infrastructure.models import CentroCostoModel
from ...infrastructure.repositories.centro_costo_repository import CentroCostoRepository
from ..serializers.centro_costo_serializer import (
    CentroCostoSerializer,
    CentroCostoCrearSerializer,
    CentroCostoActualizarSerializer,
    TipoEntidadSerializer,
    CodigoCentroCostoSerializer,
)
from ...domain.value_objects.tipo_entidad import TipoEntidad
from ...domain.value_objects.codigo_centro_costo import CodigoCentroCosto
from ...application.use_cases.obtener_centros_por_tipo_use_case import ObtenerCentrosPorTipoUseCase
from ...application.dtos.centro_costo_dto import CentroCostoDTO


def get_user_empresa(request):
    """Obtiene la empresa del usuario autenticado"""
    if hasattr(request.user, 'empresa'):
        return request.user.empresa
    return None


class CentroCostoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Centros de Costos

    Provides:
    - list: Lista centros de costos disponibles (catálogo global)
    - retrieve: Obtiene un centro de costos específico
    - create: Crea un nuevo centro de costos
    - update: Actualiza un centro de costos existente
    - destroy: Elimina un centro de costos
    - tipos_entidad: Lista los tipos de entidad disponibles
    - codigos: Lista los códigos de centro de costos disponibles
    - por_tipo_entidad: Lista centros de costos filtrados por tipo de entidad
    """
    serializer_class = CentroCostoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Filtra por tipo de entidad

        NOTA: CentroCostoModel es GLOBAL, no filtra por empresa.
        """
        queryset = CentroCostoModel.objects.all()

        # Filtros adicionales
        tipo_entidad = self.request.query_params.get('tipo_entidad')
        if tipo_entidad:
            queryset = queryset.filter(tipo_entidad=tipo_entidad)

        activo = self.request.query_params.get('activo')
        if activo is not None:
            queryset = queryset.filter(activo=activo.lower() in ['true', '1', 'si'])

        codigo = self.request.query_params.get('codigo')
        if codigo:
            queryset = queryset.filter(codigo=codigo)

        return queryset.order_by('tipo_entidad', 'orden', 'codigo')

    def get_serializer_class(self):
        """Retorna el serializador según la acción"""
        if self.action == 'create':
            return CentroCostoCrearSerializer
        elif self.action in ['update', 'partial_update']:
            return CentroCostoActualizarSerializer
        return CentroCostoSerializer

    def perform_create(self, serializer):
        """Crea un nuevo centro de costos"""
        validated_data = serializer.validated_data

        # Crear usando el mapper
        from ...domain.entities.centro_costo_entity import CentroCostoEntity
        from ...infrastructure.mappers.centro_costo_mapper import CentroCostoMapper

        entidad = CentroCostoEntity(
            id=None,
            codigo=validated_data['codigo'],
            tipo_entidad=validated_data['tipo_entidad'],
            nombre=validated_data['nombre'],
            descripcion=validated_data.get('descripcion'),
            orden=validated_data.get('orden', 0),
            activo=validated_data.get('activo', True),
        )

        entidad_creada = CentroCostoRepository.crear(entidad)

        # Guardar el ID en el serializer para la respuesta
        serializer.validated_data['id'] = entidad_creada.id
        serializer.validated_data['created_at'] = entidad_creada.created_at
        serializer.validated_data['updated_at'] = entidad_creada.updated_at

    def perform_update(self, serializer):
        """Actualiza un centro de costos"""
        centro = self.get_object()
        validated_data = serializer.validated_data

        from ...domain.entities.centro_costo_entity import CentroCostoEntity

        entidad = CentroCostoRepository.obtener_por_id(centro.id)
        if not entidad:
            raise serializers.ValidationError("Centro de costos no encontrado")

        # Actualizar campos
        if 'nombre' in validated_data:
            entidad.nombre = validated_data['nombre']
        if 'descripcion' in validated_data:
            entidad.descripcion = validated_data['descripcion']
        if 'orden' in validated_data:
            entidad.orden = validated_data['orden']
        if 'activo' in validated_data:
            entidad.activo = validated_data['activo']

        CentroCostoRepository.actualizar(entidad)

    def perform_destroy(self, instance):
        """Elimina un centro de costos"""
        CentroCostoRepository.eliminar(instance.id)

    @action(detail=False, methods=['get'])
    def tipos_entidad(self, request):
        """
        Lista los tipos de entidad disponibles

        Query params:
        - grupo: Filtra por grupo (SGP, SGR, TERRITORIAL, EICE)
        """
        grupo = request.query_params.get('grupo')

        if grupo:
            tipos = TipoEntidad.obtener_por_grupo(grupo.upper())
            tipos_choice = [(t, TipoEntidad(t).label) for t in tipos]
        else:
            tipos_choice = TipoEntidad.choices

        serializer = TipoEntidadSerializer(tipos_choice, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
        })

    @action(detail=False, methods=['get'])
    def codigos(self, request):
        """
        Lista los códigos de centro de costos disponibles

        Query params:
        - grupo: Filtra por grupo (ESTANDAR, EICE, SGP, SGR)
        - tipo_entidad: Filtra por tipo de entidad (usa los códigos permitidos)
        """
        grupo = request.query_params.get('grupo')
        tipo_entidad = request.query_params.get('tipo_entidad')

        if tipo_entidad:
            codigos = CodigoCentroCosto.obtener_por_tipo_entidad(tipo_entidad)
        elif grupo:
            codigos = CodigoCentroCosto.obtener_por_grupo(grupo.upper())
        else:
            codigos = list(CodigoCentroCosto.values)

        codigos_choice = [(c, CodigoCentroCosto(c).label) for c in codigos]
        serializer = CodigoCentroCostoSerializer(codigos_choice, many=True)

        return Response({
            'success': True,
            'data': serializer.data,
        })

    @action(detail=False, methods=['get'])
    def por_tipo_entidad(self, request):
        """
        Lista centros de costos filtrados por tipo de entidad

        Usa el caso de uso ObtenerCentrosPorTipoUseCase.

        Query params:
        - tipo_entidad: Tipo de entidad (requerido)
        - solo_activos: Si es True, solo retorna centros activos (default: True)
        - incluir_servicios_publicos: Si True y tipo es EICE, solo retorna servicios públicos (default: False)
        """
        tipo_entidad = request.query_params.get('tipo_entidad')

        if not tipo_entidad:
            return Response(
                {'error': 'Parámetro tipo_entidad requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        solo_activos = request.query_params.get('solo_activos', 'true').lower() in ['true', '1', 'si']
        incluir_servicios_publicos = request.query_params.get(
            'incluir_servicios_publicos', 'false'
        ).lower() in ['true', '1', 'si']

        # Ejecutar caso de uso
        use_case = ObtenerCentrosPorTipoUseCase()

        try:
            resultado = use_case.execute(
                tipo_entidad=tipo_entidad,
                solo_activos=solo_activos,
                incluir_servicios_publicos=incluir_servicios_publicos
            )

            # Serializar DTOs
            data = [dto.a_dict() for dto in resultado.data]

            return Response({
                'success': True,
                'message': resultado.message,
                'data': data,
                'total': resultado.total,
                'activos': resultado.activos,
            })

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error al obtener centros: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def activar(self, request, pk=None):
        """Activa un centro de costos"""
        centro = self.get_object()
        centro.activo = True
        centro.save()

        serializer = self.get_serializer(centro)
        return Response({
            'success': True,
            'data': serializer.data,
        })

    @action(detail=True, methods=['post'])
    def desactivar(self, request, pk=None):
        """Desactiva un centro de costos"""
        centro = self.get_object()
        centro.activo = False
        centro.save()

        serializer = self.get_serializer(centro)
        return Response({
            'success': True,
            'data': serializer.data,
        })
