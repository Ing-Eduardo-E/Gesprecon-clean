"""
Serializers para IngresoProyectado
Sincronizado con frontend types: ingreso-proyectado.types.ts
"""
from decimal import Decimal
from rest_framework import serializers
from apps.presupuestal.models import IngresoProyectado


class IngresoProyectadoSerializer(serializers.ModelSerializer):
    """
    Serializer para listar ingresos proyectados
    Campos alineados con IngresoProyectadoList del frontend
    """
    # Identificación
    vigencia_fiscal = serializers.IntegerField(source="vigencia.anio", read_only=True)
    
    # Empresa
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    
    # Rubro - Nota: RubroPresupuestal usa codigo_completo y nombre_cuenta
    rubro_codigo = serializers.CharField(source="rubro_ingreso.codigo_completo", read_only=True)
    rubro_nombre = serializers.CharField(source="rubro_ingreso.nombre_cuenta", read_only=True)
    
    # Valores - Frontend espera strings para Decimal
    valor_proyectado_inicial = serializers.SerializerMethodField()
    valor_proyectado_actual = serializers.SerializerMethodField()
    
    # Porcentajes calculados
    porcentaje_reconocido = serializers.SerializerMethodField()
    porcentaje_recaudado = serializers.SerializerMethodField()
    
    # Estado display
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    
    # Control
    puede_ajustarse = serializers.SerializerMethodField()
    
    class Meta:
        model = IngresoProyectado
        fields = [
            "id",
            "vigencia_fiscal",
            "empresa",
            "empresa_nombre",
            "rubro_ingreso",
            "rubro_codigo",
            "rubro_nombre",
            "valor_proyectado",
            "valor_proyectado_inicial",
            "valor_proyectado_actual",
            "valor_reconocido",
            "valor_recaudado",
            "saldo_por_reconocer",
            "saldo_por_recaudar",
            "porcentaje_reconocido",
            "porcentaje_recaudado",
            "estado",
            "estado_display",
            "puede_ajustarse",
            "observaciones",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "valor_reconocido",
            "valor_recaudado",
            "saldo_por_reconocer",
            "saldo_por_recaudar",
            "created_at",
            "updated_at",
        ]
    
    def get_valor_proyectado_inicial(self, obj):
        """El valor inicial es el mismo que el proyectado (no hay modificaciones aún)"""
        return str(obj.valor_proyectado)
    
    def get_valor_proyectado_actual(self, obj):
        """El valor actual es el proyectado (se modificaría con ajustes)"""
        return str(obj.valor_proyectado)
    
    def get_porcentaje_reconocido(self, obj):
        if obj.valor_proyectado and obj.valor_proyectado > 0:
            pct = (obj.valor_reconocido / obj.valor_proyectado) * 100
            return f"{pct:.2f}"
        return "0.00"
    
    def get_porcentaje_recaudado(self, obj):
        if obj.valor_reconocido and obj.valor_reconocido > 0:
            pct = (obj.valor_recaudado / obj.valor_reconocido) * 100
            return f"{pct:.2f}"
        return "0.00"
    
    def get_puede_ajustarse(self, obj):
        """Se puede ajustar si no está cerrado"""
        return obj.estado != 'CERRADO'


class IngresoProyectadoDetailSerializer(IngresoProyectadoSerializer):
    """Serializer detallado con reconocimientos asociados"""
    cantidad_reconocimientos = serializers.SerializerMethodField()
    cantidad_reconocimientos_activos = serializers.SerializerMethodField()
    tiene_movimientos = serializers.SerializerMethodField()
    
    class Meta(IngresoProyectadoSerializer.Meta):
        fields = IngresoProyectadoSerializer.Meta.fields + [
            "cantidad_reconocimientos",
            "cantidad_reconocimientos_activos",
            "tiene_movimientos",
        ]
    
    def get_cantidad_reconocimientos(self, obj):
        return obj.reconocimientos.count()
    
    def get_cantidad_reconocimientos_activos(self, obj):
        return obj.reconocimientos.exclude(estado='ANULADO').count()
    
    def get_tiene_movimientos(self, obj):
        """Tiene movimientos si hay reconocimientos o recaudos"""
        return obj.valor_reconocido > 0 or obj.valor_recaudado > 0


class CrearIngresoProyectadoSerializer(serializers.Serializer):
    """Serializer para crear proyección de ingresos"""
    empresa_id = serializers.IntegerField()
    vigencia_id = serializers.IntegerField()
    rubro_ingreso_id = serializers.IntegerField()
    valor_proyectado = serializers.DecimalField(max_digits=20, decimal_places=2, min_value=Decimal('0'))
    observaciones = serializers.CharField(required=False, allow_blank=True)
