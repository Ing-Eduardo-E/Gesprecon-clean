"""
ViewSet para IngresoRecaudado (RCA-YYYY-NNNN)
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from decimal import Decimal
from apps.presupuestal.models import IngresoRecaudado, IngresoReconocido, IngresoProyectado
from apps.presupuestal.presentation.serializers.ingresos import (
    IngresoRecaudadoListSerializer,
    IngresoRecaudadoDetailSerializer,
    RegistrarRecaudoSerializer,
    AnularRecaudoSerializer,
    ConciliarRecaudoSerializer,
)
from apps.comun.models import VigenciaFiscal


class IngresoRecaudadoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar recaudos de ingresos (RCA-YYYY-NNNN)
    
    Endpoints:
    - GET /api/presupuestal/ingresos/recaudos/ - Listar recaudos
    - GET /api/presupuestal/ingresos/recaudos/{id}/ - Detalle de recaudo
    - POST /api/presupuestal/ingresos/recaudos/ - Registrar recaudo
    - POST /api/presupuestal/ingresos/recaudos/{id}/anular/ - Anular recaudo
    - POST /api/presupuestal/ingresos/recaudos/{id}/conciliar/ - Conciliar recaudo
    - GET /api/presupuestal/ingresos/recaudos/sin-conciliar/ - Recaudos sin conciliar
    """
    queryset = IngresoRecaudado.objects.select_related(
        "empresa",
        "vigencia",
        "rubro_ingreso",
        "tercero",
        "ingreso_reconocido",
        "created_by",
        "updated_by",
    ).all()
    
    def get_serializer_class(self):
        if self.action == "retrieve":
            return IngresoRecaudadoDetailSerializer
        elif self.action == "create":
            return RegistrarRecaudoSerializer
        elif self.action == "anular":
            return AnularRecaudoSerializer
        elif self.action == "conciliar":
            return ConciliarRecaudoSerializer
        return IngresoRecaudadoListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por empresa del usuario automáticamente
        empresa = getattr(self.request.user, 'empresa', None)
        if empresa:
            queryset = queryset.filter(empresa=empresa)
        
        # Filtros adicionales opcionales
        estado = self.request.query_params.get("estado")
        reconocimiento_id = self.request.query_params.get("reconocimiento_id")
        medio_pago = self.request.query_params.get("medio_pago")
        sin_conciliar = self.request.query_params.get("sin_conciliar")
        fecha_desde = self.request.query_params.get("fecha_desde")
        fecha_hasta = self.request.query_params.get("fecha_hasta")
        
        if estado:
            queryset = queryset.filter(estado=estado)
        if reconocimiento_id:
            queryset = queryset.filter(ingreso_reconocido_id=reconocimiento_id)
        if medio_pago:
            queryset = queryset.filter(medio_pago=medio_pago)
        if sin_conciliar == 'true':
            queryset = queryset.filter(estado=IngresoRecaudado.EstadoRecaudo.RECAUDADO)
        if fecha_desde:
            queryset = queryset.filter(fecha_recaudo__gte=fecha_desde)
        if fecha_hasta:
            queryset = queryset.filter(fecha_recaudo__lte=fecha_hasta)
        
        return queryset.order_by("-fecha_recaudo", "-numero_recaudo")
    
    def _generar_numero_recaudo(self, vigencia_anio):
        """Genera el siguiente número de recaudo RCA-YYYY-NNNN"""
        ultimo = IngresoRecaudado.objects.filter(
            numero_recaudo__startswith=f"RCA-{vigencia_anio}-"
        ).order_by("-numero_recaudo").first()
        
        if ultimo:
            try:
                ultimo_num = int(ultimo.numero_recaudo.split("-")[-1])
                nuevo_num = ultimo_num + 1
            except:
                nuevo_num = 1
        else:
            nuevo_num = 1
        
        return f"RCA-{vigencia_anio}-{nuevo_num:04d}"
    
    def create(self, request, *args, **kwargs):
        """
        Registrar recaudo de ingreso.
        Solo requiere reconocimiento_id - los demás datos se derivan automáticamente.
        """
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            empresa = getattr(request.user, 'empresa', None)
            if not empresa:
                return Response(
                    {"error": "Usuario sin empresa asignada"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Obtener reconocimiento (de él derivamos vigencia, rubro, tercero, etc.)
            reconocimiento_id = serializer.validated_data["reconocimiento_id"]
            try:
                reconocimiento = IngresoReconocido.objects.select_related(
                    'vigencia', 'rubro_ingreso', 'tercero', 'ingreso_proyectado'
                ).get(id=reconocimiento_id, empresa=empresa)
            except IngresoReconocido.DoesNotExist:
                return Response(
                    {"error": "Reconocimiento no encontrado"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Derivar vigencia del reconocimiento
            vigencia = reconocimiento.vigencia
            vigencia_anio = vigencia.anio
            
            # Validar estado del reconocimiento
            if reconocimiento.estado == IngresoReconocido.EstadoReconocimiento.ANULADO:
                return Response(
                    {"error": "No se puede recaudar un reconocimiento anulado"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if reconocimiento.estado == IngresoReconocido.EstadoReconocimiento.RECAUDADO_TOTAL:
                return Response(
                    {"error": "Este reconocimiento ya está completamente recaudado"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            valor_recaudado = serializer.validated_data["valor_recaudado"]
            
            # Validar que no exceda saldo por recaudar
            if valor_recaudado > reconocimiento.saldo_por_recaudar:
                return Response(
                    {"error": f"El valor ({valor_recaudado}) excede el saldo por recaudar ({reconocimiento.saldo_por_recaudar})"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Derivar tercero del reconocimiento o del deudor
            tercero = reconocimiento.tercero
            if not tercero and hasattr(reconocimiento, 'deudor') and reconocimiento.deudor:
                # Si hay deudor pero no tercero, intentar obtener el beneficiario del deudor
                deudor = reconocimiento.deudor
                if hasattr(deudor, 'beneficiario') and deudor.beneficiario:
                    tercero = deudor.beneficiario
            
            with transaction.atomic():
                # Crear recaudo - derivar concepto del reconocimiento
                concepto = f"Recaudo de {reconocimiento.numero_reconocimiento} - {reconocimiento.concepto[:50]}"
                
                recaudo = IngresoRecaudado.objects.create(
                    empresa=empresa,
                    vigencia=vigencia,
                    numero_recaudo=self._generar_numero_recaudo(vigencia_anio),
                    fecha_recaudo=serializer.validated_data["fecha_recaudo"],
                    ingreso_reconocido=reconocimiento,
                    rubro_ingreso=reconocimiento.rubro_ingreso,
                    valor_recaudado=valor_recaudado,
                    tercero=tercero,  # Puede ser None si el reconocimiento no tiene tercero ni deudor
                    medio_pago=serializer.validated_data["medio_pago"],
                    numero_transaccion=serializer.validated_data.get("numero_transaccion") or "",
                    banco=serializer.validated_data.get("banco") or "",
                    cuenta_bancaria=serializer.validated_data.get("numero_cuenta") or "",
                    concepto=concepto,
                    observaciones=serializer.validated_data.get("observaciones") or "",
                    estado=IngresoRecaudado.EstadoRecaudo.RECAUDADO,
                    created_by=request.user,
                )
                
                # Actualizar reconocimiento
                reconocimiento.valor_recaudado += valor_recaudado
                reconocimiento.saldo_por_recaudar = reconocimiento.valor_reconocido - reconocimiento.valor_recaudado
                
                # Actualizar estado del reconocimiento
                if reconocimiento.saldo_por_recaudar == 0:
                    reconocimiento.estado = IngresoReconocido.EstadoReconocimiento.RECAUDADO_TOTAL
                else:
                    reconocimiento.estado = IngresoReconocido.EstadoReconocimiento.RECAUDADO_PARCIAL
                reconocimiento.save()
                
                # Actualizar ingreso proyectado
                ingreso_proyectado = reconocimiento.ingreso_proyectado
                ingreso_proyectado.valor_recaudado += valor_recaudado
                ingreso_proyectado.saldo_por_recaudar = ingreso_proyectado.valor_reconocido - ingreso_proyectado.valor_recaudado
                ingreso_proyectado.save()
            
            return Response(
                IngresoRecaudadoDetailSerializer(recaudo).data,
                status=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anular un recaudo de ingreso"""
        recaudo = self.get_object()
        serializer = AnularRecaudoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            if recaudo.estado == IngresoRecaudado.EstadoRecaudo.ANULADO:
                return Response(
                    {"error": "El recaudo ya está anulado"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            with transaction.atomic():
                # Anular recaudo
                recaudo.estado = IngresoRecaudado.EstadoRecaudo.ANULADO
                recaudo.fecha_anulacion = serializer.validated_data["fecha_anulacion"]
                recaudo.motivo_anulacion = serializer.validated_data["motivo_anulacion"]
                recaudo.updated_by = request.user
                recaudo.save()
                
                # Actualizar reconocimiento
                reconocimiento = recaudo.ingreso_reconocido
                reconocimiento.valor_recaudado -= recaudo.valor_recaudado
                reconocimiento.saldo_por_recaudar = reconocimiento.valor_reconocido - reconocimiento.valor_recaudado
                
                # Actualizar estado del reconocimiento
                if reconocimiento.valor_recaudado == 0:
                    reconocimiento.estado = IngresoReconocido.EstadoReconocimiento.RECONOCIDO
                else:
                    reconocimiento.estado = IngresoReconocido.EstadoReconocimiento.RECAUDADO_PARCIAL
                reconocimiento.save()
                
                # Actualizar ingreso proyectado
                ingreso_proyectado = reconocimiento.ingreso_proyectado
                ingreso_proyectado.valor_recaudado -= recaudo.valor_recaudado
                ingreso_proyectado.saldo_por_recaudar = ingreso_proyectado.valor_reconocido - ingreso_proyectado.valor_recaudado
                ingreso_proyectado.save()
            
            return Response(
                IngresoRecaudadoDetailSerializer(recaudo).data,
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=["post"])
    def conciliar(self, request, pk=None):
        """Conciliar un recaudo con el banco"""
        recaudo = self.get_object()
        serializer = ConciliarRecaudoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            if recaudo.estado == IngresoRecaudado.EstadoRecaudo.ANULADO:
                return Response(
                    {"error": "No se puede conciliar un recaudo anulado"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if recaudo.estado == IngresoRecaudado.EstadoRecaudo.CONCILIADO:
                return Response(
                    {"error": "El recaudo ya está conciliado"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Conciliar
            recaudo.estado = IngresoRecaudado.EstadoRecaudo.CONCILIADO
            recaudo.fecha_conciliacion = serializer.validated_data["fecha_conciliacion"]
            recaudo.updated_by = request.user
            recaudo.save()
            
            return Response(
                IngresoRecaudadoDetailSerializer(recaudo).data,
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=["get"], url_path="sin-conciliar")
    def sin_conciliar(self, request):
        """Obtener recaudos pendientes de conciliación bancaria"""
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {"error": "Usuario sin empresa asignada"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(
            empresa=empresa,
            estado=IngresoRecaudado.EstadoRecaudo.RECAUDADO
        ).order_by("-fecha_recaudo", "-numero_recaudo")
        
        serializer = IngresoRecaudadoListSerializer(queryset, many=True)
        return Response(serializer.data)
