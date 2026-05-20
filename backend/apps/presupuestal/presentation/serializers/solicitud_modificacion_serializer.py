"""
Serializer para Solicitudes de Modificación Presupuestal
"""
from rest_framework import serializers
from django.db.models import Sum
from apps.comun.utils.money import m2

from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from apps.presupuestal.infrastructure.models.acto_administrativo_model import ActoAdministrativo
# ELIMINADO 2025-11-24: Modelo AprobacionModificacion y tabla presupuestal_modificacion_aprobacion eliminados
# from apps.presupuestal.infrastructure.models.aprobacion_modificacion_model import AprobacionModificacion
from apps.comun.models.empresa import Empresa
from apps.comun.models.vigencia_fiscal import VigenciaFiscal
from .detalle_modificacion_serializer import DetalleModificacionSerializer


class ActoAdministrativoSerializer(serializers.ModelSerializer):
    """Serializer para Acto Administrativo"""
    tipo_acto_display = serializers.CharField(source='get_tipo_acto_display', read_only=True)
    generado_por_email = serializers.CharField(source='generado_por.email', read_only=True)
    
    class Meta:
        model = ActoAdministrativo
        fields = [
            'id',
            'numero_acto',
            'tipo_acto',
            'tipo_acto_display',
            'fecha_generacion',
            'descripcion',
            'archivo_adjunto',
            'generado_por_email',
            'created_at',
        ]
        read_only_fields = ['id', 'fecha_generacion', 'created_at']


# ELIMINADO 2025-11-24: Serializer eliminado porque el modelo AprobacionModificacion fue removido
# class AprobacionModificacionSerializer(serializers.ModelSerializer):
#     """Serializer para Aprobaciones de Modificación"""
#     etapa_aprobacion_display = serializers.CharField(source='get_etapa_aprobacion_display', read_only=True)
#     concepto_display = serializers.CharField(source='get_concepto_display', read_only=True)
#     aprobado_por_email = serializers.CharField(source='aprobado_por.email', read_only=True)
#     
#     class Meta:
#         model = AprobacionModificacion
#         fields = [
#             'id',
#             'etapa_aprobacion',
#             'etapa_aprobacion_display',
#             'concepto',
#             'concepto_display',
#             'fecha_aprobacion',
#             'aprobado_por_email',
#             'observaciones',
#             'created_at',
#         ]
#         read_only_fields = ['id', 'fecha_aprobacion', 'created_at']


class SolicitudModificacionSerializer(serializers.ModelSerializer):
    """
    Serializer completo para Solicitudes de Modificación Presupuestal
    """
    # Campos relacionados (read-only)
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    empresa_tipo = serializers.CharField(source='empresa.tipo', read_only=True)
    vigencia_anio = serializers.IntegerField(source='vigencia_fiscal.anio', read_only=True)
    tipo_modificacion_display = serializers.CharField(source='get_tipo_modificacion_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    solicitado_por_email = serializers.CharField(source='solicitado_por.email', read_only=True)
    
    # Nested serializers
    detalles = DetalleModificacionSerializer(many=True, read_only=True)
    acto_administrativo = ActoAdministrativoSerializer(read_only=True)
    # ELIMINADO 2025-11-24: Campo aprobaciones comentado porque el modelo AprobacionModificacion fue removido
    # aprobaciones = AprobacionModificacionSerializer(many=True, read_only=True)
    
    # Campos calculados para compatibilidad con frontend
    numero_acto_administrativo = serializers.SerializerMethodField()
    fecha_expedicion = serializers.SerializerMethodField()
    objeto = serializers.SerializerMethodField()
    valor_total = serializers.SerializerMethodField()
    rubros_ingresos_afectados = serializers.SerializerMethodField()
    rubros_gastos_afectados = serializers.SerializerMethodField()
    
    # Para crear con IDs
    empresa = serializers.PrimaryKeyRelatedField(
        queryset=Empresa.objects.all(),
        write_only=True,
        required=False
    )
    vigencia_fiscal = serializers.PrimaryKeyRelatedField(
        queryset=VigenciaFiscal.objects.all(),
        write_only=True,
        required=False
    )
    
    def get_numero_acto_administrativo(self, obj):
        """Obtener número del acto administrativo si existe"""
        if obj.acto_administrativo:
            return obj.acto_administrativo.numero_acto
        return obj.numero_solicitud  # Usar número de solicitud como fallback
    
    def get_fecha_expedicion(self, obj):
        """Obtener fecha del acto administrativo si existe"""
        if obj.acto_administrativo:
            return obj.acto_administrativo.fecha_generacion
        return obj.created_at.date() if obj.created_at else None
    
    def get_objeto(self, obj):
        """Obtener descripción del acto o justificación"""
        if obj.acto_administrativo and obj.acto_administrativo.descripcion:
            return obj.acto_administrativo.descripcion
        return obj.justificacion
    
    def get_valor_total(self, obj):
        """
        Calcular valor total de la modificación
        Para adiciones/reducciones: usar el monto mayor (por equilibrio son iguales)
        Para traslados (CONTRACREDITO): sumar solo los contracréditos (no duplicar con créditos)
        """
        if obj.tipo_modificacion in ['ADICION', 'REDUCCION']:
            return float(max(obj.monto_total_ingresos, obj.monto_total_gastos))
        elif obj.tipo_modificacion == 'CONTRACREDITO':
            # Para traslados, calcular solo la suma de contracréditos (origen)
            # No sumar créditos porque duplicaría el valor (contracréditos = créditos)
            total_contracreditos = obj.detalles.filter(
                tipo_movimiento='CONTRACREDITO'
            ).aggregate(total=Sum('monto'))['total'] or 0
            return float(total_contracreditos)
        else:
            return float(obj.monto_total_gastos)
    
    def get_rubros_ingresos_afectados(self, obj):
        """Obtener rubros de ingresos en formato esperado por el frontend"""
        detalles_ingresos = obj.detalles.filter(presupuesto_afectado='INGRESOS')
        return [
            {
                'rubro_id': detalle.rubro.id,
                'codigo_completo': detalle.rubro.codigo_completo,
                'nombre_cuenta': detalle.rubro.nombre_cuenta,
                'presupuesto_actual': m2(detalle.saldo_anterior),
                'valor_modificacion': m2(detalle.monto),
                'presupuesto_nuevo': m2(detalle.saldo_posterior),
                'justificacion': detalle.justificacion or 'Por definir'
            }
            for detalle in detalles_ingresos
        ]
    
    def get_rubros_gastos_afectados(self, obj):
        """Obtener rubros de gastos en formato esperado por el frontend"""
        detalles_gastos = obj.detalles.filter(presupuesto_afectado='GASTOS')
        return [
            {
                'rubro_id': detalle.rubro.id,
                'codigo_completo': detalle.rubro.codigo_completo,
                'nombre_cuenta': detalle.rubro.nombre_cuenta,
                'presupuesto_actual': m2(detalle.saldo_anterior),
                'valor_modificacion': m2(detalle.monto),
                'presupuesto_nuevo': m2(detalle.saldo_posterior),
                'justificacion': detalle.justificacion or 'Por definir'
            }
            for detalle in detalles_gastos
        ]
    
    # Para creación de detalles anidados
    detalles_data = DetalleModificacionSerializer(many=True, write_only=True, required=False)
    
    class Meta:
        model = SolicitudModificacionPresupuestal
        fields = [
            'id',
            'empresa',
            'empresa_nombre',
            'empresa_tipo',
            'vigencia_fiscal',
            'vigencia_anio',
            'numero_solicitud',
            'tipo_modificacion',
            'tipo_modificacion_display',
            'tipos_modificacion',  # Campo nuevo para modificaciones compuestas
            'estado',
            'estado_display',
            'justificacion',
            'monto_total_ingresos',
            'monto_total_gastos',
            'solicitado_por_email',
            'acto_administrativo',
            'detalles',
            'detalles_data',
            # ELIMINADO 2025-11-24: Campo 'aprobaciones' - tabla presupuestal_modificacion_aprobacion eliminada
            # 'aprobaciones',
            # Campos calculados para frontend
            'numero_acto_administrativo',
            'fecha_expedicion',
            'objeto',
            'valor_total',
            'rubros_ingresos_afectados',
            'rubros_gastos_afectados',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'numero_solicitud',
            'estado',
            'monto_total_ingresos',
            'monto_total_gastos',
            'created_at',
            'updated_at',
        ]
