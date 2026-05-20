from rest_framework import serializers
from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal, EstadoOP
from apps.comun.serializers.fields import NaiveDateField


class ObligacionPresupuestalSerializer(serializers.ModelSerializer):
    """
    Serializer completo para Obligación Presupuestal
    """
    # Campo principal para RP
    numero_rp = serializers.ReadOnlyField(source='rp.numero_rp')
    # Alias para compatibilidad con el frontend
    rp_numero = serializers.ReadOnlyField(source='rp.numero_rp')
    
    beneficiario_nombre = serializers.ReadOnlyField(source='rp.beneficiario.nombre_completo')
    beneficiario_nit = serializers.ReadOnlyField(source='rp.beneficiario.identificacion')
    elaborado_por = serializers.SerializerMethodField()
    causado_por_nombre = serializers.SerializerMethodField()
    
    # Alias para valor y concepto (compatibilidad con frontend)
    valor_obligacion = serializers.DecimalField(source='valor_total', max_digits=18, decimal_places=2, read_only=True)
    concepto_obligacion = serializers.CharField(source='objeto_obligacion', read_only=True)
    
    # Información de cuota del cronograma (si existe)
    cuota_cronograma_numero = serializers.ReadOnlyField(source='cuota_cronograma.numero_cuota')
    cuota_cronograma_descripcion = serializers.ReadOnlyField(source='cuota_cronograma.descripcion')
    cuota_cronograma_valor = serializers.ReadOnlyField(source='cuota_cronograma.valor_cuota')

    # Indicadores de negocio para el frontend
    puede_causarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()
    puede_editarse = serializers.SerializerMethodField()
    esta_activa = serializers.SerializerMethodField()

    # Comprobante contable vinculado (generado automáticamente al causar)
    comprobante_contable = serializers.SerializerMethodField()

    # Campos de fecha con NaiveDateField para evitar conversiones de timezone
    fecha_expedicion = NaiveDateField(required=False, allow_null=True)
    fecha_elaboracion = NaiveDateField(read_only=True)
    fecha_causacion = NaiveDateField(read_only=True)
    fecha_anulacion = NaiveDateField(read_only=True)
    fecha_pago = NaiveDateField(read_only=True)
    documento_fecha = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = ObligacionPresupuestal
        fields = [
            'id', 'numero_op', 'vigencia_fiscal', 'rp_id', 'numero_rp', 'rp_numero',
            'cuota_cronograma_id', 'cuota_cronograma_numero', 'cuota_cronograma_descripcion', 'cuota_cronograma_valor',
            'documento_tipo', 'documento_numero', 'documento_fecha', 'documento_archivo',
            'objeto_obligacion', 'concepto_obligacion', 'observaciones', 'beneficiario_nombre',
            'beneficiario_nit', 'valor_total', 'valor_obligacion', 'fecha_expedicion', 'fecha_elaboracion',
            'fecha_causacion', 'fecha_anulacion', 'fecha_pago',
            'motivo_anulacion', 'estado', 'elaborado_por', 'causado_por_nombre',
            'puede_causarse', 'puede_anularse', 'puede_editarse', 'esta_activa',
            'comprobante_contable',
            'created_at', 'updated_at'
        ]

    def get_elaborado_por(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else ''

    def get_causado_por_nombre(self, obj):
        return obj.causado_por.get_full_name() if obj.causado_por else ''

    def get_puede_causarse(self, obj):
        return obj.estado == EstadoOP.ELABORADA

    def get_puede_anularse(self, obj):
        return obj.estado in [EstadoOP.ELABORADA, EstadoOP.CAUSADA]

    def get_puede_editarse(self, obj):
        return obj.estado == EstadoOP.ELABORADA

    def get_esta_activa(self, obj):
        return obj.estado != EstadoOP.ANULADA

    def get_comprobante_contable(self, obj):
        """Retorna info básica del comprobante contable generado para esta OP."""
        try:
            from apps.contabilidad.infrastructure.models import ComprobanteContable
            comp = ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_OP',
                referencia_id=obj.id
            ).values('id', 'numero', 'estado', 'fecha').first()
            return comp
        except Exception:
            return None


class CrearOPSerializer(serializers.ModelSerializer):
    """Serializer para la creación de una OP"""

    # Campos de fecha con NaiveDateField para evitar conversiones de timezone
    documento_fecha = NaiveDateField(required=False, allow_null=True)
    
    # Campo opcional para vincular con cuota del cronograma
    cuota_cronograma_id = serializers.IntegerField(required=False, allow_null=True)

    class Meta:
        model = ObligacionPresupuestal
        fields = [
            'rp', 'cuota_cronograma_id', 'documento_tipo', 'documento_numero', 'documento_fecha',
            'objeto_obligacion', 'observaciones', 'valor_total'
        ]

    def validate(self, data):
        # Mapeo de campos si el frontend envía nombres ligeramente diferentes
        # Aunque aquí intentamos que coincidan al 100%
        return data


class CausarOPSerializer(serializers.Serializer):
    """Serializer para causar una OP"""
    fecha_causacion = NaiveDateField(required=True)
    observaciones = serializers.CharField(required=False, allow_blank=True)


class AnularOPSerializer(serializers.Serializer):
    """Serializer para anular una OP"""
    motivo_anulacion = serializers.CharField(required=True, min_length=10)
