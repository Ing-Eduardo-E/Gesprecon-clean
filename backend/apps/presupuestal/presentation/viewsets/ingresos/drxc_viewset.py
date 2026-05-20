"""
ViewSet para DRXC - Documento de Recaudo por Clasificar (DRXC-YYYY-NNNN)
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Sum, Count
from decimal import Decimal
from apps.presupuestal.infrastructure.models.ingresos.drxc_model import (
    DocumentoRecaudoPorClasificar,
    ClasificacionDRXC,
    EstadoDRXC,
)
from apps.presupuestal.models import RubroPresupuestal, IngresoReconocido
from apps.presupuestal.presentation.serializers.ingresos import (
    DRXCListSerializer,
    DRXCDetailSerializer,
    DRXCCreateSerializer,
    ClasificarDRXCSerializer,
    AnularDRXCSerializer,
)
from apps.comun.models import VigenciaFiscal


class DRXCViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar DRXC (Documentos de Recaudo por Clasificar)

    Endpoints:
    - GET    /api/presupuestal/ingresos/drxc/             - Listar DRXC
    - GET    /api/presupuestal/ingresos/drxc/{id}/        - Detalle DRXC
    - POST   /api/presupuestal/ingresos/drxc/             - Crear DRXC
    - POST   /api/presupuestal/ingresos/drxc/{id}/clasificar/  - Clasificar DRXC
    - POST   /api/presupuestal/ingresos/drxc/{id}/anular/      - Anular DRXC
    - GET    /api/presupuestal/ingresos/drxc/resumen/          - Resumen estadístico
    """

    queryset = DocumentoRecaudoPorClasificar.objects.select_related(
        "empresa",
        "vigencia",
        "registrado_por",
    ).prefetch_related(
        "clasificaciones",
        "clasificaciones__rubro_ingreso",
        "clasificaciones__ingreso_reconocido",
        "clasificaciones__ingreso_recaudado",
        "clasificaciones__clasificado_por",
    ).all()

    def get_serializer_class(self):
        if self.action == "retrieve":
            return DRXCDetailSerializer
        elif self.action == "create":
            return DRXCCreateSerializer
        elif self.action == "clasificar":
            return ClasificarDRXCSerializer
        elif self.action == "anular":
            return AnularDRXCSerializer
        return DRXCListSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        # Filtrar por empresa del usuario
        empresa = getattr(self.request.user, "empresa", None)
        if empresa:
            queryset = queryset.filter(empresa=empresa)

        # Filtros opcionales
        estado = self.request.query_params.get("estado")
        origen = self.request.query_params.get("origen_recaudo")
        fecha_desde = self.request.query_params.get("fecha_desde")
        fecha_hasta = self.request.query_params.get("fecha_hasta")
        search = self.request.query_params.get("search")

        if estado:
            queryset = queryset.filter(estado=estado)
        if origen:
            queryset = queryset.filter(origen_recaudo=origen)
        if fecha_desde:
            queryset = queryset.filter(fecha_recaudo__gte=fecha_desde)
        if fecha_hasta:
            queryset = queryset.filter(fecha_recaudo__lte=fecha_hasta)
        if search:
            queryset = queryset.filter(
                models_Q_or_filter(search)
            )

        return queryset.order_by("-fecha_recaudo", "-numero_drxc")

    def create(self, request, *args, **kwargs):
        """Crear un nuevo DRXC"""
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            empresa = getattr(request.user, "empresa", None)
            if not empresa:
                return Response(
                    {"error": "Usuario sin empresa asignada"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Obtener vigencia activa
            vigencia_id = request.headers.get("X-Vigencia-Id")
            if not vigencia_id:
                return Response(
                    {"error": "Debe seleccionar una vigencia fiscal"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                vigencia = VigenciaFiscal.objects.get(id=vigencia_id, empresa=empresa)
            except VigenciaFiscal.DoesNotExist:
                return Response(
                    {"error": "Vigencia fiscal no encontrada"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            data = serializer.validated_data

            with transaction.atomic():
                drxc = DocumentoRecaudoPorClasificar(
                    empresa=empresa,
                    vigencia=vigencia,
                    fecha_recaudo=data["fecha_recaudo"],
                    valor_total=data["valor_total"],
                    origen_recaudo=data["origen_recaudo"],
                    referencia_bancaria=data.get("referencia_bancaria", ""),
                    cuenta_bancaria=data.get("cuenta_bancaria", ""),
                    entidad_bancaria=data.get("entidad_bancaria", ""),
                    tercero_nombre=data.get("tercero_nombre", ""),
                    tercero_identificacion=data.get("tercero_identificacion", ""),
                    concepto=data.get("concepto", ""),
                    observaciones=data.get("observaciones", ""),
                    registrado_por=request.user,
                )
                drxc.save()

            result = DRXCDetailSerializer(drxc).data
            return Response(result, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["post"])
    def clasificar(self, request, pk=None):
        """
        Clasificar (parcial o totalmente) un DRXC vinculándolo a un rubro de ingreso.
        Opcionalmente vincula a un IngresoReconocido.
        """
        drxc = self.get_object()
        serializer = ClasificarDRXCSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            data = serializer.validated_data
            empresa = getattr(request.user, "empresa", None)

            # Validar rubro de ingreso
            try:
                rubro = RubroPresupuestal.objects.get(
                    id=data["rubro_ingreso_id"], empresa=empresa
                )
            except RubroPresupuestal.DoesNotExist:
                return Response(
                    {"error": "Rubro de ingreso no encontrado"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # Validar ingreso reconocido (opcional)
            ingreso_reconocido = None
            if data.get("ingreso_reconocido_id"):
                try:
                    ingreso_reconocido = IngresoReconocido.objects.get(
                        id=data["ingreso_reconocido_id"], empresa=empresa
                    )
                except IngresoReconocido.DoesNotExist:
                    return Response(
                        {"error": "Ingreso reconocido no encontrado"},
                        status=status.HTTP_404_NOT_FOUND,
                    )

            valor = data["valor"]

            with transaction.atomic():
                # Crear la clasificación
                clasificacion = ClasificacionDRXC.objects.create(
                    drxc=drxc,
                    rubro_ingreso=rubro,
                    ingreso_reconocido=ingreso_reconocido,
                    valor=valor,
                    observaciones=data.get("observaciones", ""),
                    clasificado_por=request.user,
                )

                # Actualizar montos del DRXC
                drxc.clasificar_parcial(valor)

            result = DRXCDetailSerializer(drxc).data
            return Response(result, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anular un DRXC pendiente (sin clasificaciones)"""
        drxc = self.get_object()
        serializer = AnularDRXCSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            motivo = serializer.validated_data.get("motivo", "")
            with transaction.atomic():
                drxc.anular(motivo)

            result = DRXCDetailSerializer(drxc).data
            return Response(result, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=False, methods=["get"])
    def resumen(self, request):
        """Resumen estadístico de DRXC para la empresa/vigencia actual"""
        empresa = getattr(request.user, "empresa", None)
        if not empresa:
            return Response(
                {"error": "Usuario sin empresa asignada"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = DocumentoRecaudoPorClasificar.objects.filter(empresa=empresa)

        # Filtrar por vigencia si se envía
        vigencia_id = request.headers.get("X-Vigencia-Id")
        if vigencia_id:
            qs = qs.filter(vigencia_id=vigencia_id)

        totales = qs.exclude(estado=EstadoDRXC.ANULADO).aggregate(
            total_valor=Sum("valor_total"),
            total_clasificado=Sum("valor_clasificado"),
            total_pendiente=Sum("valor_pendiente"),
        )
        conteos = qs.values("estado").annotate(count=Count("id"))

        conteos_dict = {item["estado"]: item["count"] for item in conteos}

        return Response(
            {
                "total_documentos": qs.count(),
                "por_estado": {
                    "pendientes": conteos_dict.get(EstadoDRXC.PENDIENTE, 0),
                    "clasificados_parcial": conteos_dict.get(
                        EstadoDRXC.CLASIFICADO_PARCIAL, 0
                    ),
                    "clasificados": conteos_dict.get(EstadoDRXC.CLASIFICADO, 0),
                    "anulados": conteos_dict.get(EstadoDRXC.ANULADO, 0),
                },
                "montos": {
                    "total_valor": str(totales["total_valor"] or Decimal("0.00")),
                    "total_clasificado": str(
                        totales["total_clasificado"] or Decimal("0.00")
                    ),
                    "total_pendiente": str(
                        totales["total_pendiente"] or Decimal("0.00")
                    ),
                },
            }
        )


def models_Q_or_filter(search):
    """Helper para búsqueda por múltiples campos"""
    from django.db.models import Q

    return (
        Q(numero_drxc__icontains=search)
        | Q(tercero_nombre__icontains=search)
        | Q(tercero_identificacion__icontains=search)
        | Q(referencia_bancaria__icontains=search)
        | Q(concepto__icontains=search)
    )
