"""
ViewSet para IngresoProyectado y estadísticas
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Count, Q
from django.db import transaction
from decimal import Decimal
from apps.presupuestal.models import IngresoProyectado, IngresoReconocido, RubroPresupuestal
from apps.presupuestal.presentation.serializers.ingresos import (
    IngresoProyectadoSerializer,
    IngresoProyectadoDetailSerializer,
)
from apps.comun.models import VigenciaFiscal


class IngresoProyectadoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar ingresos proyectados
    
    Endpoints:
    - GET /api/presupuestal/ingresos/proyectados/ - Listar proyecciones
    - GET /api/presupuestal/ingresos/proyectados/{id}/ - Detalle de proyección
    - GET /api/presupuestal/ingresos/proyectados/estadisticas/ - Dashboard de estadísticas
    - GET /api/presupuestal/ingresos/proyectados/totales/ - Totales por vigencia
    - POST /api/presupuestal/ingresos/proyectados/sincronizar-rubros/ - Sincronizar con rubros
    - POST /api/presupuestal/ingresos/proyectados/{id}/ajustar/ - Ajustar proyección
    """
    queryset = IngresoProyectado.objects.select_related(
        "empresa",
        "vigencia",
        "rubro_ingreso"
    ).all()
    
    def get_serializer_class(self):
        if self.action == "retrieve":
            return IngresoProyectadoDetailSerializer
        return IngresoProyectadoSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por empresa del usuario automáticamente
        empresa = getattr(self.request.user, 'empresa', None)
        if empresa:
            queryset = queryset.filter(empresa=empresa)
        
        # Filtros adicionales opcionales
        vigencia = self.request.query_params.get("vigencia")
        estado = self.request.query_params.get("estado")
        rubro_id = self.request.query_params.get("rubro_id")
        
        if vigencia:
            queryset = queryset.filter(vigencia__anio=vigencia)
        if estado:
            queryset = queryset.filter(estado=estado)
        if rubro_id:
            queryset = queryset.filter(rubro_ingreso_id=rubro_id)
        
        return queryset.order_by("rubro_ingreso__codigo_completo")
    
    @action(detail=False, methods=["get"])
    def estadisticas(self, request):
        """
        Obtener estadísticas del dashboard de ingresos
        
        Query params:
        - empresa_id: ID de la empresa (requerido)
        - vigencia: Año de vigencia (requerido)
        """
        from apps.comun.utils.empresa_context import get_vigencia_activa_o_error
        
        try:
            vigencia = get_vigencia_activa_o_error(request)
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        empresa_id = request.query_params.get("empresa_id")
        
        if not empresa_id:
            return Response(
                {"error": "Se requiere empresa_id"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Estadísticas de proyección
        proyecciones = IngresoProyectado.objects.filter(
            empresa_id=empresa_id,
            vigencia__anio=vigencia
        ).aggregate(
            total_proyectado=Sum("valor_proyectado"),
            total_reconocido=Sum("valor_reconocido"),
            total_recaudado=Sum("valor_recaudado"),
            saldo_por_reconocer=Sum("saldo_por_reconocer"),
            saldo_por_recaudar=Sum("saldo_por_recaudar"),
        )
        
        # Cantidades
        reconocimientos = IngresoReconocido.objects.filter(
            empresa_id=empresa_id,
            vigencia__anio=vigencia
        )
        
        cantidad_reconocimientos = reconocimientos.exclude(
            estado=IngresoReconocido.EstadoReconocimiento.ANULADO
        ).count()
        
        cantidad_recaudos = reconocimientos.exclude(
            estado=IngresoReconocido.EstadoReconocimiento.ANULADO
        ).aggregate(
            total=Count("recaudos")
        )["total"] or 0
        
        # Cartera
        cartera_vencida = reconocimientos.filter(
            dias_vencidos__gt=0
        ).exclude(
            estado__in=[
                IngresoReconocido.EstadoReconocimiento.ANULADO,
                IngresoReconocido.EstadoReconocimiento.RECAUDADO_TOTAL
            ]
        ).aggregate(
            total=Sum("saldo_por_recaudar")
        )["total"] or Decimal("0.00")
        
        cartera_por_vencer = reconocimientos.filter(
            dias_vencidos=0
        ).exclude(
            estado__in=[
                IngresoReconocido.EstadoReconocimiento.ANULADO,
                IngresoReconocido.EstadoReconocimiento.RECAUDADO_TOTAL
            ]
        ).aggregate(
            total=Sum("saldo_por_recaudar")
        )["total"] or Decimal("0.00")
        
        # Porcentajes
        total_proyectado = proyecciones["total_proyectado"] or Decimal("0.00")
        total_reconocido = proyecciones["total_reconocido"] or Decimal("0.00")
        total_recaudado = proyecciones["total_recaudado"] or Decimal("0.00")
        
        porcentaje_reconocido = float((total_reconocido / total_proyectado * 100) if total_proyectado > 0 else 0)
        porcentaje_recaudado = float((total_recaudado / total_reconocido * 100) if total_reconocido > 0 else 0)
        
        return Response({
            "total_proyectado": str(total_proyectado),
            "total_reconocido": str(total_reconocido),
            "total_recaudado": str(total_recaudado),
            "porcentaje_reconocido": round(porcentaje_reconocido, 2),
            "porcentaje_recaudado": round(porcentaje_recaudado, 2),
            "saldo_por_reconocer": str(proyecciones["saldo_por_reconocer"] or Decimal("0.00")),
            "saldo_por_recaudar": str(proyecciones["saldo_por_recaudar"] or Decimal("0.00")),
            "cantidad_reconocimientos": cantidad_reconocimientos,
            "cantidad_recaudos": cantidad_recaudos,
            "cartera_vencida": str(cartera_vencida),
            "cartera_por_vencer": str(cartera_por_vencer),
        })

    @action(detail=False, methods=["post"], url_path="sincronizar-rubros")
    def sincronizar_rubros(self, request):
        """
        Sincronizar rubros de ingresos aprobados con proyecciones.
        
        Crea IngresoProyectado para cada rubro de ingreso tipo 'C' (cuentas/hojas)
        que tenga presupuesto aprobado en la vigencia indicada.
        
        Body:
        - vigencia: Año de vigencia fiscal (requerido)
        
        Returns:
        - proyecciones_creadas: Número de nuevas proyecciones
        - proyecciones_actualizadas: Número de proyecciones actualizadas
        - proyecciones_existentes: Número que ya existían sin cambios
        - detalles: Lista de rubros procesados
        """
        import traceback
        
        try:
            from apps.comun.utils.empresa_context import get_vigencia_activa_o_error
            try:
                vigencia_anio = get_vigencia_activa_o_error(request)
            except ValueError as e:
                return Response(
                    {"error": str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Obtener empresa del usuario
            empresa = getattr(request.user, 'empresa', None)
            if not empresa:
                return Response(
                    {"error": "Usuario sin empresa asignada"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Obtener vigencia fiscal
            try:
                vigencia = VigenciaFiscal.objects.get(empresa=empresa, anio=vigencia_anio)
            except VigenciaFiscal.DoesNotExist:
                return Response(
                    {"error": f"Vigencia fiscal {vigencia_anio} no encontrada"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Obtener rubros de ingresos tipo 'C' (cuentas/hojas) con presupuesto
            # Nota: RubroPresupuestal.vigencia es un PositiveIntegerField (año), no FK
            rubros_ingreso = RubroPresupuestal.objects.filter(
                empresa=empresa,
                vigencia=vigencia_anio,  # vigencia es int, no FK
                tipo_presupuesto='INGRESO',
                tipo='C',  # Solo cuentas/hojas (no padres)
                presupuesto_inicial__gt=0
            )
            
            proyecciones_creadas = 0
            proyecciones_actualizadas = 0
            proyecciones_existentes = 0
            detalles = []
            total_proyectado = Decimal("0.00")
            
            with transaction.atomic():
                for rubro in rubros_ingreso:
                    valor_proyectado = rubro.presupuesto_inicial
                    total_proyectado += valor_proyectado
                    
                    # Verificar si ya existe proyección para este rubro
                    proyeccion_existente = IngresoProyectado.objects.filter(
                        empresa=empresa,
                        vigencia=vigencia,
                        rubro_ingreso=rubro
                    ).first()
                    
                    if proyeccion_existente:
                        # Si el valor cambió, actualizar
                        if proyeccion_existente.valor_proyectado != valor_proyectado:
                            proyeccion_existente.valor_proyectado = valor_proyectado
                            proyeccion_existente.saldo_por_reconocer = valor_proyectado - proyeccion_existente.valor_reconocido
                            proyeccion_existente.save()
                            proyecciones_actualizadas += 1
                            detalles.append({
                                "rubro": rubro.codigo_completo,
                                "nombre": rubro.nombre_cuenta,
                                "accion": "ACTUALIZADO",
                                "valor": str(valor_proyectado)
                            })
                        else:
                            proyecciones_existentes += 1
                            detalles.append({
                                "rubro": rubro.codigo_completo,
                                "nombre": rubro.nombre_cuenta,
                                "accion": "YA_EXISTE",
                                "valor": str(valor_proyectado)
                            })
                    else:
                        # Crear nueva proyección
                        IngresoProyectado.objects.create(
                            empresa=empresa,
                            vigencia=vigencia,
                            rubro_ingreso=rubro,
                            valor_proyectado=valor_proyectado,
                            valor_reconocido=Decimal("0.00"),
                            valor_recaudado=Decimal("0.00"),
                            saldo_por_reconocer=valor_proyectado,
                            saldo_por_recaudar=Decimal("0.00"),
                            estado='PROYECTADO',
                            created_by=request.user
                        )
                        proyecciones_creadas += 1
                        detalles.append({
                            "rubro": rubro.codigo_completo,
                            "nombre": rubro.nombre_cuenta,
                            "accion": "CREADO",
                            "valor": str(valor_proyectado)
                        })
            
            return Response({
                "success": True,
                "mensaje": f"Sincronización completada para vigencia {vigencia_anio}",
                "proyecciones_creadas": proyecciones_creadas,
                "proyecciones_actualizadas": proyecciones_actualizadas,
                "proyecciones_existentes": proyecciones_existentes,
                "rubros_procesados": len(detalles),
                "total_proyectado": str(total_proyectado),
                "vigencia": vigencia_anio,
                "detalles": detalles
            })
        except Exception as e:
            print(f"❌ Error en sincronizar_rubros: {str(e)}")
            traceback.print_exc()
            return Response(
                {"error": f"Error interno: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=["get"])
    def totales(self, request):
        """
        Obtener totales de proyecciones por vigencia
        
        Query params:
        - vigencia: Año de vigencia (requerido)
        """
        from apps.comun.utils.empresa_context import get_vigencia_activa_o_error
        
        try:
            vigencia = get_vigencia_activa_o_error(request)
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {"error": "Usuario sin empresa asignada"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        totales = IngresoProyectado.objects.filter(
            empresa=empresa,
            vigencia__anio=vigencia
        ).aggregate(
            total_proyectado=Sum("valor_proyectado"),
            total_reconocido=Sum("valor_reconocido"),
            total_recaudado=Sum("valor_recaudado"),
            saldo_por_reconocer=Sum("saldo_por_reconocer"),
            saldo_por_recaudar=Sum("saldo_por_recaudar"),
        )
        
        return Response({
            "vigencia": vigencia,
            "total_proyectado": str(totales["total_proyectado"] or Decimal("0.00")),
            "total_reconocido": str(totales["total_reconocido"] or Decimal("0.00")),
            "total_recaudado": str(totales["total_recaudado"] or Decimal("0.00")),
            "saldo_por_reconocer": str(totales["saldo_por_reconocer"] or Decimal("0.00")),
            "saldo_por_recaudar": str(totales["saldo_por_recaudar"] or Decimal("0.00")),
        })

    @action(detail=True, methods=["post"])
    def ajustar(self, request, pk=None):
        """
        Ajustar el valor proyectado de un ingreso
        
        Body:
        - valor_proyectado: Nuevo valor proyectado (requerido)
        - observaciones: Motivo del ajuste (opcional)
        """
        proyeccion = self.get_object()
        nuevo_valor = request.data.get("valor_proyectado")
        observaciones = request.data.get("observaciones", "")
        
        if nuevo_valor is None:
            return Response(
                {"error": "Se requiere el parámetro 'valor_proyectado'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            nuevo_valor = Decimal(str(nuevo_valor))
        except:
            return Response(
                {"error": "Valor proyectado inválido"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if nuevo_valor < 0:
            return Response(
                {"error": "El valor proyectado no puede ser negativo"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Actualizar proyección
        proyeccion.valor_proyectado = nuevo_valor
        proyeccion.saldo_por_reconocer = nuevo_valor - proyeccion.valor_reconocido
        proyeccion.estado = 'AJUSTADO'
        if observaciones:
            proyeccion.observaciones = observaciones
        proyeccion.updated_by = request.user
        proyeccion.save()
        
        serializer = self.get_serializer(proyeccion)
        return Response(serializer.data)
