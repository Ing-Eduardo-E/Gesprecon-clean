"""Serializers para IngresoRecaudado (RCA-YYYY-NNNN)
Sincronizado con frontend types: ingreso-recaudado.types.ts
"""
from decimal import Decimal
from rest_framework import serializers
from apps.comun.serializers.fields import NaiveDateField
from apps.presupuestal.models import IngresoRecaudado


class IngresoRecaudadoListSerializer(serializers.ModelSerializer):
    """Serializer para listar recaudos"""
    # Rubro - usar campos correctos de RubroPresupuestal
    rubro_codigo = serializers.CharField(source="rubro_ingreso.codigo_completo", read_only=True)
    rubro_nombre = serializers.CharField(source="rubro_ingreso.nombre_cuenta", read_only=True)
    
    # Tercero - usar campos correctos de Beneficiario
    tercero_nit = serializers.CharField(source="tercero.numero_identificacion", read_only=True)
    tercero_nombre = serializers.CharField(source="tercero.razon_social", read_only=True)
    
    # Reconocimiento relacionado (frontend espera reconocimiento_numero)
    reconocimiento_numero = serializers.CharField(source="ingreso_reconocido.numero_reconocimiento", read_only=True)
    
    # Vigencia y empresa
    vigencia_anio = serializers.IntegerField(source="vigencia.anio", read_only=True)
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    
    # Usuario
    recaudado_por_nombre = serializers.CharField(source="created_by.get_full_name", read_only=True)
    
    # Display fields
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    medio_pago_display = serializers.CharField(source='get_medio_pago_display', read_only=True)
    
    # Booleanos calculados
    puede_anularse = serializers.SerializerMethodField()
    puede_conciliarse = serializers.SerializerMethodField()
    
    class Meta:
        model = IngresoRecaudado
        fields = [
            "id",
            "numero_recaudo",
            "fecha_recaudo",
            "vigencia",
            "vigencia_anio",
            "empresa_nombre",
            "reconocimiento_numero",
            "ingreso_reconocido",
            "rubro_codigo",
            "rubro_nombre",
            "valor_recaudado",
            "tercero_nit",
            "tercero_nombre",
            "medio_pago",
            "medio_pago_display",
            "numero_transaccion",
            "banco",
            "concepto",
            "estado",
            "estado_display",
            "fecha_conciliacion",
            "recaudado_por_nombre",
            "puede_anularse",
            "puede_conciliarse",
            "created_at",
        ]
    
    def get_puede_anularse(self, obj):
        return obj.estado == 'RECAUDADO'
    
    def get_puede_conciliarse(self, obj):
        return obj.estado == 'RECAUDADO'


class IngresoRecaudadoDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado de recaudo"""
    rubro_codigo = serializers.CharField(source="rubro_ingreso.codigo_completo", read_only=True)
    rubro_nombre = serializers.CharField(source="rubro_ingreso.nombre_cuenta", read_only=True)
    tercero_nit = serializers.CharField(source="tercero.numero_identificacion", read_only=True)
    tercero_nombre = serializers.CharField(source="tercero.razon_social", read_only=True)
    tercero_direccion = serializers.CharField(source="tercero.direccion", read_only=True)
    tercero_telefono = serializers.CharField(source="tercero.telefono", read_only=True)
    numero_reconocimiento = serializers.CharField(source="ingreso_reconocido.numero_reconocimiento", read_only=True)
    vigencia_anio = serializers.IntegerField(source="vigencia.anio", read_only=True)
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    registrado_por_nombre = serializers.CharField(source="created_by.get_full_name", read_only=True)
    anulado_por_nombre = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()
    puede_conciliarse = serializers.SerializerMethodField()
    
    class Meta:
        model = IngresoRecaudado
        fields = [
            "id",
            "numero_recaudo",
            "fecha_recaudo",
            "vigencia",
            "vigencia_anio",
            "empresa_nombre",
            "ingreso_reconocido",
            "numero_reconocimiento",
            "rubro_ingreso",
            "rubro_codigo",
            "rubro_nombre",
            "valor_recaudado",
            "tercero",
            "tercero_nit",
            "tercero_nombre",
            "tercero_direccion",
            "tercero_telefono",
            "medio_pago",
            "numero_transaccion",
            "banco",
            "cuenta_bancaria",
            "concepto",
            "estado",
            "fecha_conciliacion",
            "registrado_por_nombre",
            "anulado_por_nombre",
            "puede_anularse",
            "puede_conciliarse",
            "observaciones",
            "fecha_anulacion",
            "motivo_anulacion",
            "created_at",
            "updated_at",
        ]
    
    def get_puede_anularse(self, obj):
        return obj.estado == 'RECAUDADO'
    
    def get_puede_conciliarse(self, obj):
        return obj.estado == 'RECAUDADO'
    
    def get_anulado_por_nombre(self, obj):
        if obj.updated_by and obj.estado == 'ANULADO':
            return obj.updated_by.get_full_name()
        return None


class RegistrarRecaudoSerializer(serializers.Serializer):
    """
    Serializer simplificado para crear recaudo de ingreso.
    Solo requiere el ID del reconocimiento - los demás datos se derivan automáticamente.
    Actualizado: 2025-11-26
    """
    reconocimiento_id = serializers.IntegerField(help_text="ID del reconocimiento de ingreso")
    valor_recaudado = serializers.DecimalField(max_digits=20, decimal_places=2, min_value=Decimal('0.01'))
    medio_pago = serializers.ChoiceField(choices=IngresoRecaudado.MedioPago.choices)
    fecha_recaudo = NaiveDateField()
    numero_transaccion = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    banco = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    numero_cuenta = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class AnularRecaudoSerializer(serializers.Serializer):
    """Serializer para anular recaudo"""
    motivo_anulacion = serializers.CharField(min_length=10)
    fecha_anulacion = NaiveDateField()


class ConciliarRecaudoSerializer(serializers.Serializer):
    """Serializer para conciliar recaudo bancario"""
    fecha_conciliacion = NaiveDateField()
