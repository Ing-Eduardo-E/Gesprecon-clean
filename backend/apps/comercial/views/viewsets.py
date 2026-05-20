from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError, PermissionDenied
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter, SearchFilter

from ..models import (
    ConceptoFacturacion, Tarifa, Suscriptor,
    Micromedicion, Factura, DetalleFactura, RecaudoComercial,
    ParametrosFacturacion, EstadoFactura
)
from ..serializers.serializers import (
    ConceptoFacturacionSerializer, TarifaSerializer, SuscriptorSerializer,
    MicromedicionSerializer, FacturaSerializer, RecaudoComercialSerializer,
    ParametrosFacturacionSerializer, FacturaEnhancedSerializer
)
from ..services.tariff_calculator import TariffCalculator
from ..services.liquidacion_service import LiquidacionService

class ConceptoFacturacionViewSet(viewsets.ModelViewSet):
    queryset = ConceptoFacturacion.objects.all()
    serializer_class = ConceptoFacturacionSerializer

class TarifaViewSet(viewsets.ModelViewSet):
    serializer_class = TarifaSerializer

    def get_queryset(self):
        return Tarifa.objects.filter(empresa_id=self.request.user.empresa_id)

    def perform_create(self, serializer):
        serializer.save(empresa_id=self.request.user.empresa_id)

class SuscriptorViewSet(viewsets.ModelViewSet):
    serializer_class = SuscriptorSerializer

    def get_queryset(self):
        return Suscriptor.objects.filter(deudor__empresa_id=self.request.user.empresa_id)

    @action(detail=False, methods=['post'])
    def batch_invoicing(self, request):
        """
        Generación masiva de facturas para un periodo.
        """
        periodo = request.data.get('periodo') # YYYY-MM
        if not periodo:
            return Response({'error': 'Periodo es requerido'}, status=status.HTTP_400_BAD_REQUEST)
        
        empresa_id = self.request.user.empresa_id
        suscriptores = self.get_queryset().filter(estado_comercial='ACTIVO')
        
        facturas_creadas = 0
        errores = []

        with transaction.atomic():
            for suscriptor in suscriptores:
                try:
                    # Verificar si ya existe factura para este suscriptor y periodo
                    if Factura.objects.filter(suscriptor=suscriptor, periodo_facturacion=periodo).exists():
                        continue

                    calculator = TariffCalculator(suscriptor, periodo)
                    charges = calculator.calculate_charges()
                    
                    if not charges:
                        continue

                    # Crear encabezado factura
                    total = sum(c['subtotal'] for c in charges)
                    numero = f"FAC-{suscriptor.nuid}-{periodo}" # Lógica simple de numeración
                    
                    factura = Factura.objects.create(
                        empresa_id=empresa_id,
                        suscriptor=suscriptor,
                        numero_factura=numero,
                        periodo_facturacion=periodo,
                        fecha_emision=timezone.now().date(),
                        fecha_vencimiento=timezone.now().date() + timezone.timedelta(days=15),
                        total_facturado=total,
                        saldo_pendiente=total
                    )
                    
                    # Crear detalles
                    for charge in charges:
                        DetalleFactura.objects.create(
                            factura=factura,
                            concepto=charge['concepto'],
                            cantidad=charge['cantidad'],
                            valor_unitario=charge['valor_unitario'],
                            subtotal=charge['subtotal']
                        )
                    
                    facturas_creadas += 1
                except Exception as e:
                    errores.append(f"Error en suscriptor {suscriptor.nuid}: {str(e)}")

        return Response({
            'facturas_creadas': facturas_creadas,
            'errores': errores
        }, status=status.HTTP_201_CREATED)

class MicromedicionViewSet(viewsets.ModelViewSet):
    serializer_class = MicromedicionSerializer

    def get_queryset(self):
        return Micromedicion.objects.filter(suscriptor__deudor__empresa_id=self.request.user.empresa_id)

class FacturaViewSet(viewsets.ModelViewSet):
    """
    ViewSet mejorado para gestión de facturas.

    Incluye acciones para:
    - Liquidar preliquidaciones
    - Anular facturas
    - Editar detalles de preliquidaciones
    - Registrar pagos
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_fields = ['estado', 'periodo_facturacion', 'suscriptor', 'pagada']
    ordering_fields = ['fecha_emision', 'numero_factura', 'total_facturado']
    ordering = ['-fecha_emision']
    search_fields = ['numero_factura', 'suscriptor__nuid']

    def get_serializer_class(self):
        """Usa serializer mejorado para detalle."""
        if self.action in ['retrieve', 'liquidar', 'anular']:
            return FacturaEnhancedSerializer
        return FacturaSerializer

    def get_queryset(self):
        return Factura.objects.filter(
            empresa_id=self.request.user.empresa_id
        ).select_related('suscriptor', 'periodo_facturacion_obj')

    @action(detail=True, methods=['post'])
    def liquidar(self, request, pk=None):
        """
        Convierte una preliquidación en factura definitiva.

        POST /api/comercial/facturas/{id}/liquidar/
        Body:
            {
                "motivo": "Aprobado para liquidación" (opcional)
            }

        Returns:
            Factura definitiva creada
        """
        preliq = self.get_object()

        # Validar que es preliquidación
        if preliq.estado != EstadoFactura.PRELIQUIDADA:
            return Response({
                'error': f'Solo se pueden liquidar preliquidaciones. Estado actual: {preliq.get_estado_display()}'
            }, status=status.HTTP_400_BAD_REQUEST)

        motivo = request.data.get('motivo', None)

        try:
            # Usar servicio de liquidación
            service = LiquidacionService(preliq.periodo_facturacion_obj, request.user)
            factura_definitiva = service.liquidar_individual(preliq.id, motivo)

            serializer = FacturaEnhancedSerializer(factura_definitiva)
            return Response({
                'success': True,
                'mensaje': f'Preliquidación {preliq.numero_factura} liquidada exitosamente',
                'factura_definitiva': serializer.data
            }, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': f'Error al liquidar: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """
        Anula una factura.

        POST /api/comercial/facturas/{id}/anular/
        Body:
            {
                "motivo": "Razón de la anulación" (obligatorio)
            }

        Returns:
            Factura anulada
        """
        factura = self.get_object()

        motivo = request.data.get('motivo')
        if not motivo:
            return Response({
                'error': 'El motivo de anulación es obligatorio'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Usar método del modelo
            factura.anular(usuario=request.user, motivo=motivo)

            serializer = FacturaEnhancedSerializer(factura)
            return Response({
                'success': True,
                'mensaje': f'Factura {factura.numero_factura} anulada exitosamente',
                'factura': serializer.data
            }, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({
                'error': f'Error al anular: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['patch'])
    def editar_detalle(self, request, pk=None):
        """
        Edita un detalle de preliquidación.

        PATCH /api/comercial/facturas/{id}/editar_detalle/
        Body:
            {
                "detalle_id": 123,
                "cantidad": 15.5,
                "valor_unitario": 2500.00
            }

        Solo permite editar preliquidaciones.
        """
        factura = self.get_object()

        # Validar que puede editarse
        if not factura.puede_editarse:
            return Response({
                'error': f'Solo se pueden editar preliquidaciones. Estado actual: {factura.get_estado_display()}'
            }, status=status.HTTP_400_BAD_REQUEST)

        detalle_id = request.data.get('detalle_id')
        if not detalle_id:
            return Response({
                'error': 'detalle_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            detalle = factura.detalles.get(id=detalle_id)

            # Actualizar campos editables
            if 'cantidad' in request.data:
                detalle.cantidad = request.data['cantidad']
            if 'valor_unitario' in request.data:
                detalle.valor_unitario = request.data['valor_unitario']

            # Recalcular subtotal
            detalle.subtotal = detalle.cantidad * detalle.valor_unitario
            detalle.save()

            # Recalcular total de factura
            nuevo_total = sum(d.subtotal for d in factura.detalles.all())
            factura.total_facturado = nuevo_total
            factura.saldo_pendiente = nuevo_total
            factura.updated_by = request.user
            factura.save()

            # Registrar en auditoría
            from ..models import AuditoriaFacturacion, AccionAuditoria
            AuditoriaFacturacion.registrar_accion(
                factura=factura,
                accion=AccionAuditoria.EDICION,
                usuario=request.user,
                valores_anteriores={'detalle_id': detalle_id},
                valores_nuevos={
                    'cantidad': float(detalle.cantidad),
                    'valor_unitario': float(detalle.valor_unitario),
                    'subtotal': float(detalle.subtotal)
                }
            )

            serializer = FacturaEnhancedSerializer(factura)
            return Response({
                'success': True,
                'mensaje': 'Detalle actualizado exitosamente',
                'factura': serializer.data
            }, status=status.HTTP_200_OK)

        except DetalleFactura.DoesNotExist:
            return Response({
                'error': 'Detalle no encontrado'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'error': f'Error al editar detalle: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def registrar_pago(self, request, pk=None):
        """
        Registra un pago en la factura.

        POST /api/comercial/facturas/{id}/registrar_pago/
        Body:
            {
                "monto": 50000.00
            }

        Solo permite registrar pagos en facturas liquidadas.
        """
        factura = self.get_object()

        monto = request.data.get('monto')
        if not monto:
            return Response({
                'error': 'El monto es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Usar método del modelo
            factura.registrar_pago(usuario=request.user, monto=monto)

            serializer = FacturaEnhancedSerializer(factura)
            return Response({
                'success': True,
                'mensaje': f'Pago de ${monto} registrado exitosamente',
                'factura': serializer.data
            }, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': f'Error al registrar pago: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class RecaudoComercialViewSet(viewsets.ModelViewSet):
    serializer_class = RecaudoComercialSerializer

    def get_queryset(self):
        return RecaudoComercial.objects.filter(factura__empresa_id=self.request.user.empresa_id)

    def perform_create(self, serializer):
        with transaction.atomic():
            recaudo = serializer.save(created_by=self.request.user.username)
            # Actualizar saldo de la factura
            factura = recaudo.factura
            factura.saldo_pendiente -= recaudo.valor_pagado
            if factura.saldo_pendiente <= 0:
                factura.pagada = True
                factura.saldo_pendiente = 0
            factura.save()

class ParametrosFacturacionViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar los parámetros de facturación de servicios públicos.
    Solo permite un registro por empresa (OneToOne con Empresa).
    """
    serializer_class = ParametrosFacturacionSerializer

    def get_queryset(self):
        return ParametrosFacturacion.objects.filter(empresa_id=self.request.user.empresa_id)

    def perform_create(self, serializer):
        serializer.save(empresa_id=self.request.user.empresa_id, updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)
