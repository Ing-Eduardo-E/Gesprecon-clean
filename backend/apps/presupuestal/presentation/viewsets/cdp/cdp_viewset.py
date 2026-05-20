"""
ViewSet para CDP (Certificado de Disponibilidad Presupuestal)
"""
import csv
import io
from datetime import datetime, timedelta, date
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from apps.comun.permissions import HasPermiso
from django.db.models import Sum, Count, Q
from django.db import transaction
from django.http import HttpResponse
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation
from apps.comun.utils.money import m2
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment

from apps.presupuestal.models import (
    CertificadoDisponibilidadPresupuestal,
    CDPDetalle,
    RubroPresupuestal,
)
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP
from apps.presupuestal.domain.services.saldo_presupuestal_service import SaldoPresupuestalService
from apps.presupuestal.application.use_cases.cdp import CDPEstadisticasService
from apps.presupuestal.presentation.serializers.cdp import (
    CDPSerializer,
    CrearCDPSerializer,
    ActualizarCDPSerializer,
    AnularCDPSerializer,
    CambiarEstadoCDPSerializer,
)


class CDPViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar CDPs (Certificados de Disponibilidad Presupuestal)
    
    Endpoints:
    - GET /api/presupuestal/disponibilidades/ - Listar CDPs
    - GET /api/presupuestal/disponibilidades/{id}/ - Detalle de CDP
    - POST /api/presupuestal/disponibilidades/ - Crear CDP
    - PATCH /api/presupuestal/disponibilidades/{id}/ - Actualizar CDP
    - POST /api/presupuestal/disponibilidades/{id}/anular/ - Anular CDP
    - POST /api/presupuestal/disponibilidades/{id}/cambiar-estado/ - Cambiar estado
    - POST /api/presupuestal/disponibilidades/{id}/duplicar/ - Duplicar CDP
    - POST /api/presupuestal/disponibilidades/{id}/certificar/ - Certificar CDP
    - GET /api/presupuestal/disponibilidades/estadisticas/ - Estadísticas
    """
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
        elif self.action in ['create']:
            return [IsAuthenticated(), HasPermiso('presupuesto.crear')]
        elif self.action in ['update', 'partial_update', 'anular', 'cambiar_estado', 'certificar', 'duplicar']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        elif self.action in ['destroy']:
            return [IsAuthenticated(), HasPermiso('presupuesto.aprobar')]
        return [IsAuthenticated()]

    queryset = CertificadoDisponibilidadPresupuestal.objects.select_related(
        'empresa',
        'elaborado_por',
        'responsable_presupuesto',
    ).prefetch_related(
        'detalles',
        'detalles__rubro_presupuestal',
    ).all()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CrearCDPSerializer
        elif self.action in ['update', 'partial_update']:
            return ActualizarCDPSerializer
        elif self.action == 'anular':
            return AnularCDPSerializer
        elif self.action == 'cambiar_estado':
            return CambiarEstadoCDPSerializer
        return CDPSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por empresa del usuario
        empresa = getattr(self.request.user, 'empresa', None)
        if empresa:
            queryset = queryset.filter(empresa=empresa)
        
        # Filtros opcionales
        vigencia = self.request.query_params.get('vigencia')
        estado = self.request.query_params.get('estado')
        numero_cdp = self.request.query_params.get('numero_cdp')
        activo = self.request.query_params.get('activo')
        fecha_desde = self.request.query_params.get('fecha_desde')
        fecha_hasta = self.request.query_params.get('fecha_hasta')
        rubro_codigo = self.request.query_params.get('rubro_codigo')
        search = self.request.query_params.get('search')  # Búsqueda general
        
        if vigencia:
            queryset = queryset.filter(vigencia_fiscal=vigencia)
        if estado:
            queryset = queryset.filter(estado=estado)
        if numero_cdp:
            queryset = queryset.filter(numero_cdp__icontains=numero_cdp)
        if activo is not None:
            activo_bool = activo.lower() in ['true', '1', 'yes']
            queryset = queryset.filter(activo=activo_bool)
        if fecha_desde:
            queryset = queryset.filter(fecha_elaboracion__gte=fecha_desde)
        if fecha_hasta:
            queryset = queryset.filter(fecha_elaboracion__lte=fecha_hasta)
        if rubro_codigo:
            queryset = queryset.filter(
                detalles__rubro_presupuestal__codigo_completo__icontains=rubro_codigo
            ).distinct()
        
        # Búsqueda general: busca en número CDP, objeto del gasto, código rubro y elaborado por
        if search:
            search = search.strip()
            # Primero intentar búsqueda exacta por número de CDP
            queryset_exacto = queryset.filter(numero_cdp__iexact=search)
            if queryset_exacto.exists():
                # Si encuentra coincidencia exacta, devolver solo ese resultado
                return queryset_exacto.order_by('-created_at')
            
            # Si no hay coincidencia exacta, buscar en múltiples campos
            # Nota: El modelo Usuario usa 'email' en lugar de 'username'
            queryset = queryset.filter(
                Q(numero_cdp__icontains=search) |
                Q(objeto_gasto__icontains=search) |
                Q(detalles__rubro_presupuestal__codigo_completo__icontains=search) |
                Q(detalles__rubro_presupuestal__nombre_cuenta__icontains=search) |
                Q(elaborado_por__first_name__icontains=search) |
                Q(elaborado_por__last_name__icontains=search) |
                Q(elaborado_por__email__icontains=search)
            ).distinct()
        
        return queryset.order_by('-created_at')
    
    def create(self, request, *args, **kwargs):
        """Crear un nuevo CDP"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cdp = serializer.save()
        
        # Retornar con el serializer de lectura
        output_serializer = CDPSerializer(cdp)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)
    
    def update(self, request, *args, **kwargs):
        """Actualizar un CDP existente"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        if not instance.puede_editarse:
            return Response(
                {'error': 'Este CDP no puede ser editado. Solo se pueden editar CDPs en estado ELABORADO.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        cdp = serializer.save()
        
        output_serializer = CDPSerializer(cdp)
        return Response(output_serializer.data)
    
    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """
        Anular un CDP
        
        Body:
        - motivo_anulacion: Motivo de la anulación (mínimo 10 caracteres)
        """
        cdp = self.get_object()
        serializer = AnularCDPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            cdp.anular(
                usuario=request.user,
                motivo=serializer.validated_data['motivo_anulacion']
            )
            output_serializer = CDPSerializer(cdp)
            return Response(output_serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'], url_path='cambiar-estado')
    def cambiar_estado(self, request, pk=None):
        """
        Cambiar estado del CDP
        
        Body:
        - estado: Nuevo estado (CERTIFICADO, ANULADO)
        - observaciones: Observaciones opcionales
        - motivo_anulacion: Requerido si estado es ANULADO
        """
        cdp = self.get_object()
        serializer = CambiarEstadoCDPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        nuevo_estado = serializer.validated_data['estado']
        
        try:
            if nuevo_estado == 'CERTIFICADO':
                cdp.certificar(usuario=request.user)
            elif nuevo_estado == 'ANULADO':
                cdp.anular(
                    usuario=request.user,
                    motivo=serializer.validated_data.get('motivo_anulacion', '')
                )
            
            output_serializer = CDPSerializer(cdp)
            return Response(output_serializer.data)
        except ValidationError as e:
            # Manejar errores de validación de Django con mensajes específicos
            error_message = str(e.message) if hasattr(e, 'message') else str(e)
            return Response(
                {'error': error_message},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def certificar(self, request, pk=None):
        """
        Certificar un CDP (cambiar de ELABORADO a CERTIFICADO)
        Afecta los saldos de los rubros
        """
        cdp = self.get_object()
        
        try:
            cdp.certificar(usuario=request.user)
            output_serializer = CDPSerializer(cdp)
            return Response(output_serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def duplicar(self, request, pk=None):
        """
        Duplicar un CDP existente
        Crea un nuevo CDP con los mismos datos pero en estado ELABORADO
        """
        cdp_original = self.get_object()
        
        try:
            with transaction.atomic():
                # Crear nuevo CDP
                nuevo_cdp = CertificadoDisponibilidadPresupuestal.objects.create(
                    empresa=cdp_original.empresa,
                    vigencia_fiscal=cdp_original.vigencia_fiscal,
                    valor_total=cdp_original.valor_total,
                    estado=EstadoCDP.ELABORADO,
                    tipo_operacion=cdp_original.tipo_operacion,
                    objeto_gasto=f"[COPIA] {cdp_original.objeto_gasto}",
                    dependencia_solicitante=cdp_original.dependencia_solicitante,
                    situacion_fondos=cdp_original.situacion_fondos,
                    requiere_vigencias_futuras=cdp_original.requiere_vigencias_futuras,
                    codigo_bpin=cdp_original.codigo_bpin,
                    nombre_bpin=cdp_original.nombre_bpin,
                    dias_vigencia_cdp=cdp_original.dias_vigencia_cdp,
                    observaciones=f"Duplicado de {cdp_original.numero_cdp}",
                    elaborado_por=request.user,
                    created_by=request.user,
                )
                
                # Duplicar detalles
                for detalle in cdp_original.detalles.all():
                    CDPDetalle.objects.create(
                        cdp=nuevo_cdp,
                        rubro_presupuestal=detalle.rubro_presupuestal,
                        valor=detalle.valor,
                        porcentaje=detalle.porcentaje,
                        descripcion=detalle.descripcion,
                        fuente_financiacion=detalle.fuente_financiacion,
                        centro_costos=detalle.centro_costos,
                    )
            
            output_serializer = CDPSerializer(nuevo_cdp)
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['get'], url_path='proximo-numero')
    def proximo_numero(self, request):
        """
        Obtener el próximo número de CDP disponible para la empresa
        
        Query params:
        - vigencia: Año de vigencia (opcional, usa vigencia activa de empresa)
        
        Response:
        - numero_cdp: Próximo número de CDP formato "CDP-VIGENCIA-SECUENCIA"
        - secuencia: Número de secuencia
        - empresa: Nombre de la empresa
        - vigencia: Año de vigencia fiscal
        """
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Determinar vigencia
        vigencia = request.query_params.get('vigencia')
        if not vigencia and empresa.vigencia_actual:
            vigencia = empresa.vigencia_actual.anio
        
        if not vigencia:
            return Response(
                {'error': 'Se requiere vigencia fiscal (empresa sin vigencia activa)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener el último CDP para esta empresa y vigencia
        ultimo_cdp = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia
        ).order_by('-id').first()
        
        # Calcular próxima secuencia
        proxima_secuencia = 1
        if ultimo_cdp and ultimo_cdp.numero_cdp:
            try:
                # Extraer secuencia del número de CDP: CDP-YYYY-NNNN
                partes = ultimo_cdp.numero_cdp.split('-')
                if len(partes) >= 3:
                    proxima_secuencia = int(partes[-1]) + 1
            except (ValueError, IndexError):
                proxima_secuencia = 1
        
        # Generar número de CDP
        numero_cdp = f"CDP-{vigencia}-{str(proxima_secuencia).zfill(4)}"
        
        return Response({
            'numero_cdp': numero_cdp,
            'secuencia': proxima_secuencia,
            'empresa': empresa.nombre,
            'vigencia': int(vigencia)
        })
    
    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        Obtener estadísticas de CDPs usando servicio exclusivo
        
        Query params:
        - vigencia: Año de vigencia (opcional, usa vigencia activa de empresa)
        
        Returns:
            Estadísticas completas con valores totalizados por estado
        """
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        vigencia = request.query_params.get('vigencia')
        if not vigencia and empresa.vigencia_actual:
            vigencia = empresa.vigencia_actual.anio
        
        if not vigencia:
            return Response(
                {'error': 'Se requiere vigencia fiscal'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
        except (ValueError, TypeError):
            return Response(
                {'error': 'Vigencia debe ser un año válido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Usar el servicio exclusivo de estadísticas
        estadisticas = CDPEstadisticasService.calcular_estadisticas_por_vigencia(
            empresa=empresa,
            vigencia=vigencia
        )
        
        # Agregar estadísticas por tipo de operación
        estadisticas_tipo = CDPEstadisticasService.calcular_estadisticas_por_tipo_operacion(
            empresa=empresa,
            vigencia=vigencia
        )
        estadisticas['por_tipo_operacion'] = estadisticas_tipo['por_tipo_operacion']
        
        return Response(estadisticas)

    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """
        Dashboard de CDPs para el módulo presupuestal.
        
        Devuelve resumen, alertas y métricas en el formato esperado
        por el componente PresupuestalDashboardPage del frontend.
        
        GET /api/presupuestal/disponibilidades/dashboard/
        """
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Determinar vigencia
        vigencia = request.query_params.get('vigencia')
        if not vigencia and empresa.vigencia_actual:
            vigencia = empresa.vigencia_actual.anio
        if not vigencia:
            from apps.comun.utils.empresa_context import get_vigencia_activa
            vigencia = get_vigencia_activa(request)
        if not vigencia:
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
            vigencia = vig.anio if vig else None
        if not vigencia:
            return Response(
                {'error': 'No hay vigencias fiscales configuradas'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
        except (ValueError, TypeError):
            return Response(
                {'error': 'Vigencia debe ser un año válido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # CDPs de la vigencia
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia
        )
        
        # CDPs vigentes (ELABORADO + CERTIFICADO, no anulados ni expirados)
        cdps_vigentes = cdps.filter(
            Q(estado=EstadoCDP.ELABORADO) | Q(estado=EstadoCDP.CERTIFICADO)
        )
        
        cdps_vigentes_count = cdps_vigentes.count()
        valor_cdps_vigentes = float(
            cdps_vigentes.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
        )
        
        # Presupuesto total de gastos (para porcentaje de ejecución)
        from apps.presupuestal.models import RubroPresupuestal as RubroModel
        presupuesto_total = float(
            RubroModel.objects.filter(
                empresa=empresa,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',
                tipo='C',
                activo=True
            ).aggregate(total=Sum('presupuesto_inicial'))['total'] or Decimal('0.00')
        )
        
        ejecutado_total = float(
            RubroModel.objects.filter(
                empresa=empresa,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',
                tipo='C',
                activo=True
            ).aggregate(total=Sum('ejecutado'))['total'] or Decimal('0.00')
        )
        
        porcentaje_ejecucion = round(
            (ejecutado_total / presupuesto_total * 100) if presupuesto_total > 0 else 0, 2
        )
        
        # Alertas: CDPs por vencer (próximos 30 días)
        from django.utils import timezone as tz
        hoy = tz.now().date()
        fecha_limite = hoy + timedelta(days=30)
        
        cdps_por_vencer_qs = cdps_vigentes.filter(
            fecha_vencimiento__isnull=False,
            fecha_vencimiento__lte=fecha_limite,
            fecha_vencimiento__gte=hoy
        ).order_by('fecha_vencimiento')
        
        cdps_por_vencer = []
        for cdp in cdps_por_vencer_qs[:10]:
            dias = (cdp.fecha_vencimiento - hoy).days
            # Obtener rubro del primer detalle
            primer_detalle = cdp.detalles.first()
            rubro_nombre = ''
            if primer_detalle and primer_detalle.rubro_presupuestal:
                rubro_nombre = primer_detalle.rubro_presupuestal.nombre_cuenta or ''
            
            cdps_por_vencer.append({
                'numero_cdp': cdp.numero_cdp,
                'valor': m2(cdp.valor_total),
                'fecha_vencimiento': str(cdp.fecha_vencimiento),
                'dias_restantes': dias,
                'rubro': rubro_nombre,
            })
        
        return Response({
            'resumen': {
                'presupuesto_total': presupuesto_total,
                'ejecutado_total': ejecutado_total,
                'porcentaje_ejecucion': porcentaje_ejecucion,
                'cdps_vigentes': cdps_vigentes_count,
                'valor_cdps_vigentes': valor_cdps_vigentes,
                'total_cdps_año': cdps.count(),
            },
            'alertas': {
                'cdps_por_vencer': cdps_por_vencer,
            },
            'empresa': empresa.nombre,
            'vigencia_fiscal': vigencia,
            'fecha_consulta': hoy.isoformat(),
        })
    
    @action(detail=False, methods=['get'], url_path='verificar-disponibilidad')
    def verificar_disponibilidad(self, request):
        """
        Verificar disponibilidad de un rubro antes de crear CDP
        
        Usa el servicio SaldoPresupuestalService que considera:
        - Presupuesto inicial
        - Adiciones y reducciones aprobadas
        - Traslados (créditos y contracréditos)
        - Ejecución actual
        
        Query params:
        - rubro_id: ID del rubro a verificar
        - valor: Valor a solicitar
        """
        rubro_id = request.query_params.get('rubro_id')
        valor = request.query_params.get('valor')
        
        if not rubro_id:
            return Response(
                {'error': 'Se requiere rubro_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            rubro = RubroPresupuestal.objects.get(pk=rubro_id)
        except RubroPresupuestal.DoesNotExist:
            return Response(
                {'error': f'Rubro con ID {rubro_id} no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        valor_decimal = Decimal(valor) if valor else Decimal('0.00')
        
        # Usar el servicio de saldo presupuestal que calcula correctamente
        hay_disponibilidad, saldo_disponible, mensaje = SaldoPresupuestalService.verificar_disponibilidad(
            rubro_id=rubro.id,
            monto_requerido=valor_decimal,
            vigencia=rubro.vigencia,
            empresa_id=rubro.empresa_id
        )
        
        diferencia = saldo_disponible - valor_decimal
        
        # CDPs expedidos para este rubro
        cdps_expedidos = CDPDetalle.objects.filter(
            rubro_presupuestal=rubro,
            cdp__estado__in=[EstadoCDP.ELABORADO, EstadoCDP.CERTIFICADO],
            cdp__activo=True
        ).select_related('cdp')
        
        cdps_list = [{
            'numero_cdp': d.cdp.numero_cdp,
            'valor': str(d.valor),
            'fecha_expedicion': d.cdp.fecha_expedicion.isoformat() if d.cdp.fecha_expedicion else None,
            'elaborado_por': d.cdp.elaborado_por.get_full_name() if d.cdp.elaborado_por else '',
        } for d in cdps_expedidos]
        
        return Response({
            'rubro': {
                'id': rubro.id,
                'codigo_completo': rubro.codigo_completo,
                'nombre': rubro.nombre_cuenta,
                'presupuesto_inicial': str(rubro.presupuesto_inicial or Decimal('0.00')),
                'presupuesto_actual': str(rubro.presupuesto_actual),
                'ejecutado': str(rubro.ejecutado),
                'disponible': str(saldo_disponible),
            },
            'verificacion': {
                'valor_solicitado': str(valor_decimal),
                'saldo_disponible': str(saldo_disponible),
                'disponible': hay_disponibilidad,
                'diferencia': str(diferencia),
                'mensaje': mensaje
            },
            'cdps_expedidos': {
                'cantidad': len(cdps_list),
                'valor_total': str(sum(Decimal(c['valor']) for c in cdps_list)),
                'listado': cdps_list,
            }
        })
    
    @action(detail=False, methods=['post'], url_path='verificar')
    def verificar(self, request):
        """
        Verificar disponibilidad de un rubro antes de crear CDP (método POST)
        
        Usa el servicio SaldoPresupuestalService que considera:
        - Presupuesto inicial
        - Adiciones y reducciones aprobadas
        - Traslados (créditos y contracréditos)
        - Ejecución actual
        
        Body params:
        - rubro_id: ID del rubro a verificar
        - valor_solicitado: Valor a solicitar
        """
        rubro_id = request.data.get('rubro_id')
        valor_solicitado = request.data.get('valor_solicitado')
        
        if not rubro_id:
            return Response(
                {'error': 'Se requiere rubro_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            rubro = RubroPresupuestal.objects.get(pk=rubro_id)
        except RubroPresupuestal.DoesNotExist:
            return Response(
                {'error': f'Rubro con ID {rubro_id} no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        valor_decimal = Decimal(str(valor_solicitado)) if valor_solicitado else Decimal('0.00')
        
        # Usar el servicio de saldo presupuestal que calcula correctamente
        # considerando todas las modificaciones aprobadas
        hay_disponibilidad, saldo_disponible, mensaje = SaldoPresupuestalService.verificar_disponibilidad(
            rubro_id=rubro.id,
            monto_requerido=valor_decimal,
            vigencia=rubro.vigencia,
            empresa_id=rubro.empresa_id
        )
        
        diferencia = saldo_disponible - valor_decimal
        
        return Response({
            'verificacion': {
                'valor_solicitado': m2(valor_decimal),
                'saldo_disponible': m2(saldo_disponible),
                'diferencia': m2(diferencia),
                'disponible': hay_disponibilidad,
                'mensaje': mensaje
            },
            'rubro': {
                'id': rubro.id,
                'codigo_completo': rubro.codigo_completo,
                'nombre_cuenta': rubro.nombre_cuenta,
                'presupuesto_inicial': m2(rubro.presupuesto_inicial or Decimal('0.00')),
                'presupuesto_actual': m2(rubro.presupuesto_actual),
                'ejecutado': m2(rubro.ejecutado),
                'disponible': m2(saldo_disponible),
            }
        })
    
    @action(detail=False, methods=['post'], url_path='importar-csv', parser_classes=[MultiPartParser, FormParser])
    def importar_csv(self, request):
        """
        Importar CDPs desde archivo CSV o Excel
        
        El archivo debe tener las siguientes columnas:
        - objeto_gasto (requerido)
        - valor_total (requerido)
        - codigo_rubro (requerido)
        - tipo_operacion (opcional, default: C12)
        - dependencia_solicitante (opcional)
        - fuente_financiacion (opcional, default: FF1)
        - observaciones (opcional)
        """
        from openpyxl import load_workbook
        import traceback
        
        print(f"[IMPORTAR CDP] Inicio de importación")
        print(f"[IMPORTAR CDP] FILES: {request.FILES}")
        print(f"[IMPORTAR CDP] Usuario: {request.user}")
        
        empresa = getattr(request.user, 'empresa', None)
        print(f"[IMPORTAR CDP] Empresa: {empresa}")
        
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        vigencia_actual = empresa.vigencia_actual
        print(f"[IMPORTAR CDP] Vigencia actual: {vigencia_actual}")
        if not vigencia_actual:
            return Response(
                {'error': 'La empresa no tiene vigencia fiscal activa'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        archivo = request.FILES.get('archivo')
        if not archivo:
            return Response(
                {'error': 'Se requiere un archivo CSV o Excel'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validar extensión
        nombre_archivo = archivo.name.lower()
        es_csv = nombre_archivo.endswith('.csv')
        es_excel = nombre_archivo.endswith('.xlsx') or nombre_archivo.endswith('.xls')
        
        if not es_csv and not es_excel:
            return Response(
                {'error': 'El archivo debe ser formato CSV (.csv) o Excel (.xlsx)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            rows = []
            
            # Mapeo de encabezados amigables a nombres de campo (igual que proyecto inicial)
            MAPEO_ENCABEZADOS = {
                # Sin tildes
                'Objeto del Gasto': 'objeto_gasto',
                'Valor Total': 'valor_total',
                'Codigo Rubro': 'codigo_rubro',
                'Fecha Expedicion': 'fecha_expedicion',
                'Observaciones': 'observaciones',
                'Tipo Operacion': 'tipo_operacion',
                'Dependencia': 'dependencia_solicitante',
                'Situacion Fondos': 'situacion_fondos',
                'Dias Vigencia': 'dias_vigencia_cdp',
                'Codigo BPIN': 'codigo_bpin',
                'Nombre Proyecto BPIN': 'nombre_bpin',
                'Numero CDP': 'grupo_cdp',
                'Fuente Financiacion': 'fuente_financiacion',
                'Centro Costos': 'centro_costos',
                # CON tildes (del template)
                'Código Rubro': 'codigo_rubro',
                'Fecha Expedición': 'fecha_expedicion',
                'Tipo Operación': 'tipo_operacion',
                'Situación Fondos': 'situacion_fondos',
                'Días Vigencia': 'dias_vigencia_cdp',
                'Código BPIN': 'codigo_bpin',
                'Fuente Financiación': 'fuente_financiacion',
                # Variantes adicionales
                'Grupo CDP': 'grupo_cdp',
                'grupo_cdp': 'grupo_cdp',
                'objeto_gasto': 'objeto_gasto',
                'valor_total': 'valor_total',
                'codigo_rubro': 'codigo_rubro',
                'fecha_expedicion': 'fecha_expedicion',
                'tipo_operacion': 'tipo_operacion',
                'dependencia_solicitante': 'dependencia_solicitante',
                'situacion_fondos': 'situacion_fondos',
                'dias_vigencia_cdp': 'dias_vigencia_cdp',
                'codigo_bpin': 'codigo_bpin',
                'nombre_bpin': 'nombre_bpin',
                'fuente_financiacion': 'fuente_financiacion',
                'centro_costos': 'centro_costos',
            }
            
            if es_excel:
                # Leer archivo Excel (igual que proyecto inicial)
                wb = load_workbook(archivo, data_only=True)
                ws = wb.active
                
                # Obtener encabezados de la fila 1
                encabezados = []
                for cell in ws[1]:
                    if cell.value:
                        # Limpiar el encabezado (remover * y espacios extra)
                        encabezado_excel = str(cell.value).replace('*', '').strip()
                        
                        # Mapear a nombre de campo interno
                        nombre_campo = MAPEO_ENCABEZADOS.get(
                            encabezado_excel, 
                            encabezado_excel.lower().replace(' ', '_')
                        )
                        encabezados.append(nombre_campo)
                    else:
                        encabezados.append('')
                
                print(f"[IMPORTAR CDP] Encabezados Excel: {encabezados}")
                
                if not any(encabezados):
                    return Response(
                        {'error': 'No se encontraron encabezados en el archivo Excel'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Leer datos desde la fila 2 (el usuario puede haber borrado las notas)
                # Filtramos filas que parecen ser notas/ejemplos por su contenido
                for row in ws.iter_rows(min_row=2, values_only=True):
                    # Verificar si la fila tiene datos
                    if any(cell is not None and str(cell).strip() for cell in row):
                        fila_dict = {}
                        for idx, valor in enumerate(row):
                            if idx < len(encabezados) and encabezados[idx]:
                                # Convertir datetime de Excel a date SIN conversión de timezone
                                if isinstance(valor, datetime):
                                    # Extraer año/mes/día directamente sin conversión de zona horaria
                                    fila_dict[encabezados[idx]] = date(valor.year, valor.month, valor.day)
                                elif isinstance(valor, date):
                                    # Ya es date puro, usar directamente
                                    fila_dict[encabezados[idx]] = valor
                                else:
                                    fila_dict[encabezados[idx]] = str(valor).strip() if valor is not None else ''
                        
                        # Solo agregar si tiene datos significativos
                        if fila_dict.get('objeto_gasto') or fila_dict.get('valor_total') or fila_dict.get('codigo_rubro'):
                            rows.append(fila_dict)
                
                print(f"[IMPORTAR CDP] Filas Excel leídas desde fila 2: {len(rows)}")
                if rows:
                    print(f"[IMPORTAR CDP] Primera fila: {rows[0]}")
            else:
                # Leer archivo CSV - intentar múltiples encodings
                archivo_bytes = archivo.read()
                contenido = None
                encoding_usado = None
                
                # Intentar diferentes encodings en orden de probabilidad
                encodings = ['utf-8-sig', 'utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
                for encoding in encodings:
                    try:
                        contenido = archivo_bytes.decode(encoding)
                        encoding_usado = encoding
                        print(f"[IMPORTAR CDP] Encoding detectado: {encoding}")
                        break
                    except UnicodeDecodeError:
                        continue
                
                if contenido is None:
                    return Response(
                        {'error': 'No se pudo decodificar el archivo. Intente guardarlo con codificación UTF-8.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                print(f"[IMPORTAR CDP] Contenido CSV (primeros 500 chars): {contenido[:500]}")
                
                # Detectar automáticamente el delimitador (puede ser ; o ,)
                primera_linea = contenido.split('\n')[0] if '\n' in contenido else contenido
                delimitador = ';' if ';' in primera_linea else ','
                print(f"[IMPORTAR CDP] Delimitador detectado: '{delimitador}'")
                
                reader = csv.DictReader(io.StringIO(contenido), delimiter=delimitador)
                
                # Mostrar encabezados detectados
                print(f"[IMPORTAR CDP] Encabezados CSV originales: {reader.fieldnames}")
                
                for row in reader:
                    # Normalizar encabezados CSV usando el mismo mapeo
                    normalized_row = {}
                    for key, value in row.items():
                        if key:
                            # Limpiar encabezado
                            encabezado_limpio = key.replace('*', '').strip()
                            # Mapear a nombre de campo interno
                            nombre_campo = MAPEO_ENCABEZADOS.get(
                                encabezado_limpio, 
                                encabezado_limpio.lower().replace(' ', '_')
                            )
                            normalized_row[nombre_campo] = value.strip() if value else ''
                    
                    # Solo agregar si tiene datos significativos
                    if normalized_row.get('objeto_gasto') or normalized_row.get('valor_total') or normalized_row.get('codigo_rubro'):
                        rows.append(normalized_row)
                
                print(f"[IMPORTAR CDP] Filas CSV procesadas: {len(rows)}")
                if rows:
                    print(f"[IMPORTAR CDP] Primera fila: {rows[0]}")
            
            # ========================================
            # AGRUPAR FILAS POR grupo_cdp
            # ========================================
            # Las filas con el mismo grupo_cdp forman un solo CDP con múltiples rubros
            grupos = {}
            grupo_counter = 0
            
            for idx, row in enumerate(rows):
                grupo = row.get('grupo_cdp', '').strip()
                
                # Si no tiene grupo o está vacío, asignar uno único
                if not grupo:
                    grupo_counter += 1
                    grupo = f'_auto_{grupo_counter}'
                
                if grupo not in grupos:
                    grupos[grupo] = []
                grupos[grupo].append((idx + 2, row))  # idx + 2 porque fila 1 es header
            
            print(f"[IMPORTAR CDP] Total grupos de CDPs a crear: {len(grupos)}")
            
            cdps_creados = []
            errores = []
            
            # Función helper para parsear fechas
            def parsear_fecha(valor_fecha):
                """
                Parsea fecha desde string o objeto datetime/date
                IMPORTANTE: Maneja correctamente datetime de Excel sin conversión de timezone
                """
                if valor_fecha is None:
                    return None
                
                # Si es datetime, extraer solo año/mes/día SIN conversión de timezone
                if isinstance(valor_fecha, datetime):
                    # Usar replace para crear un date sin conversión de zona horaria
                    return date(valor_fecha.year, valor_fecha.month, valor_fecha.day)
                
                # Si ya es un objeto date puro, devolverlo directamente
                if isinstance(valor_fecha, date):
                    return valor_fecha
                
                # Si es string, intentar parsear
                if isinstance(valor_fecha, str):
                    fecha_str = valor_fecha.strip()
                    if not fecha_str or fecha_str == 'None':
                        return None
                    formatos = ['%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d', '%d-%m-%y', '%d/%m/%y']
                    for fmt in formatos:
                        try:
                            return datetime.strptime(fecha_str, fmt).date()
                        except ValueError:
                            continue
                
                return None
            
            # ========================================
            # FASE 1: VALIDAR TODOS LOS REGISTROS PRIMERO (sin crear nada)
            # ========================================
            datos_validados = []
            
            for grupo_id, filas_grupo in grupos.items():
                try:
                    # La primera fila del grupo tiene la info principal del CDP
                    primera_fila_num, primera_fila = filas_grupo[0]
                    
                    # Helper para obtener valor string
                    def get_str(key, default=''):
                        val = primera_fila.get(key, default)
                        if val is None:
                            return default
                        if isinstance(val, str):
                            return val.strip()
                        return str(val)
                    
                    # Obtener datos del CDP de la primera fila
                    objeto_gasto = get_str('objeto_gasto')
                    tipo_operacion = get_str('tipo_operacion', 'C12') or 'C12'
                    dependencia = get_str('dependencia_solicitante') or get_str('dependencia')
                    observaciones = get_str('observaciones')
                    
                    # Nuevos campos - fecha puede ser objeto datetime o string
                    fecha_expedicion_valor = primera_fila.get('fecha_expedicion')
                    situacion_fondos = get_str('situacion_fondos', 'APROPIACION') or 'APROPIACION'
                    dias_vigencia_str = get_str('dias_vigencia_cdp', '30') or '30'
                    codigo_bpin = get_str('codigo_bpin')
                    nombre_bpin = get_str('nombre_bpin')
                    
                    # Validar objeto_gasto
                    if not objeto_gasto:
                        errores.append(f'Grupo {grupo_id} (fila {primera_fila_num}): objeto_gasto es requerido en la primera fila del grupo')
                        continue
                    
                    # Validar y parsear fecha_expedicion
                    fecha_expedicion = parsear_fecha(fecha_expedicion_valor)
                    
                    if not fecha_expedicion:
                        errores.append(f'Grupo {grupo_id} (fila {primera_fila_num}): fecha_expedicion es requerida (formato DD-MM-AAAA)')
                        continue
                    
                    # Parsear días de vigencia
                    try:
                        dias_vigencia = int(dias_vigencia_str)
                    except ValueError:
                        dias_vigencia = 30
                    
                    # Calcular fecha de vencimiento
                    fecha_vencimiento = fecha_expedicion + timedelta(days=dias_vigencia)
                    
                    # Validar y preparar todos los detalles/rubros
                    detalles_validos = []
                    valor_total_cdp = Decimal('0')
                    grupo_tiene_errores = False
                    
                    for fila_num, row in filas_grupo:
                        # Helper para obtener valores de cualquier tipo como string
                        def get_row_str(key, default=''):
                            val = row.get(key, default)
                            if val is None:
                                return default
                            if isinstance(val, str):
                                return val.strip()
                            return str(val)
                        
                        # Obtener valor - puede ser número o string
                        valor_raw = row.get('valor_total')
                        if isinstance(valor_raw, (int, float, Decimal)):
                            valor_str = str(valor_raw)
                        elif isinstance(valor_raw, str):
                            valor_str = valor_raw.strip().replace(',', '.').replace(' ', '')
                        else:
                            valor_str = ''
                        
                        codigo_rubro = get_row_str('codigo_rubro')
                        fuente_fin = get_row_str('fuente_financiacion', 'FF1') or 'FF1'
                        centro_costos = get_row_str('centro_costos', 'GENERAL') or 'GENERAL'
                        
                        # Validar campos requeridos del detalle
                        if not valor_str:
                            errores.append(f'Fila {fila_num}: valor_total es requerido')
                            grupo_tiene_errores = True
                            continue
                        if not codigo_rubro:
                            errores.append(f'Fila {fila_num}: codigo_rubro es requerido')
                            grupo_tiene_errores = True
                            continue
                        
                        # Convertir valor y REDONDEAR a 2 decimales para evitar el error de la fila 229
                        try:
                            valor = Decimal(valor_str).quantize(Decimal('0.01'), rounding='ROUND_HALF_UP')
                        except InvalidOperation:
                            errores.append(f'Fila {fila_num}: valor_total inválido: {valor_str}')
                            grupo_tiene_errores = True
                            continue
                        
                        if valor <= 0:
                            errores.append(f'Fila {fila_num}: valor_total debe ser mayor a cero')
                            grupo_tiene_errores = True
                            continue
                        
                        # Buscar rubro
                        try:
                            rubro = RubroPresupuestal.objects.get(
                                empresa=empresa,
                                codigo_completo=codigo_rubro,
                                vigencia=vigencia_actual.anio
                            )
                        except RubroPresupuestal.DoesNotExist:
                            errores.append(f'Fila {fila_num}: Rubro {codigo_rubro} no encontrado para vigencia {vigencia_actual.anio}')
                            grupo_tiene_errores = True
                            continue
                        
                        # Validar disponibilidad
                        if rubro.disponible < valor:
                            errores.append(
                                f'Fila {fila_num}: Saldo insuficiente en rubro {codigo_rubro}. '
                                f'Disponible: {rubro.disponible}, Solicitado: {valor}'
                            )
                            grupo_tiene_errores = True
                            continue
                        
                        valor_total_cdp += valor
                        detalles_validos.append({
                            'rubro': rubro,
                            'valor': valor,
                            'fuente_financiacion': fuente_fin,
                            'centro_costos': centro_costos,
                            'fila_num': fila_num
                        })
                    
                    # Si hay errores en el grupo, no agregar a datos_validados
                    if grupo_tiene_errores or not detalles_validos:
                        if not detalles_validos and not grupo_tiene_errores:
                            errores.append(f'Grupo {grupo_id}: No hay rubros válidos para crear el CDP')
                        continue
                    
                    # Guardar datos validados para fase 2
                    datos_validados.append({
                        'grupo_id': grupo_id,
                        'valor_total_cdp': valor_total_cdp,
                        'tipo_operacion': tipo_operacion,
                        'objeto_gasto': objeto_gasto,
                        'dependencia': dependencia,
                        'observaciones': observaciones,
                        'fecha_expedicion': fecha_expedicion,
                        'fecha_vencimiento': fecha_vencimiento,
                        'dias_vigencia': dias_vigencia,
                        'situacion_fondos': situacion_fondos,
                        'codigo_bpin': codigo_bpin,
                        'nombre_bpin': nombre_bpin,
                        'detalles_validos': detalles_validos
                    })
                    
                except Exception as e:
                    errores.append(f'Grupo {grupo_id}: Error inesperado - {str(e)}')
            
            # Si llegamos aquí sin excepciones, hay validaciones que fallaron pero no se levantó excepción
            if errores:
                # Hay errores de validación, retornar SIN guardar nada
                print(f"[IMPORTAR CDP] VALIDACIÓN FALLIDA: {len(errores)} errores encontrados")
                print(f"[IMPORTAR CDP] Primeros errores: {errores[:10]}")
                return Response({
                    'error': 'Se encontraron errores en el archivo. No se importó ningún CDP.',
                    'mensaje': f'Se encontraron {len(errores)} errores. Debe corregir el archivo e intentar nuevamente.',
                    'errores': errores,
                    'total_grupos': len(grupos),
                    'total_exitosos': 0,
                    'total_errores': len(errores),
                    'cdps_creados': [],
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # ========================================
            # FASE 2: CREAR TODOS LOS REGISTROS (solo si FASE 1 pasó sin errores)
            # ========================================
            with transaction.atomic():
                for datos_cdp in datos_validados:
                    try:
                        # Crear CDP
                        cdp = CertificadoDisponibilidadPresupuestal.objects.create(
                            empresa=empresa,
                            vigencia_fiscal=vigencia_actual.anio,
                            valor_total=datos_cdp['valor_total_cdp'],
                            estado=EstadoCDP.ELABORADO,
                            tipo_operacion=datos_cdp['tipo_operacion'],
                            objeto_gasto=datos_cdp['objeto_gasto'],
                            dependencia_solicitante=datos_cdp['dependencia'],
                            observaciones=datos_cdp['observaciones'],
                            fecha_expedicion=datos_cdp['fecha_expedicion'],
                            fecha_vencimiento=datos_cdp['fecha_vencimiento'],
                            dias_vigencia_cdp=datos_cdp['dias_vigencia'],
                            situacion_fondos=datos_cdp['situacion_fondos'],
                            codigo_bpin=datos_cdp['codigo_bpin'] if datos_cdp['codigo_bpin'] else None,
                            nombre_bpin=datos_cdp['nombre_bpin'] if datos_cdp['nombre_bpin'] else None,
                            elaborado_por=request.user,
                            created_by=request.user,
                        )
                        
                        # Crear detalles (rubros)
                        for detalle in datos_cdp['detalles_validos']:
                            # Calcular porcentaje (redondeado a 2 decimales)
                            porcentaje = (detalle['valor'] / datos_cdp['valor_total_cdp'] * 100).quantize(Decimal('0.01'))
                            
                            CDPDetalle.objects.create(
                                cdp=cdp,
                                rubro_presupuestal=detalle['rubro'],
                                valor=detalle['valor'],
                                porcentaje=porcentaje,
                                fuente_financiacion=detalle['fuente_financiacion'],
                                centro_costos=detalle['centro_costos'],
                            )
                        
                        cdps_creados.append(cdp.numero_cdp)
                        
                    except Exception as e:
                        # Si hay error en creación, hacer rollback de TODOS los CDPs
                        print(f"[IMPORTAR CDP] ERROR EN CREACIÓN: {str(e)}")
                        raise  # Provocar rollback automático
            
            print(f"[IMPORTAR CDP] ÉXITO: {len(cdps_creados)} CDPs creados")
            
            return Response({
                'mensaje': f'Importación exitosa. {len(cdps_creados)} CDPs creados correctamente.',
                'cdps_creados': cdps_creados,
                'errores': [],
                'total_grupos': len(grupos),
                'total_exitosos': len(cdps_creados),
                'total_errores': 0,
            })
            
        except Exception as e:
            import traceback
            print(f"[IMPORTAR CDP] ERROR GENERAL: {str(e)}")
            print(f"[IMPORTAR CDP] TRACEBACK: {traceback.format_exc()}")
            return Response(
                {'error': f'Error al procesar archivo: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['get'], url_path='plantilla-importacion')
    def plantilla_importacion(self, request):
        """
        Descargar plantilla Excel para importación de CDPs
        """
        # Crear workbook
        wb = Workbook()
        ws = wb.active
        ws.title = 'Plantilla CDPs'
        
        # Estilos
        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        note_fill = PatternFill(start_color='FFF2CC', end_color='FFF2CC', fill_type='solid')  # Amarillo suave para notas
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Textos de ayuda para comentarios
        comentario_tipo_operacion = """TIPOS DE OPERACIÓN DISPONIBLES:

TIPOS DE PAGO (TP):
• TP1: Nómina
• TP2: Contribuciones Inherentes a la Nómina
• TP3: Prestaciones Sociales
• TP4: Viáticos y Gastos de Transporte
• TP5: Servicio de la Deuda

TIPOS DE CONTRATO (C):
• C1: Prestación de Servicios
• C2: Consultorías
• C3: Mantenimiento y Reparación
• C4: Obra Pública
• C5: Compra Ventas y Suministro
• C6: Concesión
• C7: Comodatos
• C8: Arrendamientos
• C9: Seguros
• C10: Convenios
• C11: Empréstitos
• C12: Otros

Ingrese solo el código (ej: TP1, C5)"""

        comentario_fuente_financiacion = """FUENTES DE FINANCIACIÓN (Contraloría):

• FF1: Recursos Propios
• FF2: SGP - Educación
• FF3: SGP - Salud
• FF4: SGP - Agua Potable y Saneamiento Básico
• FF5: SGP - Recreación y Deporte
• FF6: SGP - Cultura
• FF7: Convenios
• FF8: Asignaciones Especiales
• FF9: Créditos
• FF10: Otros
• FF11: Regalías

Ingrese solo el código (ej: FF1, FF7)"""

        comentario_grupo_cdp = """GRUPO CDP (Para CDPs con múltiples rubros):

Use el mismo número para agrupar varias filas
en un solo CDP. Cada fila será un detalle/rubro
diferente del mismo CDP.

Ejemplo:
- Fila con grupo "1" y rubro 2.1.2.01.001
- Fila con grupo "1" y rubro 2.1.2.02.001
→ Crea 1 CDP con 2 rubros

Si deja vacío o cada fila tiene número diferente,
se creará un CDP por cada fila.

El objeto_gasto, fecha_expedicion, tipo_operacion, dependencia y
observaciones se toman de la PRIMERA fila del grupo."""

        comentario_situacion_fondos = """SITUACIÓN DE FONDOS:

• APROPIACION: Recursos del presupuesto actual
• VIGENCIAS_FUTURAS: Compromisos de años siguientes

Si está vacío, se usará APROPIACION por defecto."""

        comentario_centro_costos = """CENTRO DE COSTOS (Solo para EICE):

• ACU: Acueducto
• ALC: Alcantarillado
• ASE: Aseo
• ADM: Administración
• GENERAL: Sin centro específico

Si está vacío, se usará GENERAL por defecto.
Solo aplica para Empresas Industriales y Comerciales."""

        comentario_dependencia = """DEPENDENCIA SOLICITANTE (REQUERIDO):

Nombre de la dependencia o área que solicita el CDP.

Ejemplos:
• Secretaría de Hacienda
• Secretaría de Educación
• Secretaría de Salud
• Despacho del Alcalde
• Oficina de Planeación

Debe coincidir con las dependencias registradas en el sistema."""

        # Encabezados con información de comentarios
        headers = [
            ('grupo_cdp', 'Grupo CDP', 12, comentario_grupo_cdp),
            ('objeto_gasto', 'Objeto del Gasto *', 50, None),
            ('valor_total', 'Valor Total *', 15, None),
            ('codigo_rubro', 'Código Rubro *', 20, None),
            ('fecha_expedicion', 'Fecha Expedición *', 15, 'REQUERIDO: Formato DD-MM-AAAA o DD/MM/AAAA\nEjemplo: 29-11-2025'),
            ('tipo_operacion', 'Tipo Operación *', 18, comentario_tipo_operacion),
            ('dependencia_solicitante', 'Dependencia *', 25, comentario_dependencia),
            ('fuente_financiacion', 'Fuente Financiación *', 18, comentario_fuente_financiacion),
            ('situacion_fondos', 'Situación Fondos', 18, comentario_situacion_fondos),
            ('dias_vigencia_cdp', 'Días Vigencia', 12, 'Número de días de vigencia del CDP\nSi está vacío, se usará 30 días'),
            ('centro_costos', 'Centro Costos', 15, comentario_centro_costos),
            ('codigo_bpin', 'Código BPIN', 15, 'Código del Banco de Proyectos de Inversión Nacional\n(Solo para proyectos de inversión)'),
            ('nombre_bpin', 'Nombre Proyecto BPIN', 35, 'Nombre del proyecto de inversión BPIN'),
            ('observaciones', 'Observaciones', 40, None),
        ]
        
        for col, (campo, titulo, ancho, comentario) in enumerate(headers, 1):
            celda = ws.cell(row=1, column=col, value=titulo)
            celda.font = header_font
            celda.fill = header_fill
            celda.alignment = header_alignment
            celda.border = thin_border
            ws.column_dimensions[celda.column_letter].width = ancho
            
            # Agregar comentario si existe
            if comentario:
                celda.comment = Comment(comentario, 'GESPRECON', width=350, height=400)
        
        # Fila de notas descriptivas (fila 2)
        notas = [
            '← Ver nota: Agrupa filas',
            'Descripción del gasto *',
            'Valor sin separadores *',
            'Código presupuestal *',
            'DD-MM-AAAA *',
            'TP1, C1, etc. *',
            'Área solicitante *',
            'FF1, FF2, etc. *',
            'APROPIACION o VIGENCIAS_FUTURAS',
            'Días (default: 30)',
            '← Ver nota (EICE)',
            'Código proyecto',
            'Nombre proyecto',
            'Notas adicionales'
        ]
        for col, nota in enumerate(notas, 1):
            celda = ws.cell(row=2, column=col, value=nota)
            celda.fill = note_fill
            celda.border = thin_border
            celda.alignment = Alignment(horizontal='left', wrap_text=True)
            celda.font = Font(italic=True, size=9, color='666666')
        
        # Filas de ejemplo (fila 3-5) - CDP con un solo rubro
        ejemplo1 = [
            '1',  # grupo_cdp
            'Compra de equipos de cómputo para oficina',
            '5000000',
            '2.1.2.02.01.001',
            '29-11-2025',
            'C5',
            'Secretaría General',
            'FF1',
            'APROPIACION',
            '30',
            '',
            '',
            '',
            'CDP para adquisición de equipos'
        ]
        for col, valor in enumerate(ejemplo1, 1):
            celda = ws.cell(row=3, column=col, value=valor)
            celda.border = thin_border
        
        # Ejemplo 2 - CDP con múltiples rubros (mismo grupo)
        ejemplo2a = [
            '2',  # grupo_cdp - mismo número para agrupar
            'Contrato de mantenimiento integral',
            '3000000',
            '2.1.2.02.02.001',
            '29-11-2025',
            'C3',
            'Área Técnica',
            'FF1',
            'APROPIACION',
            '60',
            '',
            '',
            '',
            'Primer rubro del CDP multirrubro'
        ]
        for col, valor in enumerate(ejemplo2a, 1):
            celda = ws.cell(row=4, column=col, value=valor)
            celda.border = thin_border
            celda.fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')  # Verde claro
        
        ejemplo2b = [
            '2',  # grupo_cdp - mismo número = mismo CDP
            '',  # objeto_gasto vacío (se toma del primero)
            '2000000',
            '2.1.2.02.02.002',
            '',  # fecha_expedicion vacío (se toma del primero)
            '',  # tipo_operacion vacío (se toma del primero)
            '',  # dependencia vacío
            'FF1',
            '',  # situacion_fondos
            '',  # dias_vigencia
            '',  # centro_costos
            '',  # codigo_bpin
            '',  # nombre_bpin
            'Segundo rubro del mismo CDP'
        ]
        for col, valor in enumerate(ejemplo2b, 1):
            celda = ws.cell(row=5, column=col, value=valor)
            celda.border = thin_border
            celda.fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')  # Verde claro
        
        # Agregar hoja de instrucciones
        ws_inst = wb.create_sheet('Instrucciones')
        instrucciones = [
            ['INSTRUCCIONES PARA IMPORTACIÓN DE CDPs'],
            [''],
            ['CAMPOS REQUERIDOS (marcados con *):'],
            ['- Objeto del Gasto: Descripción del gasto o contratación'],
            ['- Valor Total: Monto en pesos sin separadores (ej: 5000000)'],
            ['- Código Rubro: Código presupuestal completo (ej: 2.1.2.02.01.001)'],
            ['- Fecha Expedición: Formato DD-MM-AAAA o DD/MM/AAAA'],
            ['- Tipo Operación: TP1-TP5 (pagos) o C1-C12 (contratos)'],
            ['- Dependencia: Área o dependencia solicitante'],
            ['- Fuente Financiación: FF1-FF11 (ej: FF1 para Recursos Propios)'],
            [''],
            ['CAMPOS OPCIONALES:'],
            ['- Grupo CDP: Para agrupar múltiples rubros en un CDP'],
            ['- Situación Fondos: APROPIACION o VIGENCIAS_FUTURAS (default: APROPIACION)'],
            ['- Días Vigencia: Días de validez del CDP (default: 30)'],
            ['- Centro Costos: ACU/ALC/ASE/ADM (solo EICE, default: GENERAL)'],
            ['- Código BPIN: Para proyectos de inversión'],
            ['- Nombre BPIN: Nombre del proyecto'],
            ['- Observaciones: Notas adicionales'],
            [''],
            ['═══════════════════════════════════════════════════════════════'],
            ['CDPs CON MÚLTIPLES RUBROS'],
            ['═══════════════════════════════════════════════════════════════'],
            [''],
            ['Para crear un CDP con varios rubros presupuestales:'],
            ['1. Use el MISMO número en la columna "Grupo CDP" para todas las filas'],
            ['2. En la PRIMERA fila del grupo, complete todos los datos del CDP'],
            ['3. En las filas siguientes del mismo grupo, solo necesita: valor y codigo_rubro'],
            ['4. Cada fila puede tener su propia fuente_financiacion y centro_costos'],
            [''],
            ['Ejemplo: Un CDP con 2 rubros'],
            ['  Fila 1: grupo=1, objeto="Contrato X", valor=3000000, rubro=2.1.2.01.001, fecha=29-11-2025'],
            ['  Fila 2: grupo=1, valor=2000000, rubro=2.1.2.02.001'],
            ['  → Se crea 1 CDP con valor total $5.000.000 y 2 detalles/rubros'],
            [''],
            ['═══════════════════════════════════════════════════════════════'],
            ['CÓDIGOS DE REFERENCIA'],
            ['═══════════════════════════════════════════════════════════════'],
            [''],
            ['TIPOS DE OPERACIÓN:'],
            ['  TP1: Nómina'],
            ['  TP2: Contribuciones Inherentes a la Nómina'],
            ['  TP3: Prestaciones Sociales'],
            ['  TP4: Viáticos y Gastos de Transporte'],
            ['  TP5: Servicio de la Deuda'],
            ['  C1: Prestación de Servicios'],
            ['  C2: Consultorías'],
            ['  C3: Mantenimiento y Reparación'],
            ['  C4: Obra Pública'],
            ['  C5: Compra Ventas y Suministro'],
            ['  C6: Concesión'],
            ['  C7: Comodatos'],
            ['  C8: Arrendamientos'],
            ['  C9: Seguros'],
            ['  C10: Convenios'],
            ['  C11: Empréstitos'],
            ['  C12: Otros'],
            [''],
            ['FUENTES DE FINANCIACIÓN:'],
            ['  FF1: Recursos Propios'],
            ['  FF2: SGP - Educación'],
            ['  FF3: SGP - Salud'],
            ['  FF4: SGP - Agua Potable y Saneamiento'],
            ['  FF5: SGP - Recreación y Deporte'],
            ['  FF6: SGP - Cultura'],
            ['  FF7: Convenios'],
            ['  FF8: Asignaciones Especiales'],
            ['  FF9: Créditos'],
            ['  FF10: Otros'],
            ['  FF11: Regalías'],
            [''],
            ['CENTRO DE COSTOS (Solo EICE):'],
            ['  ACU: Acueducto'],
            ['  ALC: Alcantarillado'],
            ['  ASE: Aseo'],
            ['  ADM: Administración'],
            ['  GENERAL: Sin centro específico'],
            ['- observaciones: Notas adicionales (opcional)'],
        ]
        
        for row_idx, row_data in enumerate(instrucciones, 1):
            for col_idx, valor in enumerate(row_data, 1):
                celda = ws_inst.cell(row=row_idx, column=col_idx, value=valor)
                # Estilo para títulos
                if row_idx == 1:
                    celda.font = Font(bold=True, size=14)
                elif 'TIPOS DE OPERACIÓN' in str(valor) or 'FUENTES DE FINANCIACIÓN' in str(valor) or 'CENTRO DE COSTOS' in str(valor) or 'CDPs CON MÚLTIPLES' in str(valor) or 'CAMPOS' in str(valor) or 'CÓDIGOS DE REFERENCIA' in str(valor):
                    celda.font = Font(bold=True, size=12)
                elif '══' in str(valor):
                    celda.font = Font(color='1F4E79')
        
        ws_inst.column_dimensions['A'].width = 70
        
        # Preparar respuesta
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename=plantilla_importacion_cdp.xlsx'
        wb.save(response)
        
        return response
    
    @action(detail=False, methods=['get'], url_path='exportar-activos')
    def exportar_activos(self, request):
        """
        Exportar CDPs activos (Elaborados y Certificados) a CSV
        
        Incluye: # disponibilidad, Fecha, Código Rubro, Nombre Rubro, Valor, Objeto
        """
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        vigencia = request.query_params.get('vigencia')
        if not vigencia and empresa.vigencia_actual:
            vigencia = empresa.vigencia_actual.anio
        
        # Obtener CDPs activos
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            estado__in=[EstadoCDP.ELABORADO, EstadoCDP.CERTIFICADO],
            activo=True
        ).prefetch_related('detalles', 'detalles__rubro_presupuestal').order_by('numero_cdp')
        
        # Crear respuesta CSV
        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = f'attachment; filename=disponibilidades_activas_{vigencia}.csv'
        
        # Escribir BOM para Excel
        response.write('\ufeff')
        
        writer = csv.writer(response, delimiter=';')
        
        # Encabezados
        writer.writerow([
            'Número CDP',
            'Fecha Elaboración',
            'Estado',
            'Código Rubro',
            'Nombre Rubro',
            'Valor',
            'Objeto del Gasto',
            'Dependencia',
            'Tipo Operación',
            'Fuente Financiación',
            'Elaborado Por'
        ])
        
        # Datos
        for cdp in cdps:
            for detalle in cdp.detalles.all():
                writer.writerow([
                    cdp.numero_cdp,
                    cdp.fecha_elaboracion.strftime('%Y-%m-%d') if cdp.fecha_elaboracion else '',
                    cdp.get_estado_display() if hasattr(cdp, 'get_estado_display') else cdp.estado,
                    detalle.rubro_presupuestal.codigo_completo if detalle.rubro_presupuestal else '',
                    detalle.rubro_presupuestal.nombre_cuenta if detalle.rubro_presupuestal else '',
                    str(detalle.valor),
                    cdp.objeto_gasto,
                    cdp.dependencia_solicitante,
                    cdp.tipo_operacion,
                    detalle.fuente_financiacion,
                    cdp.elaborado_por.get_full_name() if cdp.elaborado_por else ''
                ])
        
        return response
