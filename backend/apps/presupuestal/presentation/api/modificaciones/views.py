"""
ViewSet para API de Modificaciones Presupuestales
Capa de presentación - Endpoints HTTP RESTful
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from apps.presupuestal.application.use_cases.modificaciones import (
    CrearSolicitudModificacionUseCase,
    AprobarSolicitudModificacionUseCase,
    EjecutarModificacionUseCase,
    AnularModificacionUseCase,
    ActualizarModificacionUseCase,
)
from apps.presupuestal.presentation.serializers import (
    SolicitudModificacionSerializer,
)


class ModificacionesPresupuestalesViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Modificaciones Presupuestales
    
    Endpoints:
    - GET /modificaciones/ - Listar solicitudes
    - POST /modificaciones/ - Crear nueva solicitud
    - GET /modificaciones/{id}/ - Obtener solicitud específica
    - POST /modificaciones/{id}/aprobar/ - Aprobar/rechazar solicitud
    - POST /modificaciones/{id}/ejecutar/ - Ejecutar modificación (actualizar rubros)
    - GET /modificaciones/historial/ - Historial de modificaciones
    """
    
    queryset = SolicitudModificacionPresupuestal.objects.all()
    serializer_class = SolicitudModificacionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtrar por empresa del usuario"""
        queryset = super().get_queryset()
        
        if hasattr(self.request.user, 'empresa'):
            queryset = queryset.filter(empresa=self.request.user.empresa)
        
        # Filtros por query params
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            queryset = queryset.filter(vigencia_fiscal=vigencia)
        
        tipo_modificacion = self.request.query_params.get('tipo_modificacion')
        if tipo_modificacion:
            queryset = queryset.filter(tipo_modificacion=tipo_modificacion)
        
        estado = self.request.query_params.get('estado')
        if estado:
            queryset = queryset.filter(estado=estado)
        
        return queryset.select_related(
            'empresa',
            'solicitado_por',
            'acto_administrativo'
        ).prefetch_related(
            'detalles__rubro',
            # ELIMINADO 2025-11-24: aprobaciones__aprobado_por - modelo AprobacionModificacion eliminado
            # 'aprobaciones__aprobado_por'
        ).order_by('-created_at')
    
    def update(self, request, *args, **kwargs):
        """
        Actualizar solicitud de modificación existente
        
        IMPORTANTE: Si la modificación estaba EJECUTADA, este método:
        1. Revierte los saldos anteriores de los rubros
        2. Elimina los detalles antiguos
        3. Crea los nuevos detalles
        4. Aplica los nuevos saldos
        
        Esto asegura la consistencia de datos al editar modificaciones ejecutadas.
        """
        try:
            import json
            instance = self.get_object()
            
            # Si viene FormData, parsear los campos JSON
            detalles_raw = request.data.get('detalles_data')
            if detalles_raw:
                if isinstance(detalles_raw, str):
                    try:
                        detalles = json.loads(detalles_raw)
                    except json.JSONDecodeError:
                        return Response(
                            {'error': 'detalles_data debe ser un JSON válido'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                else:
                    detalles = detalles_raw
                
                # Usar el caso de uso para actualizar (maneja reversion/aplicación de saldos)
                solicitud = ActualizarModificacionUseCase.execute(
                    solicitud_id=instance.id,
                    nuevos_detalles=detalles,
                    usuario=request.user
                )
                
                # Serializar y retornar
                serializer = self.get_serializer(solicitud)
                return Response(serializer.data)
            else:
                # Si no hay detalles, solo actualizar campos principales
                partial = kwargs.pop('partial', False)
                serializer = self.get_serializer(instance, data=request.data, partial=partial)
                serializer.is_valid(raise_exception=True)
                self.perform_update(serializer)
                return Response(serializer.data)
        
        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error al actualizar modificación: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def partial_update(self, request, *args, **kwargs):
        """Actualización parcial (PATCH)"""
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)
    
    def create(self, request, *args, **kwargs):
        """Crear nueva solicitud de modificación"""
        try:
            import json
            
            # Obtener datos
            empresa = request.user.empresa if hasattr(request.user, 'empresa') else None
            if not empresa:
                return Response(
                    {'error': 'Usuario sin empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Si viene FormData, parsear los campos JSON
            vigencia_anio = request.data.get('vigencia_fiscal')
            tipo_modificacion = request.data.get('tipo_modificacion')
            justificacion = request.data.get('justificacion')
            
            # Parsear detalles_data si es string JSON
            detalles_raw = request.data.get('detalles_data', [])
            if isinstance(detalles_raw, str):
                try:
                    detalles = json.loads(detalles_raw)
                except json.JSONDecodeError:
                    return Response(
                        {'error': 'detalles_data debe ser un JSON válido'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:
                detalles = detalles_raw
            
            # Obtener vigencia fiscal por año y empresa
            from apps.comun.models.vigencia_fiscal import VigenciaFiscal
            try:
                vigencia_fiscal = VigenciaFiscal.objects.get(
                    empresa=empresa,
                    anio=vigencia_anio
                )
            except VigenciaFiscal.DoesNotExist:
                return Response(
                    {'error': f'Vigencia fiscal {vigencia_anio} no encontrada para empresa {empresa.nombre}'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # DEBUG: Ver qué está recibiendo el backend
            print("🔍 DEBUG - request.FILES:", dict(request.FILES))
            print("🔍 DEBUG - request.data keys:", request.data.keys())
            
            # Detectar si se adjunta documento PDF
            # Si hay documento, se ejecuta inmediatamente la modificación
            documento_acto = request.FILES.get('documento_acto')
            tiene_documento = bool(documento_acto)
            
            print(f"📄 DEBUG - documento_acto: {documento_acto}")
            print(f"✅ DEBUG - tiene_documento: {tiene_documento}")
            
            # REGLA DE NEGOCIO: No se puede guardar sin PDF
            if not tiene_documento:
                return Response(
                    {'error': 'Debe adjuntar el documento PDF del acto administrativo para guardar la modificación'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Obtener datos del acto administrativo
            numero_acto = request.data.get('numero_acto')
            tipo_acto = request.data.get('tipo_acto', 'RESOLUCION')  # Default RESOLUCION
            fecha_acto = request.data.get('fecha_expedicion')  # Fecha del acto administrativo
            
            # Validar datos del acto cuando hay documento
            if tiene_documento:
                if not numero_acto:
                    return Response(
                        {'error': 'Debe especificar el número del acto administrativo'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                if not fecha_acto:
                    return Response(
                        {'error': 'Debe especificar la fecha del acto administrativo'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Ejecutar use case
            solicitud = CrearSolicitudModificacionUseCase.execute(
                empresa=empresa,
                vigencia_fiscal=vigencia_fiscal,
                tipo_modificacion=tipo_modificacion,
                justificacion=justificacion,
                detalles=detalles,
                solicitado_por=request.user,
                tiene_documento=tiene_documento,
                documento_acto=documento_acto,
                numero_acto=numero_acto,
                tipo_acto=tipo_acto,
                fecha_acto=fecha_acto
            )
            
            # Serializar y retornar
            serializer = self.get_serializer(solicitud)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error inesperado: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'], url_path='aprobar')
    def aprobar(self, request, pk=None):
        """
        Aprobar o rechazar una solicitud de modificación
        
        Body:
            - etapa_aprobacion: REVISION_TECNICA, CONCEPTO_CONTADOR, etc.
            - concepto: APROBADO, RECHAZADO, DEVUELTO
            - observaciones: Texto (obligatorio para RECHAZADO/DEVUELTO)
        """
        try:
            solicitud_id = int(pk)
            etapa_aprobacion = request.data.get('etapa_aprobacion')
            concepto = request.data.get('concepto')
            observaciones = request.data.get('observaciones', '')
            
            if not etapa_aprobacion or not concepto:
                return Response(
                    {'error': 'Se requieren etapa_aprobacion y concepto'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Ejecutar use case
            solicitud = AprobarSolicitudModificacionUseCase.execute(
                solicitud_id=solicitud_id,
                etapa_aprobacion=etapa_aprobacion,
                concepto=concepto,
                aprobado_por=request.user,
                observaciones=observaciones
            )
            
            # Serializar y retornar
            serializer = self.get_serializer(solicitud)
            return Response(serializer.data)
        
        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error inesperado: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'], url_path='ejecutar')
    def ejecutar(self, request, pk=None):
        """
        Ejecutar modificación presupuestal (actualizar saldos de rubros)
        
        Body:
            - numero_acto: Número del acto administrativo
            - tipo_acto: RESOLUCION, ACUERDO, DECRETO
            - descripcion: Descripción del acto
            - archivo_adjunto: Archivo PDF (opcional)
        """
        try:
            solicitud_id = int(pk)
            numero_acto = request.data.get('numero_acto')
            tipo_acto = request.data.get('tipo_acto')
            descripcion = request.data.get('descripcion')
            archivo_adjunto = request.FILES.get('archivo_adjunto')
            
            if not numero_acto or not tipo_acto or not descripcion:
                return Response(
                    {'error': 'Se requieren numero_acto, tipo_acto y descripcion'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Ejecutar use case
            solicitud = EjecutarModificacionUseCase.execute(
                solicitud_id=solicitud_id,
                numero_acto=numero_acto,
                tipo_acto=tipo_acto,
                descripcion=descripcion,
                generado_por=request.user,
                archivo_adjunto=archivo_adjunto
            )
            
            # Serializar y retornar
            serializer = self.get_serializer(solicitud)
            return Response(serializer.data)
        
        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error inesperado: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'], url_path='historial')
    def historial(self, request):
        """
        Obtener historial de modificaciones con todas las aprobaciones
        """
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='estadisticas')
    def estadisticas(self, request):
        """
        Obtener estadísticas generales de modificaciones para el dashboard
        """
        from django.db.models import Count, Sum, DecimalField
        from django.db.models.functions import Coalesce
        
        queryset = self.filter_queryset(self.get_queryset())
        
        # 1. Totales por Estado
        por_estado = queryset.values('estado').annotate(
            total=Count('id')
        ).order_by('estado')
        
        # 2. Totales por Tipo
        por_tipo = queryset.values('tipo_modificacion').annotate(
            total=Count('id'),
            valor_total=Coalesce(Sum('monto_total_ingresos', output_field=DecimalField()), 0, output_field=DecimalField()) + Coalesce(Sum('monto_total_gastos', output_field=DecimalField()), 0, output_field=DecimalField())
        ).order_by('tipo_modificacion')
        
        # 3. Resumen General
        total_solicitudes = queryset.count()
        total_valor_adiciones = queryset.filter(
            tipo_modificacion='ADICION'
        ).aggregate(
            total=Coalesce(Sum('monto_total_ingresos', output_field=DecimalField()), 0, output_field=DecimalField())
        )['total']
        
        total_valor_reducciones = queryset.filter(
            tipo_modificacion='REDUCCION'
        ).aggregate(
            total=Coalesce(Sum('monto_total_ingresos', output_field=DecimalField()), 0, output_field=DecimalField())
        )['total']

        return Response({
            'total_solicitudes': total_solicitudes,
            'por_estado': por_estado,
            'por_tipo': por_tipo,
            'valor_adiciones': total_valor_adiciones,
            'valor_reducciones': total_valor_reducciones
        })
    
    def destroy(self, request, pk=None):
        """
        Eliminar o anular una modificación presupuestal
        
        - ELABORACION/REVISION/APROBADO: elimina sin revertir saldos
        - EJECUTADO: revierte saldos y luego elimina
        - ANULADO/RECHAZADO: no se permite eliminar
        """
        try:
            solicitud_id = int(pk)
            
            # Obtener la solicitud para verificar estado
            solicitud = self.get_object()
            estado_anterior = solicitud.estado
            
            # Ejecutar use case de anulación/eliminación
            AnularModificacionUseCase.execute(
                solicitud_id=solicitud_id,
                anulado_por=request.user
            )
            
            # Mensaje según el estado
            if estado_anterior == 'EJECUTADO':
                mensaje = f'Modificación {solicitud_id} anulada correctamente. Los saldos de los rubros han sido revertidos.'
            else:
                mensaje = f'Modificación {solicitud_id} eliminada correctamente.'
            
            return Response(
                {'message': mensaje},
                status=status.HTTP_200_OK
            )
        
        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error inesperado al eliminar modificación: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
