"""
ViewSet para IngresoReconocido (REC-YYYY-NNNN)
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Sum, Count
from django.db import transaction
from decimal import Decimal
from datetime import date
from apps.presupuestal.models import IngresoReconocido, IngresoProyectado
from apps.presupuestal.presentation.serializers.ingresos import (
    IngresoReconocidoListSerializer,
    IngresoReconocidoDetailSerializer,
    ReconocerIngresoSerializer,
    AnularReconocimientoSerializer,
)
from apps.comun.models import VigenciaFiscal
from apps.beneficiarios.models import Beneficiario
from apps.deudores.models import Deudor


class IngresoReconocidoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar reconocimientos de ingresos (REC-YYYY-NNNN)
    
    Endpoints:
    - GET /api/presupuestal/ingresos/reconocidos/ - Listar reconocimientos
    - GET /api/presupuestal/ingresos/reconocidos/{id}/ - Detalle de reconocimiento
    - POST /api/presupuestal/ingresos/reconocidos/ - Crear reconocimiento
    - POST /api/presupuestal/ingresos/reconocidos/{id}/anular/ - Anular reconocimiento
    - GET /api/presupuestal/ingresos/reconocidos/cartera/ - Consultar cartera con aging
    - GET /api/presupuestal/ingresos/reconocidos/vencidos/ - Reconocimientos vencidos
    """
    queryset = IngresoReconocido.objects.select_related(
        "empresa",
        "vigencia",
        "rubro_ingreso",
        "deudor",
        "tercero",
        "ingreso_proyectado",
        "created_by",
        "updated_by",
    ).all()
    
    def get_serializer_class(self):
        if self.action == "retrieve":
            return IngresoReconocidoDetailSerializer
        elif self.action == "create":
            return ReconocerIngresoSerializer
        elif self.action == "anular":
            return AnularReconocimientoSerializer
        return IngresoReconocidoListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por empresa del usuario automáticamente
        empresa = getattr(self.request.user, 'empresa', None)
        if empresa:
            queryset = queryset.filter(empresa=empresa)
        
        # Filtros adicionales opcionales
        vigencia = self.request.query_params.get("vigencia")
        estado = self.request.query_params.get("estado")
        tercero_nit = self.request.query_params.get("tercero_nit")
        rubro_id = self.request.query_params.get("rubro_id")
        vencidos = self.request.query_params.get("vencidos")
        fecha_desde = self.request.query_params.get("fecha_desde")
        fecha_hasta = self.request.query_params.get("fecha_hasta")
        
        if vigencia:
            queryset = queryset.filter(vigencia__anio=vigencia)
        if estado:
            queryset = queryset.filter(estado=estado)
        if tercero_nit:
            queryset = queryset.filter(tercero__numero_identificacion__icontains=tercero_nit)
        if rubro_id:
            queryset = queryset.filter(rubro_ingreso_id=rubro_id)
        if vencidos == 'true':
            queryset = queryset.filter(dias_vencidos__gt=0)
        if fecha_desde:
            queryset = queryset.filter(fecha_reconocimiento__gte=fecha_desde)
        if fecha_hasta:
            queryset = queryset.filter(fecha_reconocimiento__lte=fecha_hasta)
        
        return queryset.order_by("-fecha_reconocimiento", "-numero_reconocimiento")
    
    def _generar_numero_reconocimiento(self, vigencia_anio):
        """Genera el siguiente número de reconocimiento REC-YYYY-NNNN"""
        ultimo = IngresoReconocido.objects.filter(
            numero_reconocimiento__startswith=f"REC-{vigencia_anio}-"
        ).order_by("-numero_reconocimiento").first()
        
        if ultimo:
            try:
                ultimo_num = int(ultimo.numero_reconocimiento.split("-")[-1])
                nuevo_num = ultimo_num + 1
            except:
                nuevo_num = 1
        else:
            nuevo_num = 1
        
        return f"REC-{vigencia_anio}-{nuevo_num:04d}"
    
    def create(self, request, *args, **kwargs):
        """
        Crear reconocimiento de ingreso directamente
        
        El frontend solo envía: rubro_id, deudor_id, valor_reconocido, concepto, fechas
        El ViewSet deriva: empresa, vigencia, ingreso_proyectado
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Obtener empresa del usuario
            empresa = getattr(request.user, 'empresa', None)
            if not empresa:
                return Response(
                    {"error": "Usuario sin empresa asignada"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            rubro_id = serializer.validated_data["rubro_id"]
            
            # Obtener vigencia activa desde el contexto global (X-Vigencia-Id o fallback ABIERTA)
            from apps.comun.utils.empresa_context import get_vigencia_activa_o_error
            try:
                vigencia_anio = get_vigencia_activa_o_error(request)
                vigencia = VigenciaFiscal.objects.get(empresa=empresa, anio=vigencia_anio)
            except (ValueError, VigenciaFiscal.DoesNotExist) as e:
                return Response(
                    {"error": f"Error obteniendo vigencia activa para la empresa: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Buscar el ingreso proyectado asociado al rubro
            try:
                ingreso_proyectado = IngresoProyectado.objects.get(
                    empresa=empresa,
                    vigencia=vigencia,
                    rubro_ingreso_id=rubro_id
                )
            except IngresoProyectado.DoesNotExist:
                return Response(
                    {"error": f"No existe presupuesto de ingreso proyectado para el rubro {rubro_id} en la vigencia {vigencia.anio}"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Obtener deudor (nuevo) o tercero (legacy)
            deudor = None
            tercero = None
            
            if serializer.validated_data.get("deudor_id"):
                try:
                    deudor = Deudor.objects.get(id=serializer.validated_data["deudor_id"])
                except Deudor.DoesNotExist:
                    return Response(
                        {"error": "Deudor no encontrado"},
                        status=status.HTTP_404_NOT_FOUND
                    )
            elif serializer.validated_data.get("tercero_id"):
                # Legacy: usar tercero (beneficiario)
                try:
                    tercero = Beneficiario.objects.get(id=serializer.validated_data["tercero_id"])
                except Beneficiario.DoesNotExist:
                    return Response(
                        {"error": "Tercero no encontrado"},
                        status=status.HTTP_404_NOT_FOUND
                    )
            
            valor_reconocido = serializer.validated_data["valor_reconocido"]
            
            # Nota: Ya no se valida contra saldo por reconocer.
            # El presupuesto es independiente de los reconocimientos.
            # Si el total reconocido supera el presupuesto, el usuario decide
            # si hace una adición presupuestal desde el módulo correspondiente.
            
            with transaction.atomic():
                # Crear reconocimiento
                reconocimiento = IngresoReconocido.objects.create(
                    empresa=empresa,
                    vigencia=vigencia,
                    numero_reconocimiento=self._generar_numero_reconocimiento(vigencia.anio),
                    fecha_reconocimiento=serializer.validated_data["fecha_reconocimiento"],
                    ingreso_proyectado=ingreso_proyectado,
                    rubro_ingreso=ingreso_proyectado.rubro_ingreso,
                    valor_reconocido=valor_reconocido,
                    valor_recaudado=Decimal("0.00"),
                    saldo_por_recaudar=valor_reconocido,
                    deudor=deudor,
                    tercero=tercero,
                    concepto=serializer.validated_data["concepto"],
                    numero_factura=serializer.validated_data.get("numero_factura"),
                    fecha_vencimiento=serializer.validated_data.get("fecha_vencimiento"),
                    observaciones=serializer.validated_data.get("observaciones"),
                    estado=IngresoReconocido.EstadoReconocimiento.RECONOCIDO,
                    created_by=request.user,
                )
                
                # Calcular días vencidos si tiene fecha de vencimiento
                if reconocimiento.fecha_vencimiento:
                    reconocimiento.calcular_dias_vencidos()
                
                # Actualizar ingreso proyectado - solo el valor_reconocido (ejecución)
                # El valor_proyectado (presupuesto) solo se modifica desde Modificaciones Presupuestales
                ingreso_proyectado.valor_reconocido += valor_reconocido
                ingreso_proyectado.saldo_por_reconocer = ingreso_proyectado.valor_proyectado - ingreso_proyectado.valor_reconocido
                ingreso_proyectado.saldo_por_recaudar = ingreso_proyectado.valor_reconocido - ingreso_proyectado.valor_recaudado
                ingreso_proyectado.save()
            
            return Response(
                IngresoReconocidoDetailSerializer(reconocimiento).data,
                status=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            import traceback
            print(f"Error al crear reconocimiento: {e}")
            print(traceback.format_exc())
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=["post"])
    def anular(self, request, pk=None):
        """Anular un reconocimiento de ingreso"""
        reconocimiento = self.get_object()
        serializer = AnularReconocimientoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Validar que se puede anular
            if reconocimiento.estado == IngresoReconocido.EstadoReconocimiento.ANULADO:
                return Response(
                    {"error": "El reconocimiento ya está anulado"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if reconocimiento.valor_recaudado > 0:
                return Response(
                    {"error": "No se puede anular un reconocimiento con recaudos registrados"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            with transaction.atomic():
                # Anular
                reconocimiento.estado = IngresoReconocido.EstadoReconocimiento.ANULADO
                reconocimiento.fecha_anulacion = serializer.validated_data["fecha_anulacion"]
                reconocimiento.motivo_anulacion = serializer.validated_data["motivo_anulacion"]
                reconocimiento.updated_by = request.user
                reconocimiento.save()
                
                # Actualizar ingreso proyectado
                ingreso_proyectado = reconocimiento.ingreso_proyectado
                ingreso_proyectado.valor_reconocido -= reconocimiento.valor_reconocido
                ingreso_proyectado.saldo_por_reconocer = ingreso_proyectado.valor_proyectado - ingreso_proyectado.valor_reconocido
                ingreso_proyectado.save()
            
            return Response(
                IngresoReconocidoDetailSerializer(reconocimiento).data,
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=["get"])
    def cartera(self, request):
        """
        Consultar cartera con análisis de aging (antigüedad)
        
        Query params:
        - vigencia: Año de vigencia (opcional)
        - rubro_id: ID del rubro (opcional)
        - tercero_nit: NIT del tercero (opcional)
        - solo_vencidos: Solo mostrar vencidos (opcional)
        
        Returns:
        - aging: Clasificación por días de vencimiento
        - reconocimientos: Lista de documentos pendientes
        - indicadores: Totales y porcentajes
        """
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {"error": "Usuario sin empresa asignada"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        vigencia = request.query_params.get("vigencia")
        rubro_id = request.query_params.get("rubro_id")
        tercero_nit = request.query_params.get("tercero_nit")
        solo_vencidos = request.query_params.get("solo_vencidos") == 'true'
        
        # Queryset base: pendientes de recaudar
        queryset = self.get_queryset().filter(
            empresa=empresa,
            estado__in=[
                IngresoReconocido.EstadoReconocimiento.RECONOCIDO,
                IngresoReconocido.EstadoReconocimiento.RECAUDADO_PARCIAL
            ]
        )
        
        if vigencia:
            queryset = queryset.filter(vigencia__anio=vigencia)
        if rubro_id:
            queryset = queryset.filter(rubro_ingreso_id=rubro_id)
        if tercero_nit:
            queryset = queryset.filter(tercero__numero_identificacion__icontains=tercero_nit)
        if solo_vencidos:
            queryset = queryset.filter(dias_vencidos__gt=0)
        
        # Actualizar días vencidos antes de calcular
        for rec in queryset:
            if rec.fecha_vencimiento:
                hoy = date.today()
                if hoy > rec.fecha_vencimiento:
                    rec.dias_vencidos = (hoy - rec.fecha_vencimiento).days
                else:
                    rec.dias_vencidos = 0
                rec.save(update_fields=["dias_vencidos"])
        
        # Calcular aging (antigüedad de cartera)
        total_cartera = queryset.aggregate(total=Sum("saldo_por_recaudar"))["total"] or Decimal("0.00")
        
        # Clasificación por días vencidos
        menor_30 = queryset.filter(dias_vencidos__gt=0, dias_vencidos__lte=30).aggregate(
            total=Sum("saldo_por_recaudar"))["total"] or Decimal("0.00")
        
        entre_30_60 = queryset.filter(dias_vencidos__gt=30, dias_vencidos__lte=60).aggregate(
            total=Sum("saldo_por_recaudar"))["total"] or Decimal("0.00")
        
        entre_60_90 = queryset.filter(dias_vencidos__gt=60, dias_vencidos__lte=90).aggregate(
            total=Sum("saldo_por_recaudar"))["total"] or Decimal("0.00")
        
        mayor_90 = queryset.filter(dias_vencidos__gt=90).aggregate(
            total=Sum("saldo_por_recaudar"))["total"] or Decimal("0.00")
        
        total_vencido = menor_30 + entre_30_60 + entre_60_90 + mayor_90
        valor_vigente = total_cartera - total_vencido
        
        # Indicadores
        total_reconocido = queryset.aggregate(total=Sum("valor_reconocido"))["total"] or Decimal("0.00")
        total_recaudado = queryset.aggregate(total=Sum("valor_recaudado"))["total"] or Decimal("0.00")
        
        porcentaje_recaudado = float((total_recaudado / total_reconocido * 100) if total_reconocido > 0 else 0)
        
        cantidad_vencidos = queryset.filter(dias_vencidos__gt=0).count()
        cantidad_total = queryset.count()
        
        # Ordenar por días vencidos (mayor a menor)
        queryset = queryset.order_by("-dias_vencidos", "-fecha_reconocimiento")
        
        serializer = IngresoReconocidoListSerializer(queryset, many=True)
        
        return Response({
            "aging": {
                "total_cartera": str(total_cartera),
                "total_vencido": str(total_vencido),
                "menor_30_dias": str(menor_30),
                "entre_30_60_dias": str(entre_30_60),
                "entre_60_90_dias": str(entre_60_90),
                "mayor_90_dias": str(mayor_90),
                "porcentaje_recaudado": f"{porcentaje_recaudado:.2f}",
                "cantidad_vencidos": cantidad_vencidos,
                "valor_vencido": str(total_vencido),
            },
            "reconocimientos": serializer.data,
            "indicadores": {
                "total_reconocido": str(total_reconocido),
                "total_recaudado": str(total_recaudado),
                "porcentaje_recaudado": f"{porcentaje_recaudado:.2f}",
                "cantidad_total": cantidad_total,
                "cantidad_vencidos": cantidad_vencidos,
                "valor_vencido": str(total_vencido),
                "valor_vigente": str(valor_vigente),
            }
        })
    
    @action(detail=False, methods=["get"])
    def vencidos(self, request):
        """Obtener reconocimientos vencidos pendientes de recaudo"""
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {"error": "Usuario sin empresa asignada"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(
            empresa=empresa,
            dias_vencidos__gt=0,
            estado__in=[
                IngresoReconocido.EstadoReconocimiento.RECONOCIDO,
                IngresoReconocido.EstadoReconocimiento.RECAUDADO_PARCIAL
            ]
        ).order_by("-dias_vencidos", "-fecha_reconocimiento")
        
        serializer = IngresoReconocidoListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def modificar(self, request, pk=None):
        """
        Modificar (adición/reducción) un reconocimiento de ingreso.
        
        POST /api/presupuestal/ingresos/reconocidos/{id}/modificar/
        
        Body:
        {
            "tipo": "ADICION" | "REDUCCION",
            "valor_modificacion": 560000.00,
            "fecha_modificacion": "2025-03-15",
            "justificacion": "Incremento presupuestal por Resolución 123",
            "documento_soporte": "Resolución 123 de 2025"  // opcional
        }
        """
        from apps.presupuestal.presentation.serializers.ingresos import (
            ModificarReconocimientoSerializer,
            ModificacionReconocimientoSerializer,
        )
        from apps.presupuestal.models import ModificacionReconocimiento
        
        reconocimiento = self.get_object()
        serializer = ModificarReconocimientoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Validar que se puede modificar
            if not reconocimiento.puede_modificarse():
                return Response(
                    {"error": "El reconocimiento no puede ser modificado (estado inválido)"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            tipo = serializer.validated_data["tipo"]
            valor_modificacion = serializer.validated_data["valor_modificacion"]
            fecha_modificacion = serializer.validated_data["fecha_modificacion"]
            justificacion = serializer.validated_data["justificacion"]
            documento_soporte = serializer.validated_data.get("documento_soporte")
            
            valor_anterior = reconocimiento.valor_reconocido
            
            # Calcular nuevo valor
            if tipo == "ADICION":
                valor_nuevo = valor_anterior + valor_modificacion
            else:  # REDUCCION
                valor_nuevo = valor_anterior - valor_modificacion
                
                # Validar que no quede menor que lo recaudado
                if valor_nuevo < reconocimiento.valor_recaudado:
                    return Response(
                        {"error": f"No se puede reducir. El valor nuevo ({valor_nuevo}) sería menor que lo ya recaudado ({reconocimiento.valor_recaudado})"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Validar que no quede en cero o negativo
                if valor_nuevo <= 0:
                    return Response(
                        {"error": "La reducción haría que el valor reconocido sea cero o negativo"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Generar número de modificación
            numero_modificacion = self._generar_numero_modificacion(reconocimiento)
            
            with transaction.atomic():
                # Crear registro de modificación
                modificacion = ModificacionReconocimiento.objects.create(
                    reconocimiento=reconocimiento,
                    numero_modificacion=numero_modificacion,
                    fecha_modificacion=fecha_modificacion,
                    tipo=tipo,
                    valor_modificacion=valor_modificacion,
                    valor_anterior=valor_anterior,
                    valor_nuevo=valor_nuevo,
                    justificacion=justificacion,
                    documento_soporte=documento_soporte,
                    created_by=request.user,
                )
                
                # Actualizar reconocimiento
                reconocimiento.valor_reconocido = valor_nuevo
                reconocimiento.saldo_por_recaudar = valor_nuevo - reconocimiento.valor_recaudado
                
                # Actualizar total de modificaciones
                if tipo == "ADICION":
                    reconocimiento.total_modificaciones += valor_modificacion
                else:
                    reconocimiento.total_modificaciones -= valor_modificacion
                
                reconocimiento.updated_by = request.user
                reconocimiento.save()
                
                # Actualizar ingreso proyectado - solo el valor_reconocido (ejecución)
                # El valor_proyectado (presupuesto) NO se modifica aquí.
                # Si el usuario necesita ajustar el presupuesto, debe hacerlo
                # desde el módulo de Modificaciones Presupuestales.
                ingreso_proyectado = reconocimiento.ingreso_proyectado
                if tipo == "ADICION":
                    ingreso_proyectado.valor_reconocido += valor_modificacion
                else:
                    ingreso_proyectado.valor_reconocido -= valor_modificacion
                
                # Recalcular saldos
                ingreso_proyectado.saldo_por_reconocer = ingreso_proyectado.valor_proyectado - ingreso_proyectado.valor_reconocido
                ingreso_proyectado.saldo_por_recaudar = ingreso_proyectado.valor_reconocido - ingreso_proyectado.valor_recaudado
                ingreso_proyectado.save()
            
            return Response({
                "message": f"Reconocimiento modificado exitosamente",
                "modificacion": ModificacionReconocimientoSerializer(modificacion).data,
                "reconocimiento": IngresoReconocidoDetailSerializer(reconocimiento).data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            import traceback
            print(f"Error al modificar reconocimiento: {e}")
            print(traceback.format_exc())
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=["get"])
    def historial_modificaciones(self, request, pk=None):
        """
        Obtener historial de modificaciones de un reconocimiento.
        
        GET /api/presupuestal/ingresos/reconocidos/{id}/historial_modificaciones/
        """
        from apps.presupuestal.presentation.serializers.ingresos import ModificacionReconocimientoSerializer
        
        reconocimiento = self.get_object()
        modificaciones = reconocimiento.modificaciones.all().order_by("-fecha_modificacion", "-created_at")
        
        return Response({
            "reconocimiento_id": reconocimiento.id,
            "numero_reconocimiento": reconocimiento.numero_reconocimiento,
            "valor_original": str(reconocimiento.valor_original),
            "valor_actual": str(reconocimiento.valor_reconocido),
            "total_modificaciones": str(reconocimiento.total_modificaciones),
            "cantidad_modificaciones": modificaciones.count(),
            "modificaciones": ModificacionReconocimientoSerializer(modificaciones, many=True).data
        })
    
    def _generar_numero_modificacion(self, reconocimiento):
        """
        Genera el número de modificación: MOD-REC-2025-0001-1
        """
        from apps.presupuestal.models import ModificacionReconocimiento
        
        # Contar modificaciones existentes del reconocimiento
        count = reconocimiento.modificaciones.count() + 1
        
        # Formato: MOD-{numero_reconocimiento}-{secuencial}
        return f"MOD-{reconocimiento.numero_reconocimiento}-{count}"
