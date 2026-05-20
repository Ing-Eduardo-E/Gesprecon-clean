"""
ViewSet: ComisionServicioViewSet

ViewSet principal con CRUD + actions para transiciones de estado.
"""
import logging
from decimal import Decimal

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q

from ....infrastructure.models.comision_servicio import ComisionServicio
from ....infrastructure.models.escala_viaticos import EscalaViaticos
from ....infrastructure.models.configuracion_viaticos import ConfiguracionViaticos
from ....domain.enums.estado_comision import EstadoComision
from ....domain.services.calculo_viaticos_service import CalculoViaticosService
from ....domain.entities.escala_viaticos_entity import EscalaViaticosEntity, RangoEscalaEntity
from ...serializers.comision_serializers import (
    ComisionServicioListSerializer,
    ComisionServicioDetailSerializer,
    ComisionServicioCreateSerializer,
    ComisionServicioUpdateSerializer,
    CalculoPreviewSerializer,
    SolicitarComisionSerializer,
    AprobarComisionSerializer,
    LegalizarComisionSerializer,
    AnularComisionSerializer,
)

logger = logging.getLogger(__name__)


class ComisionServicioViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Comisiones de Servicio.

    list:   Lista comisiones filtradas por empresa
    create: Crea comisión en estado BORRADOR
    retrieve: Detalle de comisión
    update: Edita comisión (solo BORRADOR)
    destroy: Elimina comisión (solo BORRADOR)

    Actions:
    - solicitar: BORRADOR → SOLICITADO
    - aprobar: SOLICITADO → APROBADO
    - iniciar: APROBADO → EN_COMISION
    - retornar: EN_COMISION → PENDIENTE_LEGALIZACION
    - legalizar: PENDIENTE → LEGALIZADO
    - anular: → ANULADO
    - calcular: Preview de cálculo
    """
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        empresa = self.request.user.empresa
        queryset = ComisionServicio.objects.filter(empresa=empresa)

        # Filtros opcionales
        estado = self.request.query_params.get('estado')
        if estado:
            queryset = queryset.filter(estado=estado)

        empleado_id = self.request.query_params.get('empleado')
        if empleado_id:
            queryset = queryset.filter(empleado_id=empleado_id)

        fecha_desde = self.request.query_params.get('fecha_desde')
        if fecha_desde:
            queryset = queryset.filter(fecha_inicio__gte=fecha_desde)

        fecha_hasta = self.request.query_params.get('fecha_hasta')
        if fecha_hasta:
            queryset = queryset.filter(fecha_fin__lte=fecha_hasta)

        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(numero__icontains=search) |
                Q(municipio_destino__icontains=search) |
                Q(objeto_comision__icontains=search)
            )

        return queryset.select_related(
            'empleado', 'empleado__beneficiario', 'vigencia',
            'cdp_viatico', 'rp_viatico', 'op_viatico', 'pp_viatico',
        )

    def get_serializer_class(self):
        if self.action == 'list':
            return ComisionServicioListSerializer
        elif self.action == 'create':
            return ComisionServicioCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ComisionServicioUpdateSerializer
        return ComisionServicioDetailSerializer

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance.es_editable:
            return Response(
                {'detail': 'Solo se pueden eliminar comisiones en estado BORRADOR.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    # ========================================
    # TRANSICIONES DE ESTADO
    # ========================================

    def _transitar_estado(self, comision, nuevo_estado):
        """Verifica que la transición es válida."""
        if not comision.puede_transitar_a(nuevo_estado):
            return Response(
                {'detail': f'No se puede transitar de {comision.estado} a {nuevo_estado}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return None

    @action(detail=True, methods=['post'])
    def solicitar(self, request, pk=None):
        """BORRADOR → SOLICITADO"""
        comision = self.get_object()
        error = self._transitar_estado(comision, EstadoComision.SOLICITADO)
        if error:
            return error

        comision.estado = EstadoComision.SOLICITADO
        comision.save(update_fields=['estado', 'fecha_actualizacion'])
        logger.info(f"📋 Comisión {comision.numero} solicitada")
        return Response(ComisionServicioDetailSerializer(comision).data)

    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """SOLICITADO → APROBADO (+ genera CDP/RP + Resolución en Fase 2)"""
        comision = self.get_object()
        error = self._transitar_estado(comision, EstadoComision.APROBADO)
        if error:
            return error

        serializer = AprobarComisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        comision.estado = EstadoComision.APROBADO
        comision.aprobado_por = request.user
        # TODO: Fase 2 — generar CDP/RP y Resolución automáticamente
        comision.save(update_fields=[
            'estado', 'aprobado_por', 'fecha_actualizacion',
        ])
        logger.info(f"✅ Comisión {comision.numero} aprobada por {request.user}")
        return Response(ComisionServicioDetailSerializer(comision).data)

    @action(detail=True, methods=['post'])
    def iniciar(self, request, pk=None):
        """APROBADO → EN_COMISION"""
        comision = self.get_object()
        error = self._transitar_estado(comision, EstadoComision.EN_COMISION)
        if error:
            return error

        comision.estado = EstadoComision.EN_COMISION
        comision.save(update_fields=['estado', 'fecha_actualizacion'])
        logger.info(f"🚀 Comisión {comision.numero} iniciada")
        return Response(ComisionServicioDetailSerializer(comision).data)

    @action(detail=True, methods=['post'])
    def retornar(self, request, pk=None):
        """EN_COMISION → PENDIENTE_LEGALIZACION"""
        comision = self.get_object()
        error = self._transitar_estado(comision, EstadoComision.PENDIENTE_LEGALIZACION)
        if error:
            return error

        # Calcular fecha límite de legalización
        from datetime import date
        config = ConfiguracionViaticos.objects.filter(
            empresa=comision.empresa
        ).first()
        dias_legalizacion = config.dias_legalizacion if config else 3
        comision.fecha_retorno = date.today()
        comision.fecha_limite_legalizacion = (
            CalculoViaticosService.calcular_fecha_limite_legalizacion(
                comision.fecha_retorno, dias_legalizacion
            )
        )
        comision.estado = EstadoComision.PENDIENTE_LEGALIZACION
        comision.save(update_fields=[
            'estado', 'fecha_retorno', 'fecha_limite_legalizacion',
            'fecha_actualizacion',
        ])
        logger.info(f"🔙 Comisión {comision.numero} — retorno registrado, legalizar antes de {comision.fecha_limite_legalizacion}")
        return Response(ComisionServicioDetailSerializer(comision).data)

    @action(detail=True, methods=['post'])
    def legalizar(self, request, pk=None):
        """PENDIENTE_LEGALIZACION → LEGALIZADO (+ genera OP/PP en Fase 2)"""
        comision = self.get_object()
        error = self._transitar_estado(comision, EstadoComision.LEGALIZADO)
        if error:
            return error

        serializer = LegalizarComisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        comision.fecha_retorno = serializer.validated_data['fecha_retorno']
        comision.informe_ejecutivo = serializer.validated_data['informe_ejecutivo']

        # Calcular reintegro si terminó antes
        dias_reales = CalculoViaticosService.calcular_dias(
            comision.fecha_inicio, comision.fecha_retorno
        )
        comision.valor_reintegro = CalculoViaticosService.calcular_reintegro(
            comision.valor_diario_viatico,
            comision.factor_pernoctacion,
            comision.dias_comision,
            dias_reales,
        )

        # Verificar si legalizó a tiempo
        from datetime import date
        if comision.fecha_limite_legalizacion:
            comision.legalizado_a_tiempo = date.today() <= comision.fecha_limite_legalizacion

        comision.estado = EstadoComision.LEGALIZADO
        # TODO: Fase 2 — generar OP/PP automáticamente
        comision.save()
        logger.info(f"📝 Comisión {comision.numero} legalizada. Reintegro: ${comision.valor_reintegro}")
        return Response(ComisionServicioDetailSerializer(comision).data)

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """Cualquier estado pre-pago → ANULADO"""
        comision = self.get_object()
        error = self._transitar_estado(comision, EstadoComision.ANULADO)
        if error:
            return error

        serializer = AnularComisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        comision.estado = EstadoComision.ANULADO
        # TODO: Fase 2 — anular PP→OP→RP→CDP en orden inverso
        comision.save(update_fields=['estado', 'fecha_actualizacion'])
        logger.info(f"❌ Comisión {comision.numero} anulada. Motivo: {serializer.validated_data['motivo']}")
        return Response(ComisionServicioDetailSerializer(comision).data)

    # ========================================
    # ACCIONES AUXILIARES
    # ========================================

    @action(detail=False, methods=['post'])
    def calcular(self, request):
        """Preview de cálculo de viáticos sin guardar."""
        serializer = CalculoPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        empresa = request.user.empresa

        # Obtener empleado
        from apps.nomina.infrastructure.models.empleados import Empleado
        try:
            empleado = Empleado.objects.get(id=data['empleado'], empresa=empresa)
        except Empleado.DoesNotExist:
            return Response(
                {'detail': 'Empleado no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Obtener escala vigente
        from apps.comun.models import VigenciaFiscal
        vigencia = VigenciaFiscal.objects.filter(
            empresa=empresa, estado='ABIERTA'
        ).first()
        if not vigencia:
            return Response(
                {'detail': 'No hay vigencia fiscal abierta.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        escala = EscalaViaticos.objects.filter(
            empresa=empresa, vigencia=vigencia, activa=True
        ).first()
        if not escala:
            return Response(
                {'detail': 'No hay escala de viáticos activa.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Construir entidad y calcular
        rangos = [
            RangoEscalaEntity(
                id=r.id, numero=r.numero,
                salario_desde=r.salario_desde, salario_hasta=r.salario_hasta,
                valor_diario_dentro_depto=r.valor_diario_dentro_depto,
                valor_diario_fuera_depto=r.valor_diario_fuera_depto,
            ) for r in escala.rangos.all()
        ]
        escala_entity = EscalaViaticosEntity(id=escala.id, rangos=rangos)

        try:
            calculo = CalculoViaticosService.calcular_viatico(
                escala=escala_entity,
                salario_base=empleado.salario_base,
                tipo_destino=data['tipo_destino'],
                fecha_inicio=data['fecha_inicio'],
                fecha_fin=data['fecha_fin'],
                pernocta=data['pernocta'],
                valor_transporte=data.get('valor_transporte', Decimal('0')),
            )
        except ValueError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        calculo['salario_base'] = str(empleado.salario_base)
        calculo['empleado_nombre'] = str(empleado)
        return Response(calculo)
