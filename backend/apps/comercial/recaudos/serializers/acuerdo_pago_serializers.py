"""
Serializers para Acuerdos de Pago
"""

from rest_framework import serializers
from decimal import Decimal

from apps.comun.serializers.fields import NaiveDateField
from ..models import AcuerdoPago, CuotaAcuerdoPago, PagoAcuerdo
from ...models.suscriptor import Suscriptor
from ...models.factura import Factura


class CuotaAcuerdoPagoSerializer(serializers.ModelSerializer):
    """Serializer para cuotas de acuerdo"""
    esta_vencida = serializers.BooleanField(read_only=True)
    dias_mora = serializers.IntegerField(read_only=True)

    class Meta:
        model = CuotaAcuerdoPago
        fields = [
            'id',
            'numero_cuota',
            'fecha_vencimiento',
            'valor_capital',
            'valor_interes',
            'valor_total',
            'saldo_pendiente',
            'pagada',
            'fecha_pago',
            'esta_vencida',
            'dias_mora',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class PagoAcuerdoSerializer(serializers.ModelSerializer):
    """Serializer para pagos de acuerdo"""

    class Meta:
        model = PagoAcuerdo
        fields = [
            'id',
            'fecha_pago',
            'valor_pago',
            'metodo_pago',
            'referencia',
            'distribucion',
            'created_at',
            'created_by'
        ]
        read_only_fields = ['id', 'created_at', 'created_by', 'distribucion']


class AcuerdoPagoSerializer(serializers.ModelSerializer):
    """Serializer básico para acuerdo de pago"""
    suscriptor_nuid = serializers.CharField(source='suscriptor.nuid', read_only=True)
    suscriptor_deudor = serializers.CharField(source='suscriptor.deudor.razon_social', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    porcentaje_avance = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    cuotas_vencidas = serializers.IntegerField(read_only=True)
    esta_al_dia = serializers.BooleanField(read_only=True)

    class Meta:
        model = AcuerdoPago
        fields = [
            'id',
            'codigo',
            'suscriptor',
            'suscriptor_nuid',
            'suscriptor_deudor',
            'fecha_acuerdo',
            'fecha_primer_vencimiento',
            'total_deuda',
            'total_capital',
            'total_intereses_congelados',
            'cuota_inicial',
            'saldo_financiado',
            'saldo_pendiente',
            'numero_cuotas',
            'valor_cuota',
            'aplica_intereses',
            'tasa_interes_mensual',
            'estado',
            'estado_display',
            'porcentaje_avance',
            'cuotas_vencidas',
            'esta_al_dia',
            'fecha_cumplimiento',
            'fecha_incumplimiento',
            'fecha_anulacion',
            'motivo_anulacion',
            'created_at',
            'created_by'
        ]
        read_only_fields = [
            'id',
            'codigo',
            'total_deuda',
            'total_capital',
            'total_intereses_congelados',
            'saldo_financiado',
            'saldo_pendiente',
            'valor_cuota',
            'estado',
            'fecha_cumplimiento',
            'fecha_incumplimiento',
            'fecha_anulacion',
            'motivo_anulacion',
            'created_at',
            'created_by'
        ]


class AcuerdoPagoDetalladoSerializer(AcuerdoPagoSerializer):
    """Serializer detallado con cuotas y pagos"""
    cuotas = CuotaAcuerdoPagoSerializer(many=True, read_only=True)
    pagos = PagoAcuerdoSerializer(many=True, read_only=True)
    facturas_incluidas = serializers.SerializerMethodField()

    class Meta(AcuerdoPagoSerializer.Meta):
        fields = AcuerdoPagoSerializer.Meta.fields + [
            'cuotas',
            'pagos',
            'facturas_incluidas',
            'datos_snapshot'
        ]

    def get_facturas_incluidas(self, obj):
        """Retorna información básica de facturas incluidas"""
        return [
            {
                'id': f.id,
                'numero_factura': f.numero_factura,
                'fecha_emision': f.fecha_emision,
                'fecha_vencimiento': f.fecha_vencimiento,
                'saldo_pendiente': float(f.saldo_pendiente)
            }
            for f in obj.facturas.all()
        ]


class CrearAcuerdoPagoSerializer(serializers.Serializer):
    """Serializer para crear un nuevo acuerdo de pago"""
    suscriptor_id = serializers.IntegerField(required=True)
    factura_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
        min_length=1
    )
    cuota_inicial = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=True,
        min_value=Decimal('0.01')
    )
    numero_cuotas = serializers.IntegerField(
        required=True,
        min_value=1,
        max_value=36
    )
    aplica_intereses = serializers.BooleanField(default=False)
    tasa_interes_mensual = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0'),
        min_value=Decimal('0'),
        max_value=Decimal('10')
    )
    fecha_acuerdo = NaiveDateField(required=False)

    def validate_suscriptor_id(self, value):
        """Valida que el suscriptor exista en la empresa del usuario."""
        request = self.context.get('request')
        empresa = getattr(getattr(request, 'user', None), 'empresa', None)
        qs = Suscriptor.objects.all()
        if empresa is not None:
            qs = qs.filter(empresa=empresa)
        if not qs.filter(pk=value).exists():
            raise serializers.ValidationError('Suscriptor no encontrado')
        return value

    def validate_factura_ids(self, value):
        """Valida que las facturas existan en la empresa del usuario."""
        request = self.context.get('request')
        empresa = getattr(getattr(request, 'user', None), 'empresa', None)
        qs = Factura.objects.filter(id__in=value)
        if empresa is not None:
            qs = qs.filter(empresa=empresa)
        if qs.count() != len(value):
            raise serializers.ValidationError('Una o más facturas no fueron encontradas')
        return value

    def validate(self, data):
        """Validaciones cruzadas"""
        if data.get('aplica_intereses') and data.get('tasa_interes_mensual', 0) == 0:
            raise serializers.ValidationError({
                'tasa_interes_mensual': 'Debe especificar una tasa de interés mayor a 0 si aplica_intereses=True'
            })
        return data


class RegistrarPagoAcuerdoSerializer(serializers.Serializer):
    """Serializer para registrar un pago a un acuerdo"""
    monto = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=True,
        min_value=Decimal('0.01')
    )
    metodo_pago = serializers.ChoiceField(
        choices=[
            ('EFECTIVO', 'Efectivo'),
            ('TRANSFERENCIA', 'Transferencia'),
            ('CHEQUE', 'Cheque'),
            ('TARJETA', 'Tarjeta'),
            ('CONSIGNACION', 'Consignación'),
            ('OTRO', 'Otro')
        ],
        required=True
    )
    referencia = serializers.CharField(max_length=100, required=False, allow_blank=True)
    fecha_pago = NaiveDateField(required=False)


class SimularAcuerdoSerializer(serializers.Serializer):
    """Serializer para simular un acuerdo sin crearlo"""
    suscriptor_id = serializers.IntegerField(required=True)
    factura_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
        min_length=1
    )
    cuota_inicial = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=True,
        min_value=Decimal('0.01')
    )
    numero_cuotas = serializers.IntegerField(
        required=True,
        min_value=1,
        max_value=36
    )
    aplica_intereses = serializers.BooleanField(default=False)
    tasa_interes_mensual = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0'),
        min_value=Decimal('0'),
        max_value=Decimal('10')
    )
