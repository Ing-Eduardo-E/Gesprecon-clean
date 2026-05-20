"""Serializers para ReintegroIngreso (REI-YYYY-NNNN)
Sincronizado con frontend types: reintegro.types.ts
"""
from decimal import Decimal
from rest_framework import serializers
from apps.presupuestal.infrastructure.models.ingresos.reintegro_ingreso_model import (
    ReintegroIngreso,
    EstadoReintegro,
    MotivoReintegro,
)


class ReintegroListSerializer(serializers.ModelSerializer):
    """Serializer para listar reintegros"""
    rubro_codigo = serializers.CharField(source='rubro_ingreso.codigo_completo', read_only=True)
    rubro_nombre = serializers.CharField(source='rubro_ingreso.nombre_cuenta', read_only=True)
    beneficiario_nit = serializers.CharField(source='beneficiario.numero_identificacion', read_only=True)
    beneficiario_nombre = serializers.CharField(source='beneficiario.razon_social', read_only=True)
    recaudo_numero = serializers.CharField(source='ingreso_recaudado.numero_recaudo', read_only=True)
    vigencia_anio = serializers.IntegerField(source='vigencia.anio', read_only=True)
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    solicitado_por_nombre = serializers.CharField(source='solicitado_por.get_full_name', read_only=True)
    aprobado_por_nombre = serializers.SerializerMethodField()
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    motivo_display = serializers.CharField(source='get_motivo_display', read_only=True)
    puede_aprobarse = serializers.SerializerMethodField()
    puede_pagarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()

    class Meta:
        model = ReintegroIngreso
        fields = [
            'id',
            'numero_reintegro',
            'fecha_solicitud',
            'fecha_aprobacion',
            'fecha_pago',
            'vigencia',
            'vigencia_anio',
            'empresa_nombre',
            'recaudo_numero',
            'ingreso_recaudado',
            'rubro_codigo',
            'rubro_nombre',
            'beneficiario',
            'beneficiario_nit',
            'beneficiario_nombre',
            'valor_reintegro',
            'motivo',
            'motivo_display',
            'estado',
            'estado_display',
            'solicitado_por_nombre',
            'aprobado_por_nombre',
            'puede_aprobarse',
            'puede_pagarse',
            'puede_anularse',
            'created_at',
        ]

    def get_aprobado_por_nombre(self, obj):
        if obj.aprobado_por:
            return obj.aprobado_por.get_full_name()
        return None

    def get_puede_aprobarse(self, obj):
        return obj.estado == EstadoReintegro.SOLICITADO

    def get_puede_pagarse(self, obj):
        return obj.estado == EstadoReintegro.APROBADO

    def get_puede_anularse(self, obj):
        return obj.estado in [EstadoReintegro.SOLICITADO, EstadoReintegro.APROBADO]


class ReintegroDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado de reintegro"""
    rubro_codigo = serializers.CharField(source='rubro_ingreso.codigo_completo', read_only=True)
    rubro_nombre = serializers.CharField(source='rubro_ingreso.nombre_cuenta', read_only=True)
    beneficiario_nit = serializers.CharField(source='beneficiario.numero_identificacion', read_only=True)
    beneficiario_nombre = serializers.CharField(source='beneficiario.razon_social', read_only=True)
    beneficiario_direccion = serializers.CharField(source='beneficiario.direccion', read_only=True)
    beneficiario_telefono = serializers.CharField(source='beneficiario.telefono', read_only=True)
    recaudo_numero = serializers.CharField(source='ingreso_recaudado.numero_recaudo', read_only=True)
    recaudo_valor = serializers.DecimalField(
        source='ingreso_recaudado.valor_recaudado', max_digits=20, decimal_places=2, read_only=True
    )
    vigencia_anio = serializers.IntegerField(source='vigencia.anio', read_only=True)
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    solicitado_por_nombre = serializers.CharField(source='solicitado_por.get_full_name', read_only=True)
    aprobado_por_nombre = serializers.SerializerMethodField()
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    motivo_display = serializers.CharField(source='get_motivo_display', read_only=True)
    medio_pago_display = serializers.SerializerMethodField()
    puede_aprobarse = serializers.SerializerMethodField()
    puede_pagarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()

    class Meta:
        model = ReintegroIngreso
        fields = [
            'id',
            'numero_reintegro',
            'fecha_solicitud',
            'fecha_aprobacion',
            'fecha_pago',
            'vigencia',
            'vigencia_anio',
            'empresa_nombre',
            'ingreso_recaudado',
            'recaudo_numero',
            'recaudo_valor',
            'rubro_ingreso',
            'rubro_codigo',
            'rubro_nombre',
            'beneficiario',
            'beneficiario_nit',
            'beneficiario_nombre',
            'beneficiario_direccion',
            'beneficiario_telefono',
            'valor_reintegro',
            'motivo',
            'motivo_display',
            'justificacion',
            'estado',
            'estado_display',
            'numero_acto_aprobacion',
            'medio_pago',
            'medio_pago_display',
            'numero_comprobante_pago',
            'observaciones',
            'solicitado_por',
            'solicitado_por_nombre',
            'aprobado_por',
            'aprobado_por_nombre',
            'puede_aprobarse',
            'puede_pagarse',
            'puede_anularse',
            'created_at',
            'updated_at',
        ]

    def get_aprobado_por_nombre(self, obj):
        if obj.aprobado_por:
            return obj.aprobado_por.get_full_name()
        return None

    def get_medio_pago_display(self, obj):
        if obj.medio_pago:
            return obj.get_medio_pago_display()
        return None

    def get_puede_aprobarse(self, obj):
        return obj.estado == EstadoReintegro.SOLICITADO

    def get_puede_pagarse(self, obj):
        return obj.estado == EstadoReintegro.APROBADO

    def get_puede_anularse(self, obj):
        return obj.estado in [EstadoReintegro.SOLICITADO, EstadoReintegro.APROBADO]


class ReintegroCreateSerializer(serializers.Serializer):
    """Serializer para crear un reintegro"""
    ingreso_recaudado_id = serializers.IntegerField()
    beneficiario_id = serializers.IntegerField()
    valor_reintegro = serializers.DecimalField(max_digits=20, decimal_places=2)
    motivo = serializers.ChoiceField(choices=MotivoReintegro.choices)
    justificacion = serializers.CharField()
    fecha_solicitud = serializers.DateField()
    observaciones = serializers.CharField(required=False, allow_blank=True, default='')


class AprobarReintegroSerializer(serializers.Serializer):
    """Serializer para aprobar un reintegro"""
    numero_acto = serializers.CharField(max_length=50)


class PagarReintegroSerializer(serializers.Serializer):
    """Serializer para registrar pago de reintegro"""
    medio_pago = serializers.ChoiceField(
        choices=[('TRANSFERENCIA', 'Transferencia'), ('CHEQUE', 'Cheque'), ('CONSIGNACION', 'Consignación')]
    )
    numero_comprobante = serializers.CharField(max_length=50)


class RechazarReintegroSerializer(serializers.Serializer):
    """Serializer para rechazar un reintegro"""
    observacion = serializers.CharField(required=False, allow_blank=True, default='')


class AnularReintegroSerializer(serializers.Serializer):
    """Serializer para anular un reintegro"""
    observacion = serializers.CharField(required=False, allow_blank=True, default='')
