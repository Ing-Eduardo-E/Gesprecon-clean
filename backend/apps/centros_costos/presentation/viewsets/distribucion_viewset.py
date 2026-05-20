"""
ViewSet: DistribucionViewSet

ViewSet para la API de Distribuciones Presupuestales.
"""
from decimal import Decimal

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum

from ...infrastructure.models import DistribucionCentroCostosModel
from ...infrastructure.repositories.distribucion_repository import DistribucionRepository
from ..serializers.distribucion_serializer import (
    DistribucionSerializer,
    DistribucionCrearSerializer,
    DistribucionActualizarSerializer,
    DistribucionConfigurarSerializer,
    ValidacionDistribucionSerializer,
    HistoricoDistribucionSerializer,
    CopiarDistribucionSerializer,
    DistribucionItemSerializer,
    DistribucionPorVigenciaSerializer,
)
from ...domain.entities.distribucion_entity import DistribucionEntity
from ...infrastructure.mappers.distribucion_mapper import DistribucionMapper
from ...application.use_cases.configurar_distribucion_use_case import ConfigurarDistribucionUseCase
from ...application.use_cases.validar_porcentajes_use_case import ValidarPorcentajesUseCase
from ...application.use_cases.copiar_distribucion_vigencia_use_case import CopiarDistribucionVigenciaUseCase


def get_user_empresa(request):
    """Obtiene la empresa del usuario autenticado"""
    if hasattr(request.user, 'empresa'):
        return request.user.empresa
    return None


class DistribucionViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Distribuciones Presupuestales

    Provides:
    - list: Lista distribuciones de la empresa
    - retrieve: Obtiene una distribución específica
    - create: Crea una nueva distribución
    - update: Actualiza una distribución existente
    - destroy: Elimina una distribución
    - por_empresa_vigencia: Lista todas las distribuciones de empresa y vigencia
    - guardar_distribucion: Configura distribuciones completas para una vigencia
    - copiar_vigencia: Copia distribuciones de una vigencia a otra
    - validar_porcentajes: Valida una configuración de distribución
    - historico: Obtiene el histórico de cambios
    """
    serializer_class = DistribucionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filtra por empresa del usuario"""
        empresa = get_user_empresa(self.request)
        if not empresa:
            return DistribucionCentroCostosModel.objects.none()

        queryset = DistribucionCentroCostosModel.objects.filter(empresa=empresa)

        # Filtros adicionales
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            queryset = queryset.filter(vigencia=int(vigencia))

        centro_costo = self.request.query_params.get('centro_costo')
        if centro_costo:
            queryset = queryset.filter(centro_costo=int(centro_costo))

        activo = self.request.query_params.get('activo')
        if activo is not None:
            queryset = queryset.filter(activo=activo.lower() in ['true', '1', 'si'])

        return queryset.select_related('empresa', 'vigencia', 'centro_costo').order_by(
            'vigencia__anio', 'centro_costo__orden', 'centro_costo__codigo'
        )

    def get_serializer_class(self):
        """Retorna el serializador según la acción"""
        if self.action == 'create':
            return DistribucionCrearSerializer
        elif self.action in ['update', 'partial_update']:
            return DistribucionActualizarSerializer
        return DistribucionSerializer

    def perform_create(self, serializer):
        """Crea una nueva distribución"""
        empresa = get_user_empresa(self.request)
        if not empresa:
            raise serializers.ValidationError("Usuario sin empresa asignada")

        validated_data = serializer.validated_data

        entidad = DistribucionEntity(
            id=None,
            empresa_id=empresa.id,
            vigencia_id=validated_data['vigencia'],
            centro_costo_id=validated_data['centro_costo'],
            porcentaje=Decimal(str(validated_data['porcentaje'])),
            activo=validated_data.get('activo', True)
        )

        entidad_creada = DistribucionRepository.crear(entidad)

        # Guardar el ID en el serializer para la respuesta
        serializer.validated_data['id'] = entidad_creada.id

    def perform_update(self, serializer):
        """Actualiza una distribución existente"""
        validated_data = serializer.validated_data

        entidad = DistribucionRepository.obtener_por_id(self.get_object().id)
        if not entidad:
            raise serializers.ValidationError("Distribución no encontrada")

        if 'porcentaje' in validated_data:
            entidad.porcentaje = Decimal(str(validated_data['porcentaje']))
        if 'activo' in validated_data:
            entidad.activo = validated_data['activo']

        DistribucionRepository.actualizar(entidad)

    def perform_destroy(self, instance):
        """Elimina una distribución"""
        DistribucionRepository.eliminar(instance.id)

    @action(detail=False, methods=['get'])
    def por_empresa_vigencia(self, request):
        """
        Lista todas las distribuciones de una empresa y vigencia

        Usa el caso de uso ConfigurarDistribucionUseCase.

        Query params:
        - vigencia: Vigencia fiscal (requerido)
        """
        vigencia = request.query_params.get('vigencia')

        if not vigencia:
            return Response(
                {'error': 'Parámetro vigencia requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            vigencia_int = int(vigencia)
        except ValueError:
            return Response(
                {'error': 'Parámetro vigencia debe ser un número entero'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Ejecutar caso de uso para obtener distribución
        use_case = ConfigurarDistribucionUseCase()

        try:
            resultado_dto = use_case.obtener_distribucion(
                empresa_id=empresa.id,
                vigencia_id=vigencia_int
            )

            if not resultado_dto:
                # Si no hay distribuciones, devolver vacío
                return Response({
                    'success': True,
                    'data': {
                        'empresa_id': empresa.id,
                        'vigencia_id': vigencia_int,
                        'distribucion': [],
                        'total_porcentaje': 0,
                        'total_centros': 0,
                        'centros_activos': 0,
                        'es_completa': False,
                        'es_valida': False,
                        'porcentaje_faltante': 100,
                        'porcentaje_excedente': 0,
                    }
                })

            return Response({
                'success': True,
                'data': resultado_dto.a_dict(),
            })

        except Exception as e:
            return Response(
                {'error': f'Error al obtener distribución: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'])
    def guardar_distribucion(self, request):
        """
        Configura distribuciones completas para una vigencia

        Usa el caso de uso ConfigurarDistribucionUseCase.

        Body:
        - vigencia: Vigencia fiscal
        - centros: Lista de distribuciones [{centro_costo_id, porcentaje, activo}]
        """
        serializer = DistribucionConfigurarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        configurar_uc = ConfigurarDistribucionUseCase()

        usuario = request.user.email or str(request.user)
        vigencia_id = serializer.validated_data['vigencia']
        centros = serializer.validated_data['centros']

        # Convertir formato de centros para el caso de uso
        centros_data = []
        for centro in centros:
            centros_data.append({
                'centro_costo_id': centro.get('centro_costo_id'),
                'porcentaje': centro.get('porcentaje'),
                'activo': centro.get('activo', True)
            })

        exito, mensaje, resultado_dto = configurar_uc.execute(
            empresa_id=empresa.id,
            vigencia_id=vigencia_id,
            centros=centros_data,
            usuario=usuario
        )

        if exito:
            return Response({
                'success': True,
                'message': mensaje,
                'data': resultado_dto.a_dict() if resultado_dto else None,
            })
        else:
            return Response({
                'success': False,
                'message': mensaje,
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def copiar_vigencia(self, request):
        """
        Copia distribuciones de una vigencia a otra

        Usa el caso de uso CopiarDistribucionVigenciaUseCase.

        Body:
        - vigencia_origen: Vigencia fiscal origen
        - vigencia_destino: Vigencia fiscal destino
        - centros: Lista de IDs de centros a copiar (opcional)
        - motivo: Motivo de la copia (opcional)
        """
        serializer = CopiarDistribucionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        copiar_uc = CopiarDistribucionVigenciaUseCase()

        centros = serializer.validated_data.get('centros')
        usuario = request.user.email or str(request.user)
        motivo = serializer.validated_data.get('motivo')

        if centros:
            exito, mensaje, resultado_dto = copiar_uc.execute_con_filtros(
                empresa_id=empresa.id,
                vigencia_origen_id=serializer.validated_data['vigencia_origen'],
                vigencia_destino_id=serializer.validated_data['vigencia_destino'],
                centros_ids=centros,
                usuario=usuario,
                motivo=motivo
            )
        else:
            exito, mensaje, resultado_dto = copiar_uc.execute(
                empresa_id=empresa.id,
                vigencia_origen_id=serializer.validated_data['vigencia_origen'],
                vigencia_destino_id=serializer.validated_data['vigencia_destino'],
                usuario=usuario,
                motivo=motivo
            )

        if exito:
            return Response({
                'success': True,
                'message': mensaje,
                'data': resultado_dto.a_dict() if resultado_dto else None,
            })
        else:
            return Response({
                'success': False,
                'message': mensaje,
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def validar_porcentajes(self, request):
        """
        Valida una configuración de distribución

        Usa el caso de uso ValidarPorcentajesUseCase.

        Body:
        - vigencia: Vigencia fiscal (opcional, si se omite valida el body)
        - centros: Lista de distribuciones a validar (opcional)

        Si se envía vigencia: valida las distribuciones existentes
        Si se envía centros: valida la lista proporcionada
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        validar_uc = ValidarPorcentajesUseCase()

        vigencia = request.data.get('vigencia')
        centros = request.data.get('centros')

        if centros:
            # Validar lista de distribuciones
            resultado = validar_uc.validar_lista(centros, allow_incompleta=False)
        elif vigencia:
            # Validar distribuciones existentes en vigencia
            try:
                vigencia_int = int(vigencia)
                resultado = validar_uc.execute(
                    empresa_id=empresa.id,
                    vigencia_id=vigencia_int
                )
            except ValueError:
                return Response(
                    {'error': 'Parámetro vigencia debe ser un número entero'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            return Response(
                {'error': 'Debe proporcionar vigencia o centros para validar'},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'success': resultado.es_valida,
            'data': {
                'es_valida': resultado.es_valida,
                'errores': resultado.errores,
                'total_porcentaje': resultado.total_porcentaje,
                'porcentaje_faltante': resultado.porcentaje_faltante,
                'porcentaje_excedente': resultado.porcentaje_excedente,
            }
        })

    @action(detail=False, methods=['get'])
    def historico(self, request):
        """
        Obtiene el histórico de cambios en distribuciones

        Usa el caso de uso CopiarDistribucionVigenciaUseCase.

        Query params:
        - vigencia: Vigencia fiscal destino (opcional)
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        vigencia = request.query_params.get('vigencia')
        if vigencia:
            try:
                vigencia = int(vigencia)
            except ValueError:
                return Response(
                    {'error': 'Parámetro vigencia debe ser un número entero'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        copiar_uc = CopiarDistribucionVigenciaUseCase()

        try:
            historico_dtos = copiar_uc.obtener_historico(
                empresa_id=empresa.id,
                vigencia_destino_id=vigencia
            )

            serializer = HistoricoDistribucionSerializer(
                [h.a_dict() for h in historico_dtos], many=True
            )

            return Response({
                'success': True,
                'data': serializer.data,
            })

        except Exception as e:
            return Response(
                {'error': f'Error al obtener histórico: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
