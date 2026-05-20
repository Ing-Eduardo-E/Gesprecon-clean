"""
ViewSet para RP (Registros Presupuestales)
Decreto 111 de 1996 - Artículos 76-80

Endpoints completos:
- GET /api/v1/registros-presupuestales/ - Listar RPs
- POST /api/v1/registros-presupuestales/ - Crear RP
- GET /api/v1/registros-presupuestales/{id}/ - Detalle de RP
- PUT /api/v1/registros-presupuestales/{id}/ - Actualizar RP
- DELETE /api/v1/registros-presupuestales/{id}/ - Eliminar RP (soft delete)

Acciones personalizadas:
- POST /api/v1/registros-presupuestales/{id}/expedir/ - Expedir RP
- POST /api/v1/registros-presupuestales/{id}/comprometer/ - Alias de expedir
- POST /api/v1/registros-presupuestales/{id}/anular/ - Anular RP
- POST /api/v1/registros-presupuestales/{id}/liberar_diferencias/ - Liberar diferencias CDP
- GET /api/v1/registros-presupuestales/{id}/simular_liberacion/ - Simular liberación
- GET /api/v1/registros-presupuestales/{id}/cronograma/ - Ver cronograma
- GET/PUT /api/v1/registros-presupuestales/{id}/rubros/ - Gestionar rubros
- GET /api/v1/registros-presupuestales/estadisticas/ - Estadísticas generales
- GET /api/v1/registros-presupuestales/obtener_cdps_disponibles/ - CDPs disponibles
- GET /api/v1/registros-presupuestales/proximo_numero/ - Próximo número RP
- POST /api/v1/registros-presupuestales/validar_disponibilidad/ - Validar disponibilidad
- GET /api/v1/registros-presupuestales/diferencias_pendientes/ - RPs con diferencias
- POST /api/v1/registros-presupuestales/liberar_diferencias_masivo/ - Liberación masiva
- POST /api/v1/registros-presupuestales/importar_excel/ - Importar desde Excel
- GET /api/v1/registros-presupuestales/descargar_plantilla/ - Descargar plantilla Excel
"""

from decimal import Decimal
from apps.comun.utils.money import m2
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from django.db.models import Q, Sum, Count
from django.utils import timezone
from django.http import FileResponse
from django.conf import settings
from django.core.exceptions import ValidationError
import os
import io
import traceback

from apps.comun.models import Empresa
from apps.comun.utils.empresa_context import get_user_empresa
from apps.comun.utils.search_utils import get_beneficiarios_ids_unaccent
from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
    CronogramaPago,
    EstadoRP,
)
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.presentation.serializers.rp import (
    RegistroPresupuestalSerializer,
    CrearRPSerializer,
    ActualizarRPSerializer,
    AnularRPSerializer,
    ExpedirRPSerializer,
    LiberarDiferenciasSerializer,
    CronogramaPagoSerializer,
    RPDetalleRubroSerializer,
)


class RPViewSet(viewsets.ModelViewSet):
    """
    ViewSet para Registros Presupuestales

    Proporciona operaciones CRUD y acciones específicas:
    - list: Listar todos los RPs
    - create: Crear nuevo RP
    - retrieve: Obtener detalles de un RP
    - update: Actualizar RP
    - destroy: Eliminar/Anular RP
    - expedir: Expedir RP (BORRADOR -> EXPEDIDO)
    - liberar_diferencias: Liberar diferencias CDP - Contrato
    - obtener_cdps_disponibles: Listar CDPs para crear RP
    - proximo_numero: Obtener próximo número de RP
    - validar_disponibilidad: Validar disponibilidad presupuestal
    - cronograma: Obtener cronograma de pagos
    """

    serializer_class = RegistroPresupuestalSerializer
    permission_classes = [IsAuthenticated]
    # Nota: SearchFilter removido porque manejamos búsqueda personalizada en get_queryset
    # con soporte para búsqueda insensible a acentos en beneficiarios
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['estado', 'vigencia_fiscal', 'tipo_contrato', 'es_nomina']
    ordering_fields = ['numero_rp', 'fecha_elaboracion', 'valor_contrato', 'estado']
    ordering = ['-fecha_elaboracion']

    def get_queryset(self):
        """Filtrar por empresa del usuario con búsqueda mejorada"""
        user_empresa = get_user_empresa(self.request)
        queryset = RegistroPresupuestal.objects.filter(
            empresa=user_empresa
        ).select_related(
            'empresa',
            'beneficiario',
            'centro_costos',
            'vigencia_fiscal',
            'elaborado_por',
        ).prefetch_related(
            'cdps__cdp',
            'detalles_rubro__rubro_presupuestal',
            'cronograma_pagos',
        )
        
        # Búsqueda general mejorada (como en CDPs)
        search = self.request.query_params.get('search')
        if search:
            search = search.strip()
            # Primero intentar búsqueda exacta por número de RP
            queryset_exacto = queryset.filter(numero_rp__iexact=search)
            if queryset_exacto.exists():
                return queryset_exacto.order_by('-fecha_elaboracion')
            
            # Obtener IDs de beneficiarios con búsqueda insensible a acentos
            beneficiarios_ids = get_beneficiarios_ids_unaccent(search)
            
            # Si no hay coincidencia exacta, buscar en múltiples campos
            queryset = queryset.filter(
                Q(numero_rp__icontains=search) |
                Q(numero_contrato__icontains=search) |
                Q(objeto_contrato__icontains=search) |
                Q(beneficiario_id__in=beneficiarios_ids) |
                Q(detalles_rubro__rubro_presupuestal__codigo_completo__icontains=search) |
                Q(detalles_rubro__rubro_presupuestal__nombre_cuenta__icontains=search) |
                Q(cdps__cdp__numero_cdp__icontains=search)
            ).distinct()
        
        return queryset

    def get_serializer_class(self):
        """Usar serializers específicos según la acción"""
        if self.action == 'create':
            return CrearRPSerializer
        elif self.action == 'update' or self.action == 'partial_update':
            return ActualizarRPSerializer
        elif self.action == 'anular' or self.action == 'destroy':
            return AnularRPSerializer
        elif self.action == 'expedir':
            return ExpedirRPSerializer
        elif self.action == 'liberar_diferencias':
            return LiberarDiferenciasSerializer
        return RegistroPresupuestalSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        Crear nuevo RP con CDPs y detalles de rubros

        Validaciones:
        - CDPs deben estar certificados
        - Valor contrato <= suma CDPs
        - Beneficiario debe estar activo
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_empresa = get_user_empresa(request)
        validated_data = serializer.validated_data

        # Validar que todos los CDPs estén certificados
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            pk__in=validated_data['cdp_ids']
        )
        
        # Verificar que todos los CDPs estén en estado CERTIFICADO
        cdps_no_certificados = cdps.exclude(estado='CERTIFICADO')
        if cdps_no_certificados.exists():
            cdps_invalidos = [
                {
                    'id': cdp.id,
                    'numero_cdp': cdp.numero_cdp,
                    'estado': cdp.estado
                }
                for cdp in cdps_no_certificados
            ]
            return Response(
                {
                    'error': 'Todos los CDPs deben estar en estado CERTIFICADO para crear un RP',
                    'detalle': 'Los siguientes CDPs no están certificados:',
                    'cdps_no_certificados': cdps_invalidos,
                    'accion_requerida': 'Por favor, certifique los CDPs antes de crear el RP'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        valor_cdp_total = sum(cdp.valor_total for cdp in cdps)
        
        # Obtener vigencia fiscal del primer CDP (todos deberían tener la misma)
        vigencia_fiscal = cdps.first().vigencia_fiscal

        # Valor del contrato: obligatorio para contractuales, opcional para no-contractuales
        valor_contrato = validated_data.get('valor_contrato')
        if valor_contrato and valor_contrato > valor_cdp_total:
            return Response(
                {
                    'error': 'El valor del contrato no puede exceder la suma de CDPs',
                    'valor_contrato': m2(valor_contrato),
                    'valor_cdp_total': m2(valor_cdp_total)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Para no-contractuales sin valor_contrato, usar el total de CDPs
        if not valor_contrato:
            valor_contrato = valor_cdp_total

        # Crear RP
        rp = RegistroPresupuestal.objects.create(
            empresa=user_empresa,
            vigencia_fiscal=vigencia_fiscal,  # Usar vigencia del CDP
            numero_contrato=validated_data.get('numero_contrato', ''),
            objeto_contrato=validated_data.get('objeto_contrato', ''),
            tipo_contrato=validated_data.get('tipo_contrato'),
            modalidad_seleccion=validated_data.get('modalidad_seleccion'),
            tipo_compromiso=validated_data.get('tipo_compromiso', 'CONTRACTUAL'),
            valor_contrato=valor_contrato,
            valor_cdp_total=valor_cdp_total,
            beneficiario_id=validated_data['beneficiario_id'],
            tipo_pago=validated_data.get('tipo_pago', ''),
            fuente_financiacion=validated_data['fuente_financiacion'],
            es_nomina=validated_data.get('es_nomina', False),
            fecha_inicio_contrato=validated_data.get('fecha_inicio_contrato'),
            fecha_fin_contrato=validated_data.get('fecha_fin_contrato'),
            tiene_cronograma=validated_data.get('tiene_cronograma', False),
            observaciones=validated_data.get('observaciones', ''),
            created_by=request.user,
        )

        # Crear detalles de CDPs
        for cdp in cdps:
            RPDetalleCDP.objects.create(
                rp=rp,
                cdp=cdp,
                valor_comprometido=cdp.valor_total,  # TODO: permitir valor parcial
                valor_disponible_cdp=cdp.disponible,
                created_by=request.user,
            )

        # Crear detalles de rubros si se proporcionan
        detalles_rubro = validated_data.get('detalles_rubro', [])
        if detalles_rubro:
            for detalle in detalles_rubro:
                rubro_id = detalle.get('rubro_id')
                valor = Decimal(str(detalle.get('valor', 0)))
                porcentaje = (valor / rp.valor_contrato * 100) if rp.valor_contrato > 0 else Decimal('0')

                RPDetalleRubro.objects.create(
                    rp=rp,
                    rubro_presupuestal_id=rubro_id,
                    valor=valor,
                    porcentaje=porcentaje,
                    created_by=request.user,
                )

        response_serializer = RegistroPresupuestalSerializer(rp)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )

    def update(self, request, *args, **kwargs):
        """Actualizar RP (solo en BORRADOR)"""
        rp = self.get_object()

        if rp.estado != 'BORRADOR':
            return Response(
                {'error': 'Solo se pueden editar RPs en estado BORRADOR'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(rp, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)

        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        """Anular RP"""
        rp = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        motivo = serializer.validated_data.get('motivo', '')

        try:
            rp.anular(request.user, motivo)
            return Response(
                {'mensaje': f'RP {rp.numero_rp} anulado correctamente'},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """
        Anular RP vía POST (alternativa a DELETE)
        """
        return self.destroy(request)

    @action(detail=False, methods=['post'], url_path='validar_reglas')
    def validar_reglas(self, request):
        """
        Valida reglas de negocio para la creación o actualización de un RP
        """
        from decimal import Decimal
        cdp_ids = request.data.get('cdp_ids', [])
        valor_contrato_str = request.data.get('valor_contrato', '0')
        
        try:
            valor_contrato = Decimal(str(valor_contrato_str))
        except:
            valor_contrato = Decimal('0')
        
        if not cdp_ids:
            return Response({'valido': True})
            
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(id__in=cdp_ids)
        valor_cdp_total = sum(cdp.valor_total for cdp in cdps)
        
        if valor_contrato > valor_cdp_total:
            return Response({
                'valido': False,
                'mensaje': f'El valor del contrato ({valor_contrato}) excede el valor total de los CDPs ({valor_cdp_total})'
            })
            
        return Response({'valido': True})

    @action(detail=False, methods=['get'], url_path='plantilla_cronograma')
    def plantilla_cronograma(self, request):
        """
        Sugerir cronograma de pagos según el valor del contrato y modalidad
        """
        try:
            from decimal import Decimal
            valor_contrato = Decimal(str(request.query_params.get('valor_contrato', 0)))
            modalidad = request.query_params.get('modalidad_pago', 'MENSUAL')
            duracion_meses = int(request.query_params.get('duracion_meses', 1))
            
            cuotas = []
            if valor_contrato > 0:
                if modalidad == 'MENSUAL' and duracion_meses > 0:
                    valor_cuota = (valor_contrato / duracion_meses).quantize(Decimal('0.01'))
                    porcentaje = (Decimal('100') / duracion_meses).quantize(Decimal('0.01'))
                    for i in range(1, duracion_meses + 1):
                        cuotas.append({
                            'numero_cuota': i,
                            'porcentaje': m2(porcentaje),
                            'valor_cuota': m2(valor_cuota),
                            'concepto': f'CUOTA_{i}',
                            'descripcion': f'Pago cuota {i} de {duracion_meses}'
                        })
                elif modalidad == 'UNICO':
                    cuotas.append({
                        'numero_cuota': 1,
                        'porcentaje': 100.0,
                        'valor_cuota': m2(valor_contrato),
                        'concepto': 'PAGO_UNICO',
                        'descripcion': 'Pago único del contrato'
                    })
            
            return Response({
                'cuotas': cuotas,
                'mensaje': 'Plantilla generada exitosamente'
            })
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def expedir(self, request, pk=None):
        """Expedir RP (BORRADOR -> EXPEDIDO)"""
        rp = self.get_object()

        try:
            rp.expedir(request.user)
            rp.refresh_from_db()  # Refrescar para obtener el estado actualizado
            # Usar el serializer de lectura para la respuesta
            serializer = RegistroPresupuestalSerializer(rp)
            return Response(
                {
                    'mensaje': f'RP {rp.numero_rp} expedido correctamente',
                    'data': serializer.data
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def liberar_diferencias(self, request, pk=None):
        """Liberar diferencias CDP - Contrato"""
        rp = self.get_object()

        if rp.valor_diferencia <= 0:
            return Response(
                {'mensaje': 'No hay diferencias para liberar'},
                status=status.HTTP_200_OK
            )

        # Guardar el valor original para el mensaje
        valor_original = rp.valor_diferencia

        try:
            rp.liberar_diferencias(request.user)
            # Recargar el RP desde la BD para obtener los valores actualizados
            rp.refresh_from_db()
            serializer = self.get_serializer(rp)
            return Response(
                {
                    'mensaje': f'Diferencias de ${valor_original} liberadas',
                    'data': serializer.data
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def obtener_cdps_disponibles(self, request):
        """
        Obtener CDPs disponibles para crear RP
        
        Solo retorna CDPs en estado CERTIFICADO, ya que es un requisito
        obligatorio para poder expedir un RP (ver rp_model.py línea 382-384).
        
        Los CDPs en estado ELABORADO deben certificarse primero antes de
        poder ser utilizados en un Registro Presupuestal.
        """
        user_empresa = get_user_empresa(request)
        from apps.comun.utils.empresa_context import get_vigencia_activa
        vigencia = request.query_params.get('vigencia')
        if vigencia:
            try:
                vigencia = int(vigencia)
            except (ValueError, TypeError):
                vigencia = get_vigencia_activa(request)
        else:
            vigencia = get_vigencia_activa(request)
        if vigencia is None:
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(empresa=user_empresa).order_by('-anio').first()
            vigencia = vig.anio if vig else 0

        # Importar modelo de detalle CDP
        from apps.presupuestal.infrastructure.models.cdp import CDPDetalle
        
        # Función helper para determinar si es contractual
        def es_tipo_contractual(tipo_operacion: str) -> bool:
            """Determina si el tipo de operación es contractual (C1-C12) o no (TP1-TP5)"""
            return tipo_operacion and tipo_operacion.startswith('C')
        
        # Función helper para determinar tipo de contrato según tipo de operación CDP
        def obtener_tipo_contrato_por_operacion(tipo_operacion: str) -> str:
            """Mapea el tipo de operación del CDP al tipo de contrato del RP"""
            mapeo = {
                # Tipos No Contractuales
                'TP1': 'NOMINA',
                'TP2': 'SEGURIDAD_SOCIAL',
                'TP3': 'PRESTACIONES',
                'TP4': 'VIATICOS',
                'TP5': 'SERVICIO_DEUDA',
                # Tipos Contractuales
                'C1': 'PRESTACION_SERVICIOS',
                'C2': 'CONSULTORIA',
                'C3': 'MANTENIMIENTO',
                'C4': 'OBRA',
                'C5': 'SUMINISTRO',
                'C6': 'CONCESION',
                'C7': 'COMODATO',
                'C8': 'ARRENDAMIENTO',
                'C9': 'SEGURO',
                'C10': 'CONVENIO',
                'C11': 'EMPRESTITO',
                'C12': 'OTRO'
            }
            return mapeo.get(tipo_operacion, 'OTRO')
        
        # Filtrar CDPs en estado CERTIFICADO únicamente
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=user_empresa,
            vigencia_fiscal=vigencia,
            estado='CERTIFICADO',
            activo=True
        ).select_related('empresa').prefetch_related(
            'detalles__rubro_presupuestal'
        ).order_by('-fecha_elaboracion', '-numero_cdp')

        # Construir respuesta con información completa
        cdps_data = []
        for cdp in cdps:
            # Obtener rubros del CDP
            rubros = []
            detalles = cdp.detalles.all()
            primer_rubro = None
            
            for detalle in detalles:
                rubro = detalle.rubro_presupuestal
                if rubro:
                    rubro_data = {
                        'id': detalle.id,
                        'rubro_id': rubro.id,
                        'rubro_codigo': rubro.codigo_completo,  # Usar codigo_completo
                        'rubro_codigo_completo': rubro.codigo_completo,
                        'rubro_nombre': rubro.nombre_cuenta,  # El campo correcto es nombre_cuenta
                        'valor_asignado': m2(detalle.valor),
                        'porcentaje': m2(detalle.porcentaje) if detalle.porcentaje else 0,
                        'fuente_financiacion': detalle.fuente_financiacion or '',
                        'centro_costos': detalle.centro_costos or ''
                    }
                    rubros.append(rubro_data)
                
                    # Guardar primer rubro para compatibilidad
                    if primer_rubro is None:
                        primer_rubro = rubro_data
            
            # Determinar características del CDP para el RP
            es_contractual = es_tipo_contractual(cdp.tipo_operacion)
            tipo_contrato_sugerido = obtener_tipo_contrato_por_operacion(cdp.tipo_operacion)
            
            cdp_data = {
                'id': cdp.id,
                'numero_cdp': cdp.numero_cdp,
                'fecha_elaboracion': cdp.fecha_elaboracion.isoformat() if cdp.fecha_elaboracion else None,
                'fecha_expedicion': cdp.fecha_expedicion.isoformat() if cdp.fecha_expedicion else None,
                'vigencia_fiscal': cdp.vigencia_fiscal,
                'estado': cdp.estado,
                'valor_total': m2(cdp.valor_total),
                'valor_solicitado': m2(cdp.valor_total),  # Alias para compatibilidad
                'objeto_gasto': cdp.objeto_gasto,
                'tipo_operacion': cdp.tipo_operacion,
                
                # 🆕 INFORMACIÓN PARA AUTO-CONFIGURACIÓN DEL RP
                'es_contractual': es_contractual,
                'tipo_compromiso': 'CONTRACTUAL' if es_contractual else 'NO_CONTRACTUAL',
                'tipo_contrato_sugerido': tipo_contrato_sugerido,
                'puede_heredar_fecha': not es_contractual,  # NO contractuales siempre pueden heredar fecha
                'dependencia_solicitante': cdp.dependencia_solicitante,
                'situacion_fondos': cdp.situacion_fondos,
                'requiere_vigencias_futuras': cdp.requiere_vigencias_futuras,
                'observaciones_cdp': cdp.observaciones or '',
                
                # Campos de primer rubro para compatibilidad
                'rubro_presupuestal_codigo': primer_rubro['rubro_codigo'] if primer_rubro else None,
                'rubro_presupuestal_nombre': primer_rubro['rubro_nombre'] if primer_rubro else None,
                'rubro_codigo_completo': primer_rubro['rubro_codigo_completo'] if primer_rubro else None,
                # Lista completa de rubros
                'rubros': rubros,
                'total_rubros': len(rubros)
            }
            cdps_data.append(cdp_data)

        return Response({
            'count': len(cdps_data),
            'results': cdps_data,
            'vigencia': vigencia,
            'empresa_id': user_empresa.id if user_empresa else None,
            'empresa_nombre': user_empresa.nombre if user_empresa else None,
            'message': f'CDPs disponibles (solo CERTIFICADOS) para vigencia {vigencia}'
        })

    @action(detail=False, methods=['get'])
    def proximo_numero(self, request):
        """Obtener próximo número de RP"""
        user_empresa = get_user_empresa(request)
        from apps.comun.utils.empresa_context import get_vigencia_activa
        vigencia_param = request.query_params.get('vigencia')
        vigencia = int(vigencia_param) if vigencia_param and vigencia_param.isdigit() else get_vigencia_activa(request)
        if vigencia is None:
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(empresa=user_empresa).order_by('-anio').first()
            vigencia = vig.anio if vig else 0

        ultimo = RegistroPresupuestal.objects.filter(
            empresa=user_empresa,
            vigencia_fiscal=vigencia
        ).order_by('-id').first()

        if ultimo and ultimo.numero_rp:
            try:
                partes = ultimo.numero_rp.split('-')
                numero = int(partes[-1]) + 1
            except (ValueError, IndexError):
                numero = 1
        else:
            numero = 1

        proximo = f"RP-{vigencia}-{numero:04d}"

        return Response({
            'proximo_numero': proximo,
            'vigencia': vigencia,
            'secuencia': numero
        })

    @action(detail=False, methods=['post'])
    def validar_disponibilidad(self, request):
        """Validar disponibilidad presupuestal"""
        cdp_ids = request.data.get('cdp_ids', [])
        valor_contrato = Decimal(str(request.data.get('valor_contrato', 0)))

        if not cdp_ids:
            return Response(
                {'error': 'Debe proporcionar cdp_ids'},
                status=status.HTTP_400_BAD_REQUEST
            )

        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(pk__in=cdp_ids)
        valor_total = sum(cdp.disponible for cdp in cdps)

        disponible = valor_total >= valor_contrato

        return Response({
            'disponible': disponible,
            'valor_solicitado': m2(valor_contrato),
            'valor_disponible': m2(valor_total),
            'diferencia': m2(valor_total - valor_contrato) if disponible else 0
        })

    @action(detail=True, methods=['get'])
    def cronograma(self, request, pk=None):
        """Obtener cronograma de pagos del RP"""
        rp = self.get_object()
        cronograma = rp.cronograma_pagos.all().order_by('numero_cuota')

        from apps.presupuestal.presentation.serializers.rp import CronogramaPagoSerializer
        serializer = CronogramaPagoSerializer(cronograma, many=True)

        return Response({
            'rp': rp.numero_rp,
            'tiene_cronograma': rp.tiene_cronograma,
            'cuotas': serializer.data
        })

    @action(detail=True, methods=['get'], url_path='cuotas-disponibles')
    def cuotas_disponibles(self, request, pk=None):
        """
        Obtener cuotas del cronograma disponibles para generar OP
        
        GET /api/v1/registros-presupuestales/{id}/cuotas-disponibles/
        
        Retorna solo cuotas en estado PENDIENTE o PLANIFICADO (sin OP generada)
        """
        rp = self.get_object()
        
        # Obtener cuotas pendientes (sin OP asociada)
        # Incluye PENDIENTE y PLANIFICADO (legacy) para compatibilidad
        cuotas_pendientes = rp.cronograma_pagos.filter(
            obligacion_id__isnull=True,
            estado__in=['PENDIENTE', 'PLANIFICADO']
        ).order_by('numero_cuota')
        
        # Construir respuesta con información detallada
        data = []
        hoy = timezone.now().date()
        
        for cuota in cuotas_pendientes:
            # Calcular si está vencida
            esta_vencida = cuota.fecha_pago_programada < hoy
            dias_vencimiento = (hoy - cuota.fecha_pago_programada).days if esta_vencida else 0
            
            data.append({
                'id': cuota.id,
                'numero_cuota': cuota.numero_cuota,
                'descripcion': cuota.descripcion or f'Cuota {cuota.numero_cuota}',
                'valor_cuota': m2(cuota.valor_cuota),
                'porcentaje_cuota': m2(cuota.porcentaje_cuota),
                'fecha_pago_programada': cuota.fecha_pago_programada.isoformat(),
                'fecha_sugerida': cuota.fecha_pago_programada.isoformat(),
                'estado': cuota.estado,
                'esta_vencida': esta_vencida,
                'dias_vencimiento': dias_vencimiento
            })
        
        return Response({
            'success': True,
            'count': len(data),
            'cuotas_disponibles': data,
            'rp_numero': rp.numero_rp,
            'rp_valor': m2(rp.valor_contrato)
        })

    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        Obtener estadísticas de RPs
        
        Devuelve métricas GLOBALES de todos los RPs según vigencia:
        - Total RPs (todos los estados)
        - Total RPs expedidos
        - Total RPs anulados
        - Valor total de todos los RPs
        - Valor total solo de RPs expedidos
        - Distribución por estado
        """
        user_empresa = get_user_empresa(request)
        from apps.comun.utils.empresa_context import get_vigencia_activa
        vigencia_param = request.query_params.get('vigencia_fiscal')
        if vigencia_param and vigencia_param.isdigit():
            vigencia = int(vigencia_param)
        else:
            vigencia = get_vigencia_activa(request)
            if vigencia is None:
                from apps.comun.models import VigenciaFiscal
                vig = VigenciaFiscal.objects.filter(empresa=user_empresa).order_by('-anio').first()
                vigencia = vig.anio if vig else 0

        # Obtener todos los RPs de la vigencia
        rps = RegistroPresupuestal.objects.filter(
            empresa=user_empresa,
            vigencia_fiscal=vigencia
        )

        # Contar totales por estado
        total_rps = rps.count()
        total_expedidos = rps.filter(estado='EXPEDIDO').count()
        total_anulados = rps.filter(estado='ANULADO').count()
        total_borradores = rps.filter(estado='BORRADOR').count()

        # Calcular valores monetarios
        valor_total = sum(rp.valor_contrato for rp in rps)
        valor_total_expedido = sum(rp.valor_contrato for rp in rps.filter(estado='EXPEDIDO'))
        
        # TODO: Calcular valor ejecutado desde obligaciones presupuestales
        # Por ahora usar 0 hasta implementar la relación con OPs
        valor_ejecutado_total = Decimal('0')

        # Distribución detallada por estado
        total_por_estado = {}
        for estado in ['BORRADOR', 'EXPEDIDO', 'ANULADO']:
            count = rps.filter(estado=estado).count()
            if count > 0:  # Solo incluir estados con registros
                total_por_estado[estado] = count

        return Response({
            'vigencia': vigencia,
            'total_rps': total_rps,
            'total_expedidos': total_expedidos,
            'total_anulados': total_anulados,
            'valor_total': m2(valor_total),
            'valor_total_expedido': m2(valor_total_expedido),
            'valor_ejecutado_total': m2(valor_ejecutado_total),
            'total_por_estado': total_por_estado,
            # Alias para compatibilidad
            'por_estado': total_por_estado
        })

    # =========================================================================
    # ACCIONES ADICIONALES (complementadas del proyecto inicial)
    # =========================================================================

    @action(detail=True, methods=['post'], url_path='comprometer')
    def comprometer(self, request, pk=None):
        """
        Alias de expedir() para compatibilidad con frontend
        Comprometer un RP (BORRADOR → EXPEDIDO)

        POST /api/v1/registros-presupuestales/{id}/comprometer/
        """
        return self.expedir(request, pk)

    @action(detail=True, methods=['get'], url_path='simular_liberacion')
    def simular_liberacion(self, request, pk=None):
        """
        Simular liberación de diferencias sin ejecutarla

        GET /api/v1/registros-presupuestales/{id}/simular_liberacion/
        """
        rp = self.get_object()

        if rp.valor_diferencia <= 0:
            return Response({
                'puede_liberar': False,
                'razon': 'No hay diferencias para liberar'
            })

        # Simular la liberación
        detalles = RPDetalleCDP.objects.filter(rp=rp).select_related('cdp')
        simulacion = []

        for detalle in detalles:
            # Calcular el valor que se liberaría de este CDP
            proporcion = detalle.valor_comprometido / rp.valor_cdp_total if rp.valor_cdp_total > 0 else Decimal('0')
            valor_a_liberar = rp.valor_diferencia * proporcion

            if valor_a_liberar > 0:
                simulacion.append({
                    'cdp_id': detalle.cdp.id,
                    'cdp_numero': detalle.cdp.numero_cdp,
                    'valor_comprometido': m2(detalle.valor_comprometido),
                    'valor_a_liberar': m2(valor_a_liberar),
                    'porcentaje_liberado': m2(valor_a_liberar / detalle.valor_comprometido * 100) if detalle.valor_comprometido > 0 else 0,
                })

        return Response({
            'puede_liberar': True,
            'total_a_liberar': m2(rp.valor_diferencia),
            'numero_cdps_afectados': len(simulacion),
            'detalles': simulacion
        })

    @action(detail=False, methods=['get'], url_path='diferencias_pendientes')
    def diferencias_pendientes(self, request):
        """
        Obtener RPs con diferencias pendientes de liberación

        GET /api/v1/registros-presupuestales/diferencias_pendientes/
        Query params:
        - vigencia_fiscal (opcional)
        """
        user_empresa = get_user_empresa(request)
        vigencia = request.query_params.get('vigencia_fiscal')

        queryset = RegistroPresupuestal.objects.filter(
            empresa=user_empresa,
            activo=True,
            valor_diferencia__gt=0
        ).select_related('beneficiario')

        if vigencia:
            queryset = queryset.filter(vigencia_fiscal=vigencia)

        rps_con_diferencias = []
        for rp in queryset:
            rps_con_diferencias.append({
                'id': rp.id,
                'numero_rp': rp.numero_rp,
                'vigencia_fiscal': rp.vigencia_fiscal,
                'estado': rp.estado,
                'beneficiario_nombre': rp.beneficiario.nombre_completo if rp.beneficiario else '',
                'valor_cdp_total': m2(rp.valor_cdp_total),
                'valor_contrato': m2(rp.valor_contrato),
                'valor_diferencia': m2(rp.valor_diferencia),
                'fecha_elaboracion': rp.fecha_elaboracion,
            })

        return Response({
            'count': len(rps_con_diferencias),
            'results': rps_con_diferencias
        })

    @action(detail=False, methods=['post'], url_path='liberar_diferencias_masivo')
    def liberar_diferencias_masivo(self, request):
        """
        Liberar diferencias de múltiples RPs

        POST /api/v1/registros-presupuestales/liberar_diferencias_masivo/
        Body: {"rp_ids": [1, 2, 3, ...]}
        """
        rp_ids = request.data.get('rp_ids', [])

        if not rp_ids or not isinstance(rp_ids, list):
            return Response(
                {'error': 'Debe proporcionar una lista de IDs de RPs'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user_empresa = get_user_empresa(request)

        # Obtener RPs válidos
        rps = RegistroPresupuestal.objects.filter(
            id__in=rp_ids,
            empresa=user_empresa,
            activo=True,
            valor_diferencia__gt=0
        )

        resultados = {
            'procesados': len(rp_ids),
            'exitosos': 0,
            'errores': [],
            'total_liberado': Decimal('0')
        }

        for rp in rps:
            try:
                valor_liberado = rp.valor_diferencia
                rp.liberar_diferencias(request.user)
                resultados['exitosos'] += 1
                resultados['total_liberado'] += valor_liberado
            except Exception as e:
                resultados['errores'].append({
                    'id': rp.id,
                    'numero_rp': rp.numero_rp,
                    'error': str(e)
                })

        resultados['total_liberado'] = float(resultados['total_liberado'])

        return Response(resultados)

    @action(detail=True, methods=['get', 'put'], url_path='rubros')
    def gestionar_rubros(self, request, pk=None):
        """
        Gestionar rubros presupuestales de un RP
        
        GET /api/v1/registros-presupuestales/{id}/rubros/
        - Obtiene todos los rubros del RP con sus valores
        
        PUT /api/v1/registros-presupuestales/{id}/rubros/
        - Actualiza valores de rubros en RP (solo en estado BORRADOR)
        
        Body para PUT:
        {
            "detalles_rubro": [
                {
                    "id": 1,
                    "rubro_id": 10,
                    "valor": 780000.00,
                    "observaciones": "Descuento negociado"
                }
            ]
        }
        """
        rp = self.get_object()
        
        if request.method == 'GET':
            # Listar rubros del RP
            detalles = RPDetalleRubro.objects.filter(rp=rp).select_related('rubro_presupuestal')
            serializer = RPDetalleRubroSerializer(detalles, many=True)
            
            # Validar que la suma sea correcta
            suma_rubros = sum(d.valor for d in detalles)
            es_valido = abs(suma_rubros - rp.valor_contrato) < Decimal('0.01')
            mensaje = 'Suma correcta' if es_valido else f'La suma de rubros (${suma_rubros}) no coincide con el valor del contrato (${rp.valor_contrato})'
            
            return Response({
                'rp_id': rp.id,
                'numero_rp': rp.numero_rp,
                'estado': rp.estado,
                'valor_contrato': m2(rp.valor_contrato),
                'rubros': serializer.data,
                'total_rubros': len(detalles),
                'suma_rubros': m2(suma_rubros),
                'suma_valida': es_valido,
                'mensaje_validacion': mensaje
            })
        
        elif request.method == 'PUT':
            # Actualizar valores de rubros
            if rp.estado != 'BORRADOR':
                return Response(
                    {'error': f'No se pueden modificar rubros de un RP en estado {rp.estado}. Solo RPs en BORRADOR son editables.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            detalles_data = request.data.get('detalles_rubro', [])
            
            if not detalles_data:
                return Response(
                    {'error': 'Debe proporcionar al menos un rubro para actualizar'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Actualizar rubros
            rubros_actualizados = []
            for rubro_data in detalles_data:
                if 'id' in rubro_data:
                    try:
                        detalle = RPDetalleRubro.objects.get(id=rubro_data['id'], rp=rp)
                        if 'valor' in rubro_data:
                            detalle.valor = Decimal(str(rubro_data['valor']))
                            # Recalcular porcentaje
                            detalle.porcentaje = (detalle.valor / rp.valor_contrato * 100) if rp.valor_contrato > 0 else Decimal('0')
                        detalle.save()
                        rubros_actualizados.append(detalle)
                    except RPDetalleRubro.DoesNotExist:
                        return Response(
                            {'error': f'No existe un detalle de rubro con ID {rubro_data["id"]} para este RP'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
            
            # Validar suma
            detalles = RPDetalleRubro.objects.filter(rp=rp)
            suma_rubros = sum(d.valor for d in detalles)
            es_valido = abs(suma_rubros - rp.valor_contrato) < Decimal('0.01')
            
            if not es_valido:
                return Response(
                    {'error': f'La suma de rubros (${suma_rubros}) no coincide con el valor del contrato (${rp.valor_contrato})'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Retornar rubros actualizados
            serializer = RPDetalleRubroSerializer(detalles, many=True)
            
            return Response({
                'mensaje': f'Se actualizaron exitosamente {len(rubros_actualizados)} rubros',
                'rubros': serializer.data,
                'suma_rubros': m2(suma_rubros),
                'suma_valida': es_valido
            })

    @action(detail=False, methods=['post'], url_path='importar_excel')
    def importar_excel(self, request):
        """
        Importar RPs desde archivo Excel con cronograma de pagos inteligente
        
        POST /api/v1/registros-presupuestales/importar_excel/
        Body (form-data): 
            - file: archivo.xlsx
            - vigencia_fiscal: 2025
            - expedir_automaticamente: true/false (opcional, default: false)
        
        Características:
        - Crea RPs con todos sus detalles (CDPs, beneficiario)
        - Genera cronograma de pagos inteligente respetando:
          - Días laborales de la empresa
          - Festivos colombianos (Ley Emiliani)
          - Rango de pago 25-30 del mes
          - Vigencia fiscal (nunca excede 31 de diciembre)
          - Proporcionalidad del primer mes si inicia después del día 5
        - Soporta gastos no contractuales (nómina, seguridad social, etc.)
        """
        from datetime import datetime, date, timedelta
        from dateutil.relativedelta import relativedelta
        from apps.beneficiarios.models import Beneficiario
        from apps.comun.utils.dias_laborales import generar_cronograma_inteligente, obtener_config_dias_laborales_empresa
        
        # Validar archivo
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No se proporcionó archivo'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        archivo = request.FILES['file']
        
        # Validar extensión
        if not archivo.name.endswith(('.xlsx', '.xls')):
            return Response(
                {'error': 'El archivo debe ser formato Excel (.xlsx o .xls)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user_empresa = get_user_empresa(request)
        vigencia_fiscal = request.data.get('vigencia_fiscal')
        expedir_auto = request.data.get('expedir_automaticamente', 'false').lower() == 'true'
        
        if not user_empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not vigencia_fiscal:
            return Response(
                {'error': 'Debe proporcionar la vigencia fiscal'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia_fiscal = int(vigencia_fiscal)
        except ValueError:
            return Response(
                {'error': 'La vigencia fiscal debe ser un número válido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Importar usando openpyxl
            import openpyxl
            from io import BytesIO
            
            wb = openpyxl.load_workbook(BytesIO(archivo.read()))
            ws = wb.active
            
            # Procesar filas (encabezados en fila 1, datos desde fila 2)
            resultados = {
                'importados': 0,
                'errores': [],
                'omitidos': 0,
                'total_procesados': 0,
                'rps_creados': [],
                'advertencias': [],
                'detalles': []  # Detalles para mostrar en frontend
            }
            
            encabezados = [cell.value for cell in ws[1]]
            
            # Obtener configuración de días laborales de la empresa
            config_empresa = obtener_config_dias_laborales_empresa(user_empresa)
            
            # ====== TRANSACCIÓN ATÓMICA: TODO O NADA ======
            # Si hay algún error, se revierten TODOS los RPs importados
            with transaction.atomic():
                for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                    resultados['total_procesados'] += 1
                
                    # Crear diccionario con los datos de la fila
                    datos = dict(zip(encabezados, row))

                    # Verificar si la fila está COMPLETAMENTE vacía (sin ningún dato útil)
                    # Una fila se considera vacía si no tiene ninguno de los campos críticos
                    campos_criticos = ['cdp_numero', 'beneficiario_identificacion', 'tipo_pago', 'objeto_contrato']
                    tiene_datos_criticos = any(datos.get(campo) for campo in campos_criticos)

                    if not tiene_datos_criticos:
                        error_msg = 'Fila vacía (sin datos). Por favor elimine las filas vacías del archivo Excel.'
                        resultados['errores'].append({
                            'fila': row_num,
                            'error': error_msg
                        })
                        resultados['detalles'].append({
                            'fila': row_num,
                            'estado': 'error',
                            'mensaje': error_msg,
                            'numero_rp': None
                        })
                        continue
                
                    try:
                        # ====== DETERMINAR SI ES CONTRACTUAL O NO SEGÚN tipo_pago ======
                        tipo_pago = str(datos.get('tipo_pago', '') or '').strip().upper()
                    
                        # Clasificación por tipo_pago
                        # TP1-TP5: Gastos no contractuales (nómina, servicios públicos, viáticos, etc.)
                        TIPO_PAGO_NO_CONTRACTUALES = ['TP1', 'TP2', 'TP3', 'TP4', 'TP5']
                        # C1-C12: Contratos formales que requieren proceso de contratación
                        # C12: Otros contratos (Encargos fiduciarios, gastos diversos con proceso contractual)
                        TIPO_PAGO_CONTRACTUALES = ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12']

                        es_no_contractual = tipo_pago in TIPO_PAGO_NO_CONTRACTUALES
                        es_contractual = tipo_pago in TIPO_PAGO_CONTRACTUALES
                    
                        # ====== VALIDAR CAMPOS REQUERIDOS (varía según tipo_pago) ======
                        # Campos SIEMPRE requeridos para CUALQUIER RP (contractual o no contractual)
                        campos_base_requeridos = [
                            'cdp_numero',
                            'beneficiario_identificacion',
                            'tipo_pago',
                            'fuente_financiacion',
                            'objeto_contrato',  # Descripción del contrato o concepto del gasto
                            'valor_contrato',   # Valor del contrato o monto del gasto
                        ]

                        # Para CONTRATOS (C1-C12), campos adicionales específicos de contratación
                        if es_contractual:
                            campos_contractuales = [
                                'numero_contrato',
                                'tipo_contrato',
                                'modalidad_seleccion',
                                'fecha_inicio_contrato',
                                'fecha_fin_contrato'
                            ]
                            campos_requeridos = campos_base_requeridos + campos_contractuales
                        # Para gastos NO contractuales (TP1-TP5), solo los campos base
                        elif es_no_contractual:
                            campos_requeridos = campos_base_requeridos
                        else:
                            # Si tipo_pago no es válido, rechazar
                            error_msg = f'tipo_pago inválido: {tipo_pago}. Use TP1-TP5 para gastos no contractuales o C1-C12 para contratos'
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': error_msg
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'error',
                                'mensaje': error_msg,
                                'numero_rp': None
                            })
                            continue
                    
                        campos_faltantes = [c for c in campos_requeridos if not datos.get(c)]
                    
                        if campos_faltantes:
                            error_msg = f'Campos faltantes: {", ".join(campos_faltantes)}'
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': error_msg
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'error',
                                'mensaje': error_msg,
                                'numero_rp': None
                            })
                            continue
                    
                        # ====== BUSCAR Y VALIDAR CDPs ======
                        cdp_numeros = str(datos['cdp_numero']).split(',')
                        cdp_numeros = [n.strip() for n in cdp_numeros]
                    
                        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
                            empresa=user_empresa,
                            numero_cdp__in=cdp_numeros,
                            vigencia_fiscal=vigencia_fiscal
                        )
                    
                        if cdps.count() != len(cdp_numeros):
                            encontrados = list(cdps.values_list('numero_cdp', flat=True))
                            no_encontrados = [n for n in cdp_numeros if n not in encontrados]
                            error_msg = f'CDPs no encontrados: {", ".join(no_encontrados)}'
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': error_msg
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'error',
                                'mensaje': error_msg,
                                'numero_rp': None
                            })
                            continue
                    
                        # Validar que los CDPs estén certificados
                        cdps_no_certificados = cdps.exclude(estado='CERTIFICADO')
                        if cdps_no_certificados.exists():
                            error_msg = f'CDPs no certificados: {list(cdps_no_certificados.values_list("numero_cdp", flat=True))}'
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': error_msg
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'error',
                                'mensaje': error_msg,
                                'numero_rp': None
                            })
                            continue
                    
                        # ====== BUSCAR Y VALIDAR BENEFICIARIO ======
                        beneficiario_id = str(datos['beneficiario_identificacion']).strip()
                        try:
                            beneficiario = Beneficiario.objects.get(
                                empresa=user_empresa,
                                numero_identificacion=beneficiario_id
                            )
                            if beneficiario.estado != 'ACTIVO':
                                error_msg = f'El beneficiario {beneficiario_id} no está activo'
                                resultados['errores'].append({
                                    'fila': row_num,
                                    'error': error_msg
                                })
                                resultados['detalles'].append({
                                    'fila': row_num,
                                    'estado': 'error',
                                    'mensaje': error_msg,
                                    'numero_rp': None
                                })
                                continue
                        except Beneficiario.DoesNotExist:
                            error_msg = f'Beneficiario no encontrado: {beneficiario_id}'
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': error_msg
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'error',
                                'mensaje': error_msg,
                                'numero_rp': None
                            })
                            continue
                    
                        # ====== PROCESAR VALOR DEL CONTRATO ======
                        # Solo es requerido para contratos (C1-C12)
                        valor_contrato = None
                        if es_contractual:
                            # Para contratos, valor_contrato es REQUERIDO (ya validado arriba)
                            try:
                                valor_contrato = Decimal(str(datos['valor_contrato']))
                                if valor_contrato <= 0:
                                    raise ValueError("El valor debe ser positivo")
                            except (ValueError, TypeError) as e:
                                error_msg = f'Valor de contrato inválido: {datos["valor_contrato"]}'
                                resultados['errores'].append({
                                    'fila': row_num,
                                    'error': error_msg
                                })
                                resultados['detalles'].append({
                                    'fila': row_num,
                                    'estado': 'error',
                                    'mensaje': error_msg,
                                    'numero_rp': None
                                })
                                continue
                        elif datos.get('valor_contrato'):
                            # Para no contractuales, es OPCIONAL pero si se proporciona, validarlo
                            try:
                                valor_contrato = Decimal(str(datos['valor_contrato']))
                                if valor_contrato <= 0:
                                    raise ValueError("El valor debe ser positivo")
                            except (ValueError, TypeError) as e:
                                error_msg = f'Valor de contrato inválido: {datos["valor_contrato"]}'
                                resultados['errores'].append({
                                    'fila': row_num,
                                    'error': error_msg
                                })
                                resultados['detalles'].append({
                                    'fila': row_num,
                                    'estado': 'error',
                                    'mensaje': error_msg,
                                    'numero_rp': None
                                })
                                continue
                    
                        # Validar que el valor no exceda disponibilidad CDP (solo si se proporcionó valor)
                        valor_cdp_total = sum(cdp.valor_total for cdp in cdps)
                        disponible_total = sum(cdp.disponible for cdp in cdps)
                    
                        if valor_contrato and valor_contrato > disponible_total:
                            error_msg = f'Valor contrato ({valor_contrato}) excede disponible en CDPs ({disponible_total})'
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': error_msg
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'error',
                                'mensaje': error_msg,
                                'numero_rp': None
                            })
                            continue
                    
                        # ====== PROCESAR FECHAS ======
                        def parse_fecha(valor_fecha):
                            if isinstance(valor_fecha, date):
                                return valor_fecha
                            if isinstance(valor_fecha, datetime):
                                return valor_fecha.date()
                            if isinstance(valor_fecha, str):
                                return datetime.strptime(valor_fecha, '%Y-%m-%d').date()
                            raise ValueError(f"Formato de fecha inválido: {valor_fecha}")
                    
                        # Las fechas son opcionales para gastos no contractuales (TP1-TP5)
                        # Pero REQUERIDAS para contratos (C1-C12) - ya validadas arriba
                        fecha_inicio = None
                        fecha_fin = None
                    
                        if datos.get('fecha_inicio_contrato') and datos.get('fecha_fin_contrato'):
                            try:
                                fecha_inicio = parse_fecha(datos['fecha_inicio_contrato'])
                                fecha_fin = parse_fecha(datos['fecha_fin_contrato'])
                            
                                if fecha_fin <= fecha_inicio:
                                    error_msg = 'La fecha de fin debe ser posterior a la fecha de inicio'
                                    resultados['errores'].append({
                                        'fila': row_num,
                                        'error': error_msg
                                    })
                                    resultados['detalles'].append({
                                        'fila': row_num,
                                        'estado': 'error',
                                        'mensaje': error_msg,
                                        'numero_rp': None
                                    })
                                    continue
                                
                                # Validar vigencia fiscal
                                if fecha_inicio.year != vigencia_fiscal and fecha_fin.year != vigencia_fiscal:
                                    resultados['advertencias'].append({
                                        'fila': row_num,
                                        'advertencia': f'Las fechas del contrato no corresponden a la vigencia fiscal {vigencia_fiscal}'
                                    })
                            except Exception as e:
                                error_msg = f'Error en formato de fechas: {str(e)}'
                                resultados['errores'].append({
                                    'fila': row_num,
                                    'error': error_msg
                                })
                                resultados['detalles'].append({
                                    'fila': row_num,
                                    'estado': 'error',
                                    'mensaje': error_msg,
                                    'numero_rp': None
                                })
                                continue
                        elif es_contractual:
                            # Para contratos (C1-C12), las fechas son obligatorias (ya validadas arriba en campos_requeridos)
                            error_msg = 'Las fechas de inicio y fin son obligatorias para contratos (C1-C12)'
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': error_msg
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'error',
                                'mensaje': error_msg,
                                'numero_rp': None
                            })
                            continue
                        else:
                            # Para gastos no contractuales sin fechas, usar el mes actual
                            # o el mes correspondiente a la vigencia fiscal
                            hoy = date.today()
                            if hoy.year == vigencia_fiscal:
                                # Usar mes actual
                                fecha_inicio = date(vigencia_fiscal, hoy.month, 1)
                                # Último día del mes
                                if hoy.month == 12:
                                    fecha_fin = date(vigencia_fiscal, 12, 31)
                                else:
                                    fecha_fin = date(vigencia_fiscal, hoy.month + 1, 1) - timedelta(days=1)
                            else:
                                # Si no estamos en la vigencia fiscal, usar enero
                                fecha_inicio = date(vigencia_fiscal, 1, 1)
                                fecha_fin = date(vigencia_fiscal, 1, 31)
                        
                            resultados['advertencias'].append({
                                'fila': row_num,
                                'advertencia': f'Sin fechas especificadas. Se asignó período: {fecha_inicio} a {fecha_fin}'
                            })
                    
                        # ====== PROCESAR DATOS DE CRONOGRAMA ======
                        modalidad_pago = str(datos.get('modalidad_pago', 'MENSUAL') or 'MENSUAL').upper()
                        if modalidad_pago not in ['MENSUAL', 'BIMESTRAL', 'TRIMESTRAL', 'SEMESTRAL', 'UNICO']:
                            modalidad_pago = 'MENSUAL'
                    
                        # Calcular duración en meses
                        duracion_meses = datos.get('duracion_meses')
                        if duracion_meses:
                            try:
                                duracion_meses = int(duracion_meses)
                            except (ValueError, TypeError):
                                duracion_meses = None
                    
                        if not duracion_meses:
                            # Calcular de las fechas
                            delta = relativedelta(fecha_fin, fecha_inicio)
                            duracion_meses = delta.years * 12 + delta.months + (1 if delta.days > 0 else 0)
                            duracion_meses = max(1, duracion_meses)
                    
                        # Procesar anticipo (solo para contratos, no para gastos no contractuales)
                        tiene_anticipo = False
                        porcentaje_anticipo = 0
                        if es_contractual:
                            tiene_anticipo = str(datos.get('tiene_anticipo', 'NO') or 'NO').upper() == 'SI'
                            if tiene_anticipo:
                                try:
                                    porcentaje_anticipo = float(datos.get('porcentaje_anticipo', 0) or 0)
                                    porcentaje_anticipo = min(50, max(0, porcentaje_anticipo))  # Máx 50%
                                except (ValueError, TypeError):
                                    porcentaje_anticipo = 0
                    
                        # ====== OBTENER TIPO_CONTRATO (puede ser opcional) ======
                        tipo_contrato = str(datos.get('tipo_contrato', '') or '').strip().upper() if datos.get('tipo_contrato') else None
                    
                        # ====== DETERMINAR ES_NOMINA ======
                        # Automáticamente verdadero para TP1 (nómina) y TP2 (seguridad social)
                        es_nomina = tipo_pago in ['TP1', 'TP2']
                        # También verificar si el usuario lo marcó explícitamente
                        if str(datos.get('es_nomina', 'NO') or 'NO').upper() == 'SI':
                            es_nomina = True
                        # También por tipo_contrato si se proporcionó
                        if tipo_contrato and tipo_contrato in ['NOMINA', 'SEGURIDAD_SOCIAL']:
                            es_nomina = True
                    
                        # ====== DETERMINAR MODALIDAD DE PAGO PARA NO CONTRACTUALES ======
                        # Para gastos no contractuales sin fechas o de un solo mes, usar UNICO
                        if es_no_contractual and duracion_meses <= 1:
                            modalidad_pago = 'UNICO'
                    
                        # ====== CREAR RP EN TRANSACCIÓN ======
                        with transaction.atomic():
                            # Procesar número de contrato
                            numero_contrato = str(datos.get('numero_contrato', '') or '').strip() if datos.get('numero_contrato') else None
                        
                            # Para gastos NO contractuales (TP1-TP5), numero_contrato es OPCIONAL
                            # Para contratos (C1-C12), ya se validó que sea requerido arriba
                            if es_contractual and not numero_contrato:
                                # Para contratos, autogenerar si no se proporcionó (aunque debería ser requerido)
                                if tipo_contrato:
                                    tipo_codigo = tipo_contrato[:3].upper()
                                else:
                                    tipo_codigo = 'CON'
                                # Obtener el siguiente número secuencial
                                ultimo_rp = RegistroPresupuestal.objects.filter(
                                    empresa=user_empresa,
                                    vigencia_fiscal=vigencia_fiscal,
                                    numero_contrato__startswith=f'{tipo_codigo}-{vigencia_fiscal}'
                                ).order_by('-numero_contrato').first()
                            
                                if ultimo_rp:
                                    # Extraer el número secuencial del último contrato
                                    try:
                                        ultimo_numero = int(ultimo_rp.numero_contrato.split('-')[-1])
                                        siguiente = ultimo_numero + 1
                                    except (ValueError, IndexError):
                                        siguiente = 1
                                else:
                                    siguiente = 1
                            
                                numero_contrato = f'{tipo_codigo}-{vigencia_fiscal}-{siguiente:04d}'
                        
                            # Preparar datos del RP
                            rp_data = {
                                'empresa': user_empresa,
                                'vigencia_fiscal': vigencia_fiscal,
                                'numero_contrato': numero_contrato,
                                'objeto_contrato': str(datos['objeto_contrato']).strip(),
                                'tipo_contrato': tipo_contrato,
                                'tipo_compromiso': 'NO_CONTRACTUAL' if es_no_contractual else 'CONTRACTUAL',
                                'valor_contrato': valor_contrato,
                                'valor_cdp_total': valor_cdp_total,
                                'beneficiario': beneficiario,
                                'tipo_pago': str(datos['tipo_pago']).strip().upper(),
                                'fuente_financiacion': str(datos['fuente_financiacion']).strip().upper(),
                                'es_nomina': es_nomina,
                                'fecha_inicio_contrato': fecha_inicio,
                                'fecha_fin_contrato': fecha_fin,
                                'tiene_cronograma': True,
                                'observaciones': str(datos.get('observaciones', '') or ''),
                                'created_by': request.user,
                            }

                            # Modalidad de selección solo para contratos
                            if not es_no_contractual:
                                rp_data['modalidad_seleccion'] = str(datos['modalidad_seleccion']).strip().upper()
                        
                            # Crear el RP
                            rp = RegistroPresupuestal.objects.create(**rp_data)
                        
                            # Crear detalles de CDPs y almacenar los valores comprometidos
                            detalles_cdp_creados = []
                            for cdp in cdps:
                                # Calcular proporción del valor por CDP
                                proporcion = cdp.valor_total / valor_cdp_total if valor_cdp_total > 0 else Decimal('1')
                                valor_comprometido = min(
                                    valor_contrato * proporcion,
                                    cdp.disponible
                                )
                            
                                detalle = RPDetalleCDP.objects.create(
                                    rp=rp,
                                    cdp=cdp,
                                    valor_comprometido=valor_comprometido,
                                    valor_disponible_cdp=cdp.disponible,
                                    created_by=request.user,
                                )
                                detalles_cdp_creados.append(detalle)
                        
                            # 🆕 CREAR DETALLES DE RUBROS: Heredar de los CDPs
                            rubros_consolidados = {}  # {rubro_id: {'rubro': obj, 'valor': Decimal}}
                        
                            for detalle_cdp_rp in detalles_cdp_creados:
                                cdp = detalle_cdp_rp.cdp
                                valor_comprometido_cdp = detalle_cdp_rp.valor_comprometido
                                valor_total_cdp = cdp.valor_total
                            
                                # Calcular proporción de uso del CDP
                                proporcion_uso_cdp = valor_comprometido_cdp / valor_total_cdp if valor_total_cdp > 0 else Decimal('1')
                            
                                # Obtener detalles de rubros del CDP y usar sus valores directamente
                                for detalle_cdp in cdp.detalles.all():
                                    rubro_id = detalle_cdp.rubro_presupuestal.id
                                
                                    # USAR EL VALOR DEL DETALLE DEL CDP, aplicando la proporción si es necesario
                                    # Si el CDP se usa al 100%, usar el valor exacto del detalle
                                    # Si se usa parcialmente, aplicar proporción
                                    if proporcion_uso_cdp == Decimal('1'):
                                        valor_rubro = detalle_cdp.valor
                                    else:
                                        valor_rubro = (detalle_cdp.valor * proporcion_uso_cdp).quantize(Decimal('0.01'))
                                
                                    if rubro_id in rubros_consolidados:
                                        rubros_consolidados[rubro_id]['valor'] += valor_rubro
                                    else:
                                        rubros_consolidados[rubro_id] = {
                                            'rubro': detalle_cdp.rubro_presupuestal,
                                            'valor': valor_rubro
                                        }
                        
                            # Crear registros de RPDetalleRubro (solo si el valor es > 0)
                            for rubro_id, datos_rubro in rubros_consolidados.items():
                                # Redondear valor final a 2 decimales
                                valor_final = datos_rubro['valor'].quantize(Decimal('0.01'))
                            
                                # Solo crear si el valor es mayor a 0
                                if valor_final > 0:
                                    # Calcular porcentaje con precisión limitada
                                    porcentaje = (valor_final / valor_contrato * 100) if valor_contrato > 0 else Decimal('0')
                                    porcentaje = porcentaje.quantize(Decimal('0.01'))
                                
                                    RPDetalleRubro.objects.create(
                                        rp=rp,
                                        rubro_presupuestal=datos_rubro['rubro'],
                                        valor=valor_final,
                                        porcentaje=porcentaje,
                                        created_by=request.user
                                    )
                        
                            # ====== GENERAR CRONOGRAMA DE PAGOS INTELIGENTE ======
                            # Calcular valor del anticipo a partir del porcentaje
                            valor_anticipo_calculado = Decimal(str(valor_contrato * Decimal(str(porcentaje_anticipo)) / 100)) if tiene_anticipo else Decimal('0')
                        
                            # Obtener configuración de días laborales
                            config_dias = config_empresa.get('dias_laborales', None) if config_empresa else None
                            dia_inicio_rango = config_empresa.get('dia_inicio_rango_pago', 25) if config_empresa else 25
                            dia_fin_rango = config_empresa.get('dia_fin_rango_pago', 30) if config_empresa else 30
                        
                            cuotas = generar_cronograma_inteligente(
                                fecha_contrato=fecha_inicio,
                                duracion_meses=duracion_meses,
                                valor_total=valor_contrato,
                                vigencia_fiscal=vigencia_fiscal,
                                modalidad_pago=modalidad_pago,
                                tiene_anticipo=tiene_anticipo,
                                valor_anticipo=valor_anticipo_calculado,
                                config_dias_laborales=config_dias,
                                dia_inicio_rango_pago=dia_inicio_rango,
                                dia_fin_rango_pago=dia_fin_rango
                            )
                        
                            # Crear registros de CronogramaPago
                            for cuota in cuotas:
                                CronogramaPago.objects.create(
                                    rp=rp,
                                    numero_cuota=cuota['numero_cuota'],
                                    valor_cuota=Decimal(str(cuota['valor_cuota'])),
                                    porcentaje_cuota=Decimal(str(cuota['porcentaje_cuota'])),
                                    descripcion=cuota.get('descripcion', f'Cuota {cuota["numero_cuota"]}'),
                                    fecha_pago_programada=cuota['fecha_pago'],
                                    estado='PLANIFICADO',
                                    config_dias_laborales_snapshot=config_empresa,
                                    created_by=request.user,
                                )
                        
                            # ====== EXPEDIR RP (con fecha personalizada o automática) ======
                            # Prioridad: fecha_expedicion del Excel > expedir_auto > BORRADOR
                            fecha_expedicion_proporcionada = None
                            if datos.get('fecha_expedicion'):
                                try:
                                    fecha_expedicion_proporcionada = parse_fecha(datos['fecha_expedicion'])
                                except Exception as e:
                                    # Si la fecha es inválida, registrar advertencia pero continuar
                                    resultados['advertencias'].append({
                                        'fila': row_num,
                                        'advertencia': f'Fecha de expedición inválida ({datos["fecha_expedicion"]}), se usará fecha actual'
                                    })
                        
                            # Determinar si debe expedirse
                            debe_expedir = fecha_expedicion_proporcionada is not None or expedir_auto
                        
                            if debe_expedir:
                                rp.estado = 'EXPEDIDO'
                                # Usar fecha proporcionada o fecha actual
                                rp.fecha_expedicion = fecha_expedicion_proporcionada or timezone.now().date()
                                rp.save()
                            
                                # COMPROMISO DE RUBROS: Cuando se expide el RP, 
                                # se afectan los rubros presupuestales
                                for detalle_rubro in rp.detalles_rubro.all():
                                    rubro = detalle_rubro.rubro_presupuestal
                                    # El RP compromete el valor contra el rubro
                                    rubro.ejecutado += detalle_rubro.valor
                                    rubro.disponible -= detalle_rubro.valor
                                    rubro.save(update_fields=['ejecutado', 'disponible', 'updated_at'])
                        
                            resultados['importados'] += 1
                            resultados['rps_creados'].append({
                                'fila': row_num,
                                'numero_rp': rp.numero_rp,
                                'numero_contrato': rp.numero_contrato,
                                'beneficiario': beneficiario.nombre_completo,
                                'valor': m2(valor_contrato),
                                'cuotas_generadas': len(cuotas),
                                'estado': rp.estado
                            })
                            resultados['detalles'].append({
                                'fila': row_num,
                                'estado': 'exitoso',
                                'mensaje': f'RP {rp.numero_rp} creado exitosamente ({len(cuotas)} cuotas generadas)',
                                'numero_rp': rp.numero_rp
                            })
                    
                    except Exception as e:
                        traceback.print_exc()
                        error_msg = str(e)
                        resultados['errores'].append({
                            'fila': row_num,
                            'error': error_msg
                        })
                        resultados['detalles'].append({
                            'fila': row_num,
                            'estado': 'error',
                            'mensaje': error_msg,
                            'numero_rp': None
                        })

                # ========================================
                # VERIFICACIÓN CRÍTICA: Si hay errores, provocar rollback
                # Política ESTRICTA: TODO o NADA para mantener integridad
                # ========================================
                if resultados['errores']:
                    total_errores = len(resultados['errores'])
                    primer_error = resultados['errores'][0]
                    mensaje_rollback = (
                        f"⚠️ IMPORTACIÓN CANCELADA - Se encontraron {total_errores} error(es).\n\n"
                        f"No se ha guardado ningún registro para mantener la integridad de los datos.\n"
                        f"Por favor corrija todos los errores y elimine las filas vacías del archivo Excel.\n\n"
                        f"Primer error detectado:\n"
                        f"→ Fila {primer_error['fila']}: {primer_error['error']}"
                    )
                    raise ValidationError(mensaje_rollback)

            # Preparar respuesta en formato esperado por frontend
            respuesta = {
                'total': resultados['total_procesados'],
                'exitosos': resultados['importados'],
                'errores': len(resultados['errores']),
                'omitidos': resultados['omitidos'],
                'detalles': resultados['detalles'],
                # También incluir información adicional para debugging
                'rps_creados': resultados['rps_creados'],
                'lista_errores': resultados['errores'],
                'advertencias': resultados['advertencias'],
                'resumen': {
                    'total_filas': resultados['total_procesados'],
                    'importados_exitosamente': resultados['importados'],
                    'con_errores': len(resultados['errores']),
                    'omitidos_vacios': resultados['omitidos'],
                    'advertencias': len(resultados['advertencias'])
                }
            }
            
            return Response(respuesta, status=status.HTTP_200_OK)
            
        except Exception as e:
            traceback.print_exc()
            return Response(
                {'error': f'Error al importar archivo: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'], url_path='descargar_plantilla')
    def descargar_plantilla(self, request):
        """
        Descargar plantilla Excel para importación de RPs con cronograma inteligente
        
        GET /api/v1/registros-presupuestales/descargar_plantilla/?vigencia_fiscal=2025
        """
        user_empresa = get_user_empresa(request)
        from apps.comun.utils.empresa_context import get_vigencia_activa
        vigencia_param = request.query_params.get('vigencia_fiscal')
        if vigencia_param and vigencia_param.isdigit():
            vigencia_fiscal = int(vigencia_param)
        else:
            vigencia_fiscal = get_vigencia_activa(request)
            if vigencia_fiscal is None:
                from apps.comun.models import VigenciaFiscal
                vig = VigenciaFiscal.objects.filter(empresa=user_empresa).order_by('-anio').first()
                vigencia_fiscal = vig.anio if vig else 0
        
        if not user_empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
            from openpyxl.worksheet.datavalidation import DataValidation
            from openpyxl.comments import Comment
            
            # Crear workbook
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Plantilla RPs"
            
            # Estilos
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            required_fill = PatternFill(start_color="FFE699", end_color="FFE699", fill_type="solid")
            optional_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            # Encabezados - soporta contratos y gastos no contractuales
            # Definición extendida: (nombre_campo, es_requerido, tooltip, comentario_detallado)
            encabezados = [
                # Campos requeridos
                ('numero_contrato', False, 'Solo para contratos (dejar vacío para gastos no contractuales)',
                 'Número identificador del contrato.\n\nREQUERIDO SOLO PARA CONTRATOS (C1-C12):\n• Contratos: CT-2025-001, CTO-2025-123\n\nOPCIONAL PARA GASTOS NO CONTRACTUALES (TP1-TP5):\n• Nómina (TP1), Seguridad Social (TP2), etc.\n• Dejar en blanco para estos tipos de pago'),
                
                ('objeto_contrato', True, 'REQUERIDO para todos los tipos',
                 'Descripción detallada del objeto del contrato o concepto del gasto.\n\nREQUERIDO para TODOS (C1-C12 y TP1-TP5)\n\nEjemplos Contratos:\n• "Prestación de servicios profesionales..."\n• "Consultoría para..."\n\nEjemplos Gastos No Contractuales:\n• "Pago de nómina enero 2025"\n• "Aportes seguridad social enero 2025"\n• "Pago servicios públicos enero 2025"'),
                
                ('tipo_contrato', False, 'Requerido para C1-C12, opcional para TP1-TP5',
                 'Tipo de contrato o gasto.\n\nREQUERIDO para contratos (C1-C12)\nOPCIONAL para gastos no contractuales (TP1-TP5)\n\nContratos:\n• PRESTACION_SERVICIOS\n• CONSULTORIA\n• OBRA_PUBLICA\n• SUMINISTRO\n\nGastos No Contractuales:\n• NOMINA\n• SEGURIDAD_SOCIAL\n• SERVICIOS_PUBLICOS\n• TRANSFERENCIAS'),
                
                ('modalidad_seleccion', False, 'Requerido para C1-C12, dejar vacío para TP1-TP5',
                 'Modalidad de selección del contrato.\n\nREQUERIDO para contratos (C1-C12)\nDEJAR EN BLANCO para gastos no contractuales (TP1-TP5)\n\nOpciones (solo contratos):\n• LICITACION_PUBLICA\n• SELECCION_ABREVIADA\n• CONCURSO_MERITOS\n• CONTRATACION_DIRECTA\n• MINIMA_CUANTIA\n• SUBASTA_INVERSA\n• REGIMEN_ESPECIAL\n• OTRA_MODALIDAD (para contratos con modalidades no estándar)'),
                
                ('valor_contrato', True, 'REQUERIDO para todos los tipos',
                 'Valor total del contrato o gasto.\n\nREQUERIDO para TODOS (C1-C12 y TP1-TP5)\n\nFormato: número sin separadores\nEjemplo: 5874967\n\nNo use puntos ni comas como separadores.\nEl valor no puede exceder el disponible del CDP.\n\nPara gastos no contractuales:\n• Nómina: salario + prestaciones\n• Seguridad social: aportes totales\n• Servicios públicos: monto a pagar'),
                
                ('cdp_numero', True, 'Número del CDP (múltiples separados por comas)',
                 'Número del CDP que respalda este gasto.\n\nEjemplos:\n• Un CDP: CDP-2025-001\n• Múltiples: CDP-2025-001,CDP-2025-002\n\nEl CDP debe estar certificado y con saldo disponible.'),
                
                ('beneficiario_identificacion', True, 'Identificación del beneficiario',
                 'Número de identificación del beneficiario.\n\nFormato según tipo:\n• CC: 1234567890\n• NIT: 900123456-1\n• CE: CE-123456\n\nEl beneficiario debe estar activo en el sistema.'),
                
                ('tipo_pago', True, 'TP1-TP5 o C1-C12',
                 'Código de tipo de pago según Contraloría.\n\nPagos No Contractuales:\n• TP1: Nómina\n• TP2: Seguridad Social\n• TP3-TP5: Otros\n\nPagos Contractuales:\n• C1-C12: Por mes del año'),
                
                ('fuente_financiacion', True, 'FF1-FF11',
                 'Fuente de financiación según Contraloría.\n\nEjemplos:\n• FF1: Ingresos Corrientes\n• FF2: Recursos de Capital\n• FF3-FF11: Otras fuentes\n\nDebe coincidir con la fuente del CDP.'),
                
                ('fecha_inicio_contrato', False, 'Requerido para C1-C12, opcional para TP1-TP5',
                 'Fecha de inicio del contrato.\n\nREQUERIDO para contratos (C1-C12)\nOPCIONAL para gastos no contractuales (TP1-TP5)\n\nFormato: YYYY-MM-DD\nEjemplo: 2025-01-15\n\nPara nómina mensual: primer día del mes\nPara contratos: fecha de firma'),
                
                ('fecha_fin_contrato', False, 'Requerido para C1-C12, opcional para TP1-TP5',
                 'Fecha de terminación del contrato.\n\nREQUERIDO para contratos (C1-C12)\nOPCIONAL para gastos no contractuales (TP1-TP5)\n\nFormato: YYYY-MM-DD\nEjemplo: 2025-12-31\n\nPara nómina mensual: último día del mes\nPara contratos: fecha de vencimiento'),
                
                # Campos de cronograma inteligente
                ('modalidad_pago', False, 'MENSUAL, BIMESTRAL, TRIMESTRAL, SEMESTRAL, UNICO',
                 'Frecuencia de los pagos del contrato.\n\nOpciones:\n• MENSUAL: Pagos mensuales\n• BIMESTRAL: Cada 2 meses\n• TRIMESTRAL: Cada 3 meses\n• SEMESTRAL: Cada 6 meses\n• UNICO: Pago único\n\nPor defecto: MENSUAL'),
                
                ('duracion_meses', False, 'Número de meses (si aplica)',
                 'Duración del contrato en meses.\n\nEjemplos:\n• 1: Un mes\n• 12: Un año\n• 4: Cuatro meses\n\nSi no se especifica, se calcula automáticamente de las fechas.'),
                
                ('tiene_anticipo', False, 'SI o NO',
                 'Indica si el contrato tiene anticipo.\n\nOpciones:\n• SI: Con anticipo\n• NO: Sin anticipo\n\nSolo aplica para contratos, no para nómina.'),
                
                ('porcentaje_anticipo', False, '0-50% (porcentaje del anticipo)',
                 'Porcentaje del valor total que se paga como anticipo.\n\nRango: 0-50%\nEjemplo: 30 (para 30%)\n\nMáximo legal: 50%\nSolo si tiene_anticipo = SI'),
                
                # Opcionales
                ('es_nomina', False, 'SI para nómina/seguridad social, NO para otros',
                 'Identifica si es un gasto de nómina.\n\nOpciones:\n• SI: Nómina o seguridad social\n• NO: Otros gastos\n\nSe marca automáticamente para tipos NOMINA y SEGURIDAD_SOCIAL.'),
                
                ('observaciones', False, 'Notas adicionales',
                 'Observaciones o notas adicionales sobre el RP.\n\nEjemplo:\n"Contrato iniciado mediante acta de inicio..."\n"Pago correspondiente al mes de enero..."'),
                
                ('fecha_expedicion', False, 'Fecha de expedición (YYYY-MM-DD) - Opcional',
                 'Fecha en que se expidió el RP.\n\nFormato: YYYY-MM-DD\nEjemplo: 2025-01-20\n\nSi se proporciona:\n• El RP se creará en estado EXPEDIDO con esta fecha\n• Ignora el parámetro expedir_automaticamente\n\nSi se deja vacío:\n• Depende de expedir_automaticamente\n• true: Expide con fecha actual\n• false: Queda en BORRADOR'),
            ]
            
            for col, (header, es_requerido, tooltip, comentario) in enumerate(encabezados, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center', wrap_text=True)
                cell.border = border
                ws.column_dimensions[get_column_letter(col)].width = 22
                
                # Agregar comentario detallado al encabezado
                cell.comment = Comment(comentario, "Sistema Gesprecon")
                
                # Fila 2: indicador de requerido y tooltip
                indicator_cell = ws.cell(row=2, column=col, value='REQUERIDO' if es_requerido else 'Opcional')
                indicator_cell.fill = required_fill if es_requerido else optional_fill
                indicator_cell.alignment = Alignment(horizontal='center')
                indicator_cell.border = border
                
                # Fila 3: descripción/tooltip
                desc_cell = ws.cell(row=3, column=col, value=tooltip)
                desc_cell.alignment = Alignment(horizontal='center', wrap_text=True)
                desc_cell.border = border
            
            # ============================================
            # EJEMPLOS - Basados en importaciones reales exitosas
            # ============================================
            ejemplos_data = [
                # ===== EJEMPLO 1: NÓMINA (TP1) - Campos mínimos requeridos =====
                {
                    'numero_contrato': None,  # OPCIONAL para TP1-TP5
                    'objeto_contrato': 'NOMINA PERSONERO MUNICIPAL DE ALBAN ENERO 2025',
                    'tipo_contrato': None,  # OPCIONAL para TP1-TP5
                    'modalidad_seleccion': None,  # No aplica para TP1-TP5
                    'valor_contrato': 5874967,  # REQUERIDO
                    'cdp_numero': 'CDP-2025-0003',  # REQUERIDO
                    'beneficiario_identificacion': '1081594227',  # REQUERIDO
                    'fecha_inicio_contrato': None,  # OPCIONAL
                    'fecha_fin_contrato': None,  # OPCIONAL
                    'tipo_pago': 'TP1',  # REQUERIDO
                    'fuente_financiacion': 'FF1',  # REQUERIDO
                    'modalidad_pago': None,
                    'duracion_meses': None,
                    'tiene_anticipo': None,
                    'porcentaje_anticipo': None,
                    'es_nomina': None,
                    'observaciones': 'Ejemplo TP1 - Solo campos requeridos',
                    'fecha_expedicion': None
                },
                # ===== EJEMPLO 2: SEGURIDAD SOCIAL (TP2) =====
                {
                    'numero_contrato': None,
                    'objeto_contrato': 'PAGO SEGURIDAD SOCIAL FUNCIONARIOS PERSONERIA ENERO 2025',
                    'tipo_contrato': None,
                    'modalidad_seleccion': None,
                    'valor_contrato': 2413338,
                    'cdp_numero': 'CDP-2025-0007',
                    'beneficiario_identificacion': '900319291-2',
                    'fecha_inicio_contrato': None,
                    'fecha_fin_contrato': None,
                    'tipo_pago': 'TP2',
                    'fuente_financiacion': 'FF1',
                    'modalidad_pago': None,
                    'duracion_meses': None,
                    'tiene_anticipo': None,
                    'porcentaje_anticipo': None,
                    'es_nomina': None,
                    'observaciones': 'Ejemplo TP2 - Seguridad social',
                    'fecha_expedicion': None
                },
                # ===== EJEMPLO 3: RIESGOS LABORALES (TP2) =====
                {
                    'numero_contrato': None,
                    'objeto_contrato': 'PAGO DE ASEGURADORA DE RIESGOS LABORALES ESTUDIANTES ENERO 2025',
                    'tipo_contrato': None,
                    'modalidad_seleccion': None,
                    'valor_contrato': 15000,
                    'cdp_numero': 'CDP-2025-0006',
                    'beneficiario_identificacion': '900319291-2',
                    'fecha_inicio_contrato': None,
                    'fecha_fin_contrato': None,
                    'tipo_pago': 'TP2',
                    'fuente_financiacion': 'FF1',
                    'modalidad_pago': None,
                    'duracion_meses': None,
                    'tiene_anticipo': None,
                    'porcentaje_anticipo': None,
                    'es_nomina': None,
                    'observaciones': 'Ejemplo TP2 - Riesgos laborales',
                    'fecha_expedicion': None
                },
                # ===== EJEMPLO 4: GASTOS FINANCIEROS (C12 - CONTRACTUAL) =====
                {
                    'numero_contrato': 'ND-001',  # REQUERIDO para C1-C12
                    'objeto_contrato': 'GASTOS FINANCIEROS ENERO 2025 - GMF Y OTROS',
                    'tipo_contrato': 'TRANSFERENCIAS',  # REQUERIDO para C1-C12
                    'modalidad_seleccion': 'CONTRATACION_DIRECTA',  # REQUERIDO para C1-C12
                    'valor_contrato': 120701,
                    'cdp_numero': 'CDP-2025-0008',
                    'beneficiario_identificacion': '800037800-8',
                    'fecha_inicio_contrato': '2025-01-01',  # REQUERIDO para C1-C12
                    'fecha_fin_contrato': '2025-01-31',  # REQUERIDO para C1-C12
                    'tipo_pago': 'C12',
                    'fuente_financiacion': 'FF1',
                    'modalidad_pago': 'UNICO',
                    'duracion_meses': 1,
                    'tiene_anticipo': 'NO',
                    'porcentaje_anticipo': 0,
                    'es_nomina': 'NO',
                    'observaciones': 'Ejemplo C12 - Gastos financieros contractuales',
                    'fecha_expedicion': None
                },
                # ===== EJEMPLO 5: CONTRATO ANUAL (C1) - Todos los campos contractuales =====
                {
                    'numero_contrato': 'CD-2025-001',  # REQUERIDO para C1-C12
                    'objeto_contrato': 'PRESTACION DE SERVICIOS PROFESIONALES PARA LA PERSONERIA MUNICIPAL',
                    'tipo_contrato': 'PRESTACION_SERVICIOS',  # REQUERIDO para C1-C12
                    'modalidad_seleccion': 'CONTRATACION_DIRECTA',  # REQUERIDO para C1-C12
                    'valor_contrato': 19200000,
                    'cdp_numero': 'CDP-2025-0001',
                    'beneficiario_identificacion': '1193517183',
                    'fecha_inicio_contrato': '2025-01-01',  # REQUERIDO para C1-C12
                    'fecha_fin_contrato': '2025-12-31',  # REQUERIDO para C1-C12
                    'tipo_pago': 'C1',
                    'fuente_financiacion': 'FF1',
                    'modalidad_pago': 'MENSUAL',  # OPCIONAL - genera cuotas mensuales
                    'duracion_meses': 12,  # OPCIONAL - calculado de fechas
                    'tiene_anticipo': 'NO',
                    'porcentaje_anticipo': 0,
                    'es_nomina': 'NO',
                    'observaciones': 'Ejemplo C1 - Contrato anual sin anticipo',
                    'fecha_expedicion': None
                },
                # ===== EJEMPLO 6: CONTRATO CON ANTICIPO (C1) =====
                {
                    'numero_contrato': 'CD-2025-002',
                    'objeto_contrato': 'CONSULTORIA PARA MEJORAMIENTO DE PROCESOS ADMINISTRATIVOS',
                    'tipo_contrato': 'CONSULTORIA',
                    'modalidad_seleccion': 'MINIMA_CUANTIA',  # Nueva modalidad de ejemplo
                    'valor_contrato': 8541000,
                    'cdp_numero': 'CDP-2025-0002',
                    'beneficiario_identificacion': '1193517183',
                    'fecha_inicio_contrato': '2025-02-01',
                    'fecha_fin_contrato': '2025-05-31',
                    'tipo_pago': 'C1',
                    'fuente_financiacion': 'FF1',
                    'modalidad_pago': 'ANTICIPO_SALDOS',  # OPCIONAL - genera anticipo + saldos
                    'duracion_meses': 4,
                    'tiene_anticipo': 'SI',  # OPCIONAL
                    'porcentaje_anticipo': 30,  # OPCIONAL - 30% de anticipo
                    'es_nomina': 'NO',
                    'observaciones': 'Ejemplo C1 - Contrato con anticipo del 30%',
                    'fecha_expedicion': None
                }
            ]
            
            # Escribir ejemplos (empezando en fila 2)
            example_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
            
            for row_idx, ejemplo in enumerate(ejemplos_data, 2):
                for col_idx, (header, _, _, _) in enumerate(encabezados, 1):
                    valor = ejemplo.get(header)
                    cell = ws.cell(row=row_idx, column=col_idx, value=valor)
                    cell.fill = example_fill
                    cell.border = border
                    if header in ['valor_contrato', 'duracion_meses', 'porcentaje_anticipo']:
                        cell.alignment = Alignment(horizontal='right')
                    else:
                        cell.alignment = Alignment(horizontal='left')
            
            # Agregar nota sobre los ejemplos
            nota_cell = ws.cell(row=10, column=1)
            nota_cell.value = "EJEMPLOS DE REFERENCIA - Puede modificarlos o eliminarlos. Incluye TP1-TP5 (gastos no contractuales) y C1-C12 (contratos). Los datos nuevos van desde fila 11 en adelante."
            nota_cell.font = Font(bold=True, italic=True, color="FF0000")
            ws.merge_cells(start_row=10, start_column=1, end_row=10, end_column=len(encabezados))

            
            # Agregar validaciones de datos (desde fila 2 hasta 1000 para cubrir ejemplos y datos nuevos)
            # Validación para tipo_contrato (incluye contractuales y no contractuales)
            tipo_contrato_dv = DataValidation(
                type="list",
                formula1='"OBRA_PUBLICA,CONSULTORIA,PRESTACION_SERVICIOS,SUMINISTRO,CONCESION,INTERADMINISTRATIVO,CONVENIO_ASOCIACION,ARRENDAMIENTO,COMODATO,ENCARGO_FIDUCIARIO,FIDUCIA_PUBLICA,EMPRESTITO,NOMINA,SEGURIDAD_SOCIAL,SERVICIOS_PUBLICOS,TRANSFERENCIAS,SENTENCIAS,IMPUESTOS,GASTOS_GENERALES,OTRO_NO_CONTRACTUAL"',
                allow_blank=True
            )
            tipo_contrato_dv.error = 'Seleccione un tipo válido'
            tipo_contrato_dv.errorTitle = 'Tipo de contrato inválido'
            ws.add_data_validation(tipo_contrato_dv)
            tipo_contrato_dv.add('C4:C1000')
            
            # Validación para modalidad_seleccion
            modalidad_dv = DataValidation(
                type="list",
                formula1='"LICITACION_PUBLICA,SELECCION_ABREVIADA,CONCURSO_MERITOS,CONTRATACION_DIRECTA,MINIMA_CUANTIA,SUBASTA_INVERSA,REGIMEN_ESPECIAL,OTRA_MODALIDAD"',
                allow_blank=True
            )
            modalidad_dv.error = 'Seleccione una modalidad válida'
            ws.add_data_validation(modalidad_dv)
            modalidad_dv.add('D4:D1000')
            
            # Validación para modalidad_pago
            modalidad_pago_dv = DataValidation(
                type="list",
                formula1='"MENSUAL,BIMESTRAL,TRIMESTRAL,SEMESTRAL,UNICO,ANTICIPO_SALDOS"',
                allow_blank=True
            )
            modalidad_pago_dv.error = 'Seleccione una modalidad de pago válida'
            ws.add_data_validation(modalidad_pago_dv)
            modalidad_pago_dv.add('L4:L1000')
            
            # Validación para tiene_anticipo
            anticipo_dv = DataValidation(
                type="list",
                formula1='"SI,NO"',
                allow_blank=True
            )
            ws.add_data_validation(anticipo_dv)
            anticipo_dv.add('N4:N1000')
            
            # Validación para es_nomina
            nomina_dv = DataValidation(
                type="list",
                formula1='"SI,NO"',
                allow_blank=True
            )
            ws.add_data_validation(nomina_dv)
            nomina_dv.add('P4:P1000')

            
            # Agregar hoja con CDPs disponibles (resumen)
            ws_cdps = wb.create_sheet(title="CDPs Disponibles")
            
            cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
                empresa=user_empresa,
                vigencia_fiscal=vigencia_fiscal,
                estado='CERTIFICADO',
                activo=True
            ).prefetch_related('detalles', 'detalles__rubro_presupuestal')
            
            # Encabezados CDPs - ahora con info de rubros
            cdp_headers = [
                'numero_cdp', 
                'objeto_gasto', 
                'valor_total', 
                'disponible', 
                'comprometido',
                'fecha_expedicion', 
                'es_multirubro',
                'cantidad_rubros',
                'rubros_codigos'
            ]
            for col, header in enumerate(cdp_headers, 1):
                cell = ws_cdps.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.border = border
                ws_cdps.column_dimensions[get_column_letter(col)].width = 22
            
            # Datos CDPs con información de rubros
            for row, cdp in enumerate(cdps, 2):
                detalles = list(cdp.detalles.all())
                es_multirubro = len(detalles) > 1
                rubros_codigos = ', '.join([d.rubro_presupuestal.codigo_completo for d in detalles]) if detalles else 'Sin rubros'
                
                ws_cdps.cell(row=row, column=1, value=cdp.numero_cdp)
                ws_cdps.cell(row=row, column=2, value=cdp.objeto_gasto[:80] if cdp.objeto_gasto else '')
                ws_cdps.cell(row=row, column=3, value=m2(cdp.valor_total))
                ws_cdps.cell(row=row, column=4, value=m2(cdp.disponible))
                ws_cdps.cell(row=row, column=5, value=m2(cdp.valor_total - cdp.disponible))
                ws_cdps.cell(row=row, column=6, value=cdp.fecha_expedicion)
                ws_cdps.cell(row=row, column=7, value='SÍ' if es_multirubro else 'NO')
                ws_cdps.cell(row=row, column=8, value=len(detalles))
                ws_cdps.cell(row=row, column=9, value=rubros_codigos)
            
            # ======== NUEVA HOJA: Detalle de Rubros por CDP ========
            ws_rubros_cdp = wb.create_sheet(title="CDP Rubros Detalle")
            
            # Encabezados para detalle de rubros
            rubros_headers = [
                'numero_cdp',
                'rubro_codigo',
                'rubro_nombre',
                'valor_rubro',
                'porcentaje',
                'disponible_rubro',
                'fuente_financiacion',
                'centro_costos'
            ]
            for col, header in enumerate(rubros_headers, 1):
                cell = ws_rubros_cdp.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.border = border
                ws_rubros_cdp.column_dimensions[get_column_letter(col)].width = 22
            
            # Datos de rubros por CDP
            row_rubros = 2
            for cdp in cdps:
                for detalle in cdp.detalles.all():
                    ws_rubros_cdp.cell(row=row_rubros, column=1, value=cdp.numero_cdp)
                    ws_rubros_cdp.cell(row=row_rubros, column=2, value=detalle.rubro_presupuestal.codigo_completo)
                    ws_rubros_cdp.cell(row=row_rubros, column=3, value=detalle.rubro_presupuestal.nombre_cuenta[:50] if detalle.rubro_presupuestal.nombre_cuenta else '')
                    ws_rubros_cdp.cell(row=row_rubros, column=4, value=m2(detalle.valor))
                    ws_rubros_cdp.cell(row=row_rubros, column=5, value=m2(detalle.porcentaje))
                    # Calcular disponible del rubro proporcionalmente
                    disponible_rubro = (cdp.disponible * detalle.porcentaje / 100) if detalle.porcentaje > 0 else Decimal('0')
                    ws_rubros_cdp.cell(row=row_rubros, column=6, value=m2(disponible_rubro))
                    ws_rubros_cdp.cell(row=row_rubros, column=7, value=detalle.fuente_financiacion or '')
                    ws_rubros_cdp.cell(row=row_rubros, column=8, value=detalle.centro_costos or '')
                    row_rubros += 1
            
            # Agregar hoja con Beneficiarios activos
            ws_benef = wb.create_sheet(title="Beneficiarios")
            from apps.beneficiarios.models import Beneficiario
            
            beneficiarios = Beneficiario.objects.filter(
                empresa=user_empresa,
                estado='ACTIVO'
            )[:500]  # Limitar a 500 para no hacer muy grande el archivo
            
            benef_headers = ['identificacion', 'nombre_completo', 'tipo_beneficiario', 'email']
            for col, header in enumerate(benef_headers, 1):
                cell = ws_benef.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.border = border
                ws_benef.column_dimensions[get_column_letter(col)].width = 30
            
            for row, benef in enumerate(beneficiarios, 2):
                ws_benef.cell(row=row, column=1, value=benef.numero_identificacion)
                ws_benef.cell(row=row, column=2, value=benef.nombre_completo)
                ws_benef.cell(row=row, column=3, value=benef.tipo_beneficiario)
                ws_benef.cell(row=row, column=4, value=benef.email or '')
            
            # Agregar hoja con instrucciones completas
            ws_instrucciones = wb.create_sheet(title="Instrucciones")
            instrucciones = [
                "═══════════════════════════════════════════════════════════════════════════════",
                "PLANTILLA PARA IMPORTACIÓN DE REGISTROS PRESUPUESTALES (RPs)",
                f"Vigencia Fiscal: {vigencia_fiscal}",
                f"Empresa: {user_empresa.nombre if hasattr(user_empresa, 'nombre') else user_empresa}",
                "═══════════════════════════════════════════════════════════════════════════════",
                "",
                "INSTRUCCIONES GENERALES:",
                "───────────────────────────────────────────────────────────────────────────────",
                "1. Complete los datos en la hoja 'Plantilla RPs' a partir de la fila 2",
                "2. La fila 1 contiene los encabezados de las columnas",
                "3. Los campos en AMARILLO son obligatorios",
                "4. Los campos en VERDE son opcionales pero mejoran el cronograma de pagos",
                "",
                "CAMPOS REQUERIDOS:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• tipo_pago: SIEMPRE REQUERIDO - Clasifica el tipo de gasto",
                "  - TP1: Nómina",
                "  - TP2: Seguridad Social",
                "  - TP3-TP5: Otros gastos no contractuales",
                "  - C1-C12: Contratos (requieren todos los campos de contratación)",
                "",
                "PARA CONTRATOS (C1-C12) - TODOS LOS CAMPOS SON OBLIGATORIOS:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• numero_contrato: Número único del contrato (ej: CT-2025-001)",
                "• tipo_contrato: Tipo de contrato (OBRA_PUBLICA, CONSULTORIA, etc.)",
                "• modalidad_seleccion: Modalidad de selección del contrato",
                "• valor_contrato: Valor numérico sin separadores (ej: 4200000)",
                "• objeto_contrato: Descripción detallada del objeto del contrato",
                "• fecha_inicio_contrato: Formato YYYY-MM-DD (ej: 2025-01-15)",
                "• fecha_fin_contrato: Formato YYYY-MM-DD (ej: 2025-12-15)",
                "",
                "CAMPOS SIEMPRE REQUERIDOS (PARA TODOS - TP1-TP5 Y C1-C12):",
                "───────────────────────────────────────────────────────────────────────────────",
                "• cdp_numero: Número exacto del CDP o múltiples separados por comas",
                "• beneficiario_identificacion: Número de identificación del beneficiario",
                "• tipo_pago: TP1-TP5 para gastos no contractuales, C1-C12 para contratos",
                "• fuente_financiacion: FF1 a FF11",
                "• objeto_contrato: Descripción del contrato o concepto del gasto (REQUERIDO)",
                "• valor_contrato: Valor numérico sin separadores (REQUERIDO)",
                "",
                "CAMPOS OPCIONALES PARA GASTOS NO CONTRACTUALES (TP1-TP5):",
                "───────────────────────────────────────────────────────────────────────────────",
                "• numero_contrato: OPCIONAL - Puede dejarse en blanco",
                "• tipo_contrato: OPCIONAL - No es necesario especificar",
                "• modalidad_seleccion: OPCIONAL - No aplica para TP1-TP5",
                "• fecha_inicio_contrato: OPCIONAL",
                "• fecha_fin_contrato: OPCIONAL",
                "",
                "CAMPOS PARA CRONOGRAMA DE PAGOS INTELIGENTE:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• modalidad_pago: Frecuencia de pagos (MENSUAL, BIMESTRAL, TRIMESTRAL, SEMESTRAL, UNICO)",
                "  - Si no se especifica, se usa MENSUAL por defecto",
                "• duracion_meses: Duración del contrato en meses. Si no se especifica, se calcula de las fechas",
                "• tiene_anticipo: SI o NO. Indica si el contrato tiene anticipo",
                "• porcentaje_anticipo: 0-50. Porcentaje del anticipo sobre el valor total (máx 50%)",
                "",
                "REGLAS DEL CRONOGRAMA INTELIGENTE:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• Los pagos se programan entre el día 25 y 30 de cada mes (día laboral)",
                "• Se respetan los días festivos colombianos (Ley Emiliani)",
                "• Si el contrato inicia días 1-5 del mes: primer pago completo en ese mes",
                "• Si el contrato inicia después del día 5: primer pago proporcional",
                "• El cronograma NUNCA excede la vigencia fiscal (31 de diciembre)",
                "• Se usa la configuración de días laborales de su empresa",
                "",
                "TIPOS DE CONTRATO VÁLIDOS:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• OBRA_PUBLICA - Obras Públicas",
                "• CONSULTORIA - Consultoría",
                "• PRESTACION_SERVICIOS - Prestación de Servicios",
                "• SUMINISTRO - Suministro",
                "• CONCESION - Concesión",
                "• INTERADMINISTRATIVO - Interadministrativo",
                "• CONVENIO_ASOCIACION - Convenio de Asociación",
                "• ARRENDAMIENTO - Arrendamiento",
                "• COMODATO - Comodato",
                "• ENCARGO_FIDUCIARIO - Encargo Fiduciario",
                "• FIDUCIA_PUBLICA - Fiducia Pública",
                "• EMPRESTITO - Empréstito",
                "",
                "TIPOS DE GASTO NO CONTRACTUAL:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• NOMINA - Nómina y Salarios (sueldos, primas, bonificaciones)",
                "• SEGURIDAD_SOCIAL - Aportes a Salud, Pensión, ARL, Parafiscales",
                "• SERVICIOS_PUBLICOS - Agua, Luz, Teléfono, Internet, Gas",
                "• TRANSFERENCIAS - Transferencias a otras entidades",
                "• SENTENCIAS - Sentencias judiciales y Conciliaciones",
                "• IMPUESTOS - Impuestos, Tasas y Contribuciones",
                "• GASTOS_GENERALES - Otros gastos de funcionamiento",
                "• OTRO_NO_CONTRACTUAL - Otros gastos no contractuales",
                "",
                "EJEMPLO: GASTO NO CONTRACTUAL (Nómina TP1):",
                "───────────────────────────────────────────────────────────────────────────────",
                "• tipo_pago: TP1",
                "• cdp_numero: CDP-2025-003",
                "• beneficiario_identificacion: 1193517183",
                "• fuente_financiacion: FF1",
                "• objeto_contrato: NOMINA PERSONERO MUNICIPAL ENERO 2025 (REQUERIDO)",
                "• valor_contrato: 5874967 (REQUERIDO)",
                "• numero_contrato: [DEJAR EN BLANCO]",
                "• modalidad_seleccion: [DEJAR EN BLANCO]",
                "• tipo_contrato: Seleccione el tipo no contractual correspondiente",
                "• modalidad_seleccion: Déjelo en blanco (no aplica)",
                "• fecha_inicio/fin: Opcional. Para nómina puede ser el período del mes",
                "• es_nomina: Ponga SI para nómina y seguridad social",
                "• tipo_pago: Use TP1 (nómina), TP2 (seg. social), TP3-TP5 (otros gastos)",
                "• El beneficiario para nómina puede ser la empresa o el consolidado de empleados",
                "",
                "MODALIDADES DE SELECCIÓN (Solo para contratos):",
                "───────────────────────────────────────────────────────────────────────────────",
                "• LICITACION_PUBLICA - Licitación Pública",
                "• SELECCION_ABREVIADA - Selección Abreviada",
                "• CONCURSO_MERITOS - Concurso de Méritos",
                "• CONTRATACION_DIRECTA - Contratación Directa",
                "• MINIMA_CUANTIA - Mínima Cuantía",
                "• SUBASTA_INVERSA - Subasta Inversa",
                "• REGIMEN_ESPECIAL - Régimen Especial",
                "• (Dejar en blanco para gastos no contractuales)",
                "",
                "TIPOS DE PAGO (Contraloría):",
                "───────────────────────────────────────────────────────────────────────────────",
                "• TP1 a TP5: Tipos de pago estándar",
                "• C1 a C12: Códigos de pago por mes",
                "",
                "FUENTES DE FINANCIACIÓN:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• FF1 a FF11: Según códigos de Contraloría",
                "",
                "NOTAS IMPORTANTES:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• Consulte los CDPs disponibles en la hoja 'CDPs Disponibles'",
                "• Para CDPs multirubro, consulte la hoja 'CDP Rubros Detalle'",
                "• Consulte los beneficiarios activos en la hoja 'Beneficiarios'",
                "• El valor del contrato no puede exceder el valor disponible en el CDP",
                "• El beneficiario debe estar activo en el sistema",
                "• Los CDPs deben estar en estado CERTIFICADO",
                "",
                "MANEJO DE CDPs MULTIRUBRO:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• Un CDP puede tener múltiples rubros presupuestales (multirubro)",
                "• La columna 'es_multirubro' indica SI/NO si el CDP tiene múltiples rubros",
                "• La columna 'cantidad_rubros' muestra cuántos rubros tiene el CDP",
                "• La columna 'rubros_codigos' lista los códigos de rubros separados por comas",
                "• Para ver el detalle completo de cada rubro, consulte la hoja 'CDP Rubros Detalle'",
                "",
                "• IMPORTANTE: Al importar un RP con un CDP multirubro:",
                "  - El sistema utiliza TODO el valor disponible del CDP proporcionalmente",
                "  - Si necesita distribuir valores específicos por rubro, cree el RP manualmente",
                "  - Los rubros se distribuyen automáticamente según sus porcentajes originales",
                "",
                "ESTADO DE LOS RPs IMPORTADOS:",
                "───────────────────────────────────────────────────────────────────────────────",
                "• Por defecto, los RPs se crean en estado BORRADOR",
                "• Si envía el parámetro 'expedir_automaticamente=true' en la importación,",
                "  los RPs se crearán directamente en estado EXPEDIDO y se comprometerán los CDPs",
                "• Los estados posibles del RP son:",
                "  - BORRADOR: RP creado, pendiente de revisión y expedición",
                "  - EXPEDIDO: RP expedido, CDPs comprometidos, listo para generar obligaciones",
                "  - PARCIALMENTE_EJECUTADO: RP con algunas obligaciones generadas",
                "  - EJECUTADO: RP con todas las obligaciones generadas",
                "  - ANULADO: RP anulado, valores liberados",
                "",
                "FLUJO DE TRABAJO RECOMENDADO:",
                "───────────────────────────────────────────────────────────────────────────────",
                "1. Descargue esta plantilla con los CDPs disponibles actualizados",
                "2. Complete los datos de los RPs que desea crear",
                "3. Importe el archivo Excel (estado BORRADOR por defecto)",
                "4. Revise cada RP importado en el sistema",
                "5. Expida los RPs manualmente después de la revisión",
                "   (o use expedir_automaticamente=true si confía en los datos)",
            ]
            
            for row, texto in enumerate(instrucciones, 1):
                ws_instrucciones.cell(row=row, column=1, value=texto)
            
            ws_instrucciones.column_dimensions['A'].width = 100
            
            # Ajustar altura de filas para las instrucciones
            for row in range(1, len(instrucciones) + 1):
                ws_instrucciones.row_dimensions[row].height = 15
            
            # Guardar en memoria
            from io import BytesIO
            buffer = BytesIO()
            wb.save(buffer)
            buffer.seek(0)
            
            # Crear respuesta
            response = FileResponse(
                buffer,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            filename = f'Plantilla_Importacion_RP_{vigencia_fiscal}.xlsx'
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except Exception as e:
            traceback.print_exc()
            return Response(
                {'error': f'Error al generar plantilla: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CronogramaPagoViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para las cuotas del cronograma de pagos
    Soportar GET /api/v1/rp-cuotas/?rp_id={id}
    """
    queryset = CronogramaPago.objects.all()
    serializer_class = CronogramaPagoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        rp_id = self.request.query_params.get('rp_id')
        if rp_id:
            queryset = queryset.filter(rp_id=rp_id)
        return queryset

    @action(detail=True, methods=['post'])
    def generar_obligacion(self, request, pk=None):
        """
        Genera una Obligación Presupuestal a partir de una cuota del cronograma
        POST /api/v1/rp-cuotas/{id}/generar_obligacion/
        """
        cuota = self.get_object()
        try:
            with transaction.atomic():
                obligacion = cuota.generar_obligacion(request.user)
                
                # Importar serializer dinámicamente para evitar circularidad
                from apps.presupuestal.presentation.serializers.op.op_serializers import ObligacionPresupuestalSerializer
                
                return Response({
                    'mensaje': f'Obligación {obligacion.numero_op} generada exitosamente',
                    'data': ObligacionPresupuestalSerializer(obligacion).data
                }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
