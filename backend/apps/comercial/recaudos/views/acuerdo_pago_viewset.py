"""
ViewSet para Acuerdos de Pago
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from django.db import transaction

from ..models import AcuerdoPago, EstadoAcuerdo
from ...models.suscriptor import Suscriptor
from ...models.factura import Factura
from ..serializers.acuerdo_pago_serializers import (
    AcuerdoPagoSerializer,
    AcuerdoPagoDetalladoSerializer,
    CuotaAcuerdoPagoSerializer,
    PagoAcuerdoSerializer,
    CrearAcuerdoPagoSerializer,
    RegistrarPagoAcuerdoSerializer,
    SimularAcuerdoSerializer
)
from ..services.acuerdo_pago_service import AcuerdoPagoService


class AcuerdoPagoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de acuerdos de pago.

    Endpoints:
    - list: Lista todos los acuerdos de la empresa
    - retrieve: Detalle de un acuerdo (incluye cuotas y pagos)
    - create: Crea un nuevo acuerdo
    - destroy: Anula un acuerdo (no lo elimina)
    - simular: Simula un acuerdo sin crearlo
    - registrar_pago: Registra un pago al acuerdo
    - verificar_estado: Verifica cumplimiento/incumplimiento
    """
    permission_classes = [IsAuthenticated]
    filterset_fields = ['estado', 'suscriptor']
    search_fields = ['codigo', 'suscriptor__nuid', 'suscriptor__deudor__razon_social']
    ordering_fields = ['fecha_acuerdo', 'total_deuda', 'saldo_pendiente']
    ordering = ['-fecha_acuerdo']

    def get_queryset(self):
        """Filtra por empresa del usuario"""
        user_empresa = getattr(self.request.user, 'empresa', None)
        if not user_empresa:
            return AcuerdoPago.objects.none()

        return AcuerdoPago.objects.filter(
            empresa=user_empresa
        ).select_related('suscriptor', 'suscriptor__deudor').prefetch_related(
            'cuotas', 'pagos', 'facturas'
        )

    def get_serializer_class(self):
        """Usa serializer detallado para retrieve"""
        if self.action == 'retrieve':
            return AcuerdoPagoDetalladoSerializer
        return AcuerdoPagoSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        Crea un nuevo acuerdo de pago.

        POST /api/comercial/acuerdos-pago/
        {
            "suscriptor_id": 123,
            "factura_ids": [1, 2, 3],
            "cuota_inicial": 200000,
            "numero_cuotas": 12,
            "aplica_intereses": false,
            "tasa_interes_mensual": 0
        }
        """
        serializer = CrearAcuerdoPagoSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)

        # Obtener datos validados
        suscriptor_id = serializer.validated_data['suscriptor_id']
        factura_ids = serializer.validated_data['factura_ids']
        cuota_inicial = serializer.validated_data['cuota_inicial']
        numero_cuotas = serializer.validated_data['numero_cuotas']
        aplica_intereses = serializer.validated_data.get('aplica_intereses', False)
        tasa_interes_mensual = serializer.validated_data.get('tasa_interes_mensual', 0)
        fecha_acuerdo = serializer.validated_data.get('fecha_acuerdo')

        # Obtener empresa del usuario
        user_empresa = getattr(request.user, 'empresa', None)
        if not user_empresa:
            return Response({
                'error': 'Usuario sin empresa asignada'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Obtener objetos filtrando SIEMPRE por empresa (anti-IDOR).
        # El serializer ya validó que existen en la empresa, esto es defensa
        # en profundidad por si el serializer cambia.
        try:
            suscriptor = Suscriptor.objects.get(id=suscriptor_id, empresa=user_empresa)
            facturas = list(
                Factura.objects.filter(id__in=factura_ids, empresa=user_empresa)
            )
        except Suscriptor.DoesNotExist:
            return Response({
                'error': 'Suscriptor no encontrado'
            }, status=status.HTTP_404_NOT_FOUND)

        # Crear acuerdo usando servicio
        try:
            service = AcuerdoPagoService(user_empresa)
            acuerdo = service.crear_acuerdo(
                suscriptor=suscriptor,
                facturas=facturas,
                cuota_inicial=cuota_inicial,
                numero_cuotas=numero_cuotas,
                aplica_intereses=aplica_intereses,
                tasa_interes_mensual=tasa_interes_mensual,
                fecha_acuerdo=fecha_acuerdo,
                usuario=request.user
            )

            # Serializar respuesta
            response_serializer = AcuerdoPagoDetalladoSerializer(acuerdo)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        """
        Anula un acuerdo de pago (no lo elimina).

        DELETE /api/comercial/acuerdos-pago/{id}/
        Body: {"motivo": "Motivo de anulación"}
        """
        acuerdo = self.get_object()

        motivo = request.data.get('motivo')
        if not motivo:
            return Response({
                'error': 'El motivo de anulación es obligatorio'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            acuerdo.anular(usuario=request.user, motivo=motivo)
            serializer = self.get_serializer(acuerdo)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def simular(self, request):
        """
        Simula un acuerdo de pago sin crearlo en la base de datos.

        POST /api/comercial/acuerdos-pago/simular/
        {
            "suscriptor_id": 123,
            "factura_ids": [1, 2, 3],
            "cuota_inicial": 200000,
            "numero_cuotas": 12,
            "aplica_intereses": false,
            "tasa_interes_mensual": 0
        }

        Returns:
            {
                "total_capital": float,
                "total_intereses_congelados": float,
                "total_deuda": float,
                "cuota_inicial": float,
                "saldo_financiado": float,
                "numero_cuotas": int,
                "valor_cuota_promedio": float,
                "plan_pagos": [
                    {
                        "numero_cuota": 1,
                        "capital": float,
                        "interes": float,
                        "valor_total": float,
                        "saldo_restante": float
                    },
                    ...
                ]
            }
        """
        serializer = SimularAcuerdoSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)

        # Obtener datos
        suscriptor_id = serializer.validated_data['suscriptor_id']
        factura_ids = serializer.validated_data['factura_ids']
        cuota_inicial = serializer.validated_data['cuota_inicial']
        numero_cuotas = serializer.validated_data['numero_cuotas']
        aplica_intereses = serializer.validated_data.get('aplica_intereses', False)
        tasa_interes_mensual = serializer.validated_data.get('tasa_interes_mensual', 0)

        # Obtener empresa
        user_empresa = getattr(request.user, 'empresa', None)
        if not user_empresa:
            return Response({
                'error': 'Usuario sin empresa asignada'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Obtener objetos filtrando SIEMPRE por empresa (anti-IDOR).
        try:
            suscriptor = Suscriptor.objects.get(id=suscriptor_id, empresa=user_empresa)
            facturas = list(
                Factura.objects.filter(id__in=factura_ids, empresa=user_empresa)
            )
        except Suscriptor.DoesNotExist:
            return Response({
                'error': 'Suscriptor no encontrado'
            }, status=status.HTTP_404_NOT_FOUND)

        # Simular
        try:
            service = AcuerdoPagoService(user_empresa)
            simulacion = service.simular_acuerdo(
                suscriptor=suscriptor,
                facturas=facturas,
                cuota_inicial=cuota_inicial,
                numero_cuotas=numero_cuotas,
                aplica_intereses=aplica_intereses,
                tasa_interes_mensual=tasa_interes_mensual
            )

            return Response(simulacion, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def registrar_pago(self, request, pk=None):
        """
        Registra un pago al acuerdo.

        POST /api/comercial/acuerdos-pago/{id}/registrar_pago/
        {
            "monto": 50000,
            "metodo_pago": "EFECTIVO",
            "referencia": "REF-123",
            "fecha_pago": "2025-01-15"  // opcional
        }

        Returns: PagoAcuerdo creado con distribución FIFO
        """
        acuerdo = self.get_object()

        serializer = RegistrarPagoAcuerdoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        monto = serializer.validated_data['monto']
        metodo_pago = serializer.validated_data['metodo_pago']
        referencia = serializer.validated_data.get('referencia', '')
        fecha_pago = serializer.validated_data.get('fecha_pago')

        # Obtener empresa
        user_empresa = getattr(request.user, 'empresa', None)
        if not user_empresa:
            return Response({
                'error': 'Usuario sin empresa asignada'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Registrar pago
        try:
            service = AcuerdoPagoService(user_empresa)
            pago = service.registrar_pago_acuerdo(
                acuerdo=acuerdo,
                monto=monto,
                metodo_pago=metodo_pago,
                referencia=referencia,
                fecha_pago=fecha_pago,
                usuario=request.user
            )

            # Retornar pago + acuerdo actualizado
            pago_serializer = PagoAcuerdoSerializer(pago)
            acuerdo_serializer = AcuerdoPagoDetalladoSerializer(acuerdo)

            return Response({
                'pago': pago_serializer.data,
                'acuerdo': acuerdo_serializer.data
            }, status=status.HTTP_201_CREATED)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def verificar_estado(self, request, pk=None):
        """
        Verifica el estado del acuerdo y detecta incumplimientos.

        POST /api/comercial/acuerdos-pago/{id}/verificar_estado/

        Si tiene cuotas vencidas, marca como INCUMPLIDO.
        """
        acuerdo = self.get_object()

        user_empresa = getattr(request.user, 'empresa', None)
        if not user_empresa:
            return Response({
                'error': 'Usuario sin empresa asignada'
            }, status=status.HTTP_400_BAD_REQUEST)

        service = AcuerdoPagoService(user_empresa)
        service.verificar_estado_acuerdo(acuerdo)

        # Refrescar desde BD
        acuerdo.refresh_from_db()

        serializer = AcuerdoPagoDetalladoSerializer(acuerdo)
        return Response(serializer.data, status=status.HTTP_200_OK)
