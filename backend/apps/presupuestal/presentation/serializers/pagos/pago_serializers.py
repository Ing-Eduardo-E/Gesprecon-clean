from rest_framework import serializers
from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal, EstadoPP, MedioPago
from apps.presupuestal.infrastructure.models.pagos.pp_detalle_rubro_model import PPDetalleRubro
from apps.comun.serializers.fields import NaiveDateField


class PPDetalleRubroSerializer(serializers.ModelSerializer):
    """Serializer para el detalle de rubros del PP"""
    rubro_id = serializers.ReadOnlyField(source='rubro_presupuestal.id')
    codigo_rubro = serializers.ReadOnlyField(source='rubro_presupuestal.codigo_completo')
    nombre_rubro = serializers.ReadOnlyField(source='rubro_presupuestal.nombre_cuenta')
    
    class Meta:
        model = PPDetalleRubro
        fields = [
            'id', 'rubro_id', 'codigo_rubro', 'nombre_rubro', 'valor'
        ]


class PagoPresupuestalSerializer(serializers.ModelSerializer):
    """
    Serializer completo para Pago Presupuestal
    Flujo simplificado: ELABORADO → PAGADO → (ANULADO si error)
    """
    numero_op = serializers.ReadOnlyField(source='op.numero_op')
    beneficiario_nombre = serializers.ReadOnlyField(source='op.rp.beneficiario.nombre_completo')
    beneficiario_documento = serializers.ReadOnlyField(source='op.rp.beneficiario.identificacion')

    elaborado_por = serializers.SerializerMethodField()
    pagado_por_nombre = serializers.SerializerMethodField()

    # Indicadores para el frontend
    esta_elaborado = serializers.SerializerMethodField()
    esta_pagado = serializers.SerializerMethodField()
    puede_confirmarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()

    # Comprobante contable vinculado (generado automáticamente al pagar)
    comprobante_contable = serializers.SerializerMethodField()
    
    # Detalle de rubros
    detalles_rubro = PPDetalleRubroSerializer(many=True, read_only=True)

    # Campos de fecha con NaiveDateField para evitar conversiones de timezone
    fecha_expedicion = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = PagoPresupuestal
        fields = [
            'id', 'numero_pp', 'vigencia_fiscal', 'op_id', 'numero_op',
            'beneficiario_nombre', 'beneficiario_documento',
            'banco', 'tipo_cuenta', 'numero_cuenta', 'titular_cuenta', 'numero_cheque',
            'valor_pago', 'concepto_pago', 'observaciones',
            'fecha_expedicion',
            'medio_pago', 'numero_comprobante_pago',
            'elaborado_por', 'pagado_por_nombre',
            'estado', 'esta_elaborado', 'esta_pagado', 'puede_confirmarse', 'puede_anularse',
            'detalles_rubro',
            'comprobante_contable',
            'created_at', 'updated_at'
        ]

    def get_elaborado_por(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else ''

    def get_pagado_por_nombre(self, obj):
        return obj.pagado_por.get_full_name() if obj.pagado_por else ''

    def get_esta_elaborado(self, obj):
        return obj.estado == EstadoPP.ELABORADO

    def get_esta_pagado(self, obj):
        return obj.estado == EstadoPP.PAGADO

    def get_puede_confirmarse(self, obj):
        """Puede confirmarse si está ELABORADO"""
        return obj.estado == EstadoPP.ELABORADO

    def get_puede_anularse(self, obj):
        """Puede anularse si está ELABORADO (no pagado)"""
        return obj.estado == EstadoPP.ELABORADO

    def get_comprobante_contable(self, obj):
        """Retorna info básica del comprobante contable generado para este PP."""
        try:
            from apps.contabilidad.infrastructure.models import ComprobanteContable
            comp = ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_PAGO',
                referencia_id=obj.id
            ).values('id', 'numero', 'estado', 'fecha').first()
            return comp
        except Exception:
            return None


class CrearPagoSerializer(serializers.ModelSerializer):
    """Serializer para la creación de un Pago"""
    fecha_expedicion = NaiveDateField(required=False, allow_null=True)
    
    class Meta:
        model = PagoPresupuestal
        fields = [
            'op', 'fecha_expedicion', 'banco', 'tipo_cuenta', 'numero_cuenta', 'titular_cuenta', 'numero_cheque',
            'valor_pago', 'concepto_pago', 'observaciones', 'medio_pago'
        ]


class EditarPagoSerializer(serializers.ModelSerializer):
    """Serializer para editar un Pago en estado ELABORADO"""
    fecha_expedicion = NaiveDateField(required=False, allow_null=True)
    
    class Meta:
        model = PagoPresupuestal
        fields = [
            'fecha_expedicion', 'banco', 'tipo_cuenta', 'numero_cuenta', 'titular_cuenta', 'numero_cheque',
            'valor_pago', 'concepto_pago', 'observaciones', 'medio_pago'
        ]


class ConfirmarPagoSerializer(serializers.Serializer):
    """
    Serializer para confirmar un pago (ELABORADO → PAGADO).

    Permite cambiar el medio de pago en el momento de confirmar para cubrir
    contingencias (ej: falla del portal bancario → pago con cheque).
    """
    fecha_expedicion = NaiveDateField(required=True)
    numero_comprobante = serializers.CharField(required=False, allow_blank=True)
    observaciones = serializers.CharField(required=False, allow_blank=True)
    # Contingencia: permite cambiar el medio de pago al confirmar
    medio_pago = serializers.ChoiceField(
        choices=MedioPago.choices, required=False, allow_null=True,
    )
    numero_cheque = serializers.CharField(
        required=False, allow_blank=True, allow_null=True,
        max_length=50,
        help_text='Número de cheque (obligatorio si medio_pago = CHEQUE)',
    )
    banco = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=100,
    )
    tipo_cuenta = serializers.ChoiceField(
        choices=[('AHORROS', 'Ahorros'), ('CORRIENTE', 'Corriente')],
        required=False, allow_null=True,
    )
    numero_cuenta = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=50,
    )
    titular_cuenta = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=200,
    )

    def validate(self, data):
        medio = data.get('medio_pago')
        if medio == MedioPago.CHEQUE:
            if not data.get('numero_cheque'):
                raise serializers.ValidationError(
                    {'numero_cheque': 'El número de cheque es obligatorio cuando el medio de pago es CHEQUE.'}
                )
        if medio in (MedioPago.TRANSFERENCIA, MedioPago.CONSIGNACION):
            if not data.get('banco') or not data.get('numero_cuenta'):
                raise serializers.ValidationError(
                    {'banco': 'Banco y número de cuenta son obligatorios para transferencias/consignaciones.'}
                )
        return data


class AnularPagoSerializer(serializers.Serializer):
    """Serializer para anular un Pago"""
    motivo_anulacion = serializers.CharField(required=True, min_length=10)
