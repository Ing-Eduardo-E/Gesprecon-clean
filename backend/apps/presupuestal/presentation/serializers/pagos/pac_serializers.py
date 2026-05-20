from rest_framework import serializers
from apps.presupuestal.infrastructure.models.pagos.pac_model import ProgramaAnualCaja, FuenteFinanciacionPAC

class ProgramaAnualCajaSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo ProgramaAnualCaja
    """
    nombre_fuente = serializers.CharField(source='get_fuente_financiacion_display', read_only=True)
    nombre_mes = serializers.CharField(read_only=True)
    cupo_disponible = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    porcentaje_ejecucion = serializers.FloatField(read_only=True)
    
    class Meta:
        model = ProgramaAnualCaja
        fields = [
            'id', 'empresa', 'vigencia_fiscal', 'mes', 'nombre_mes',
            'fuente_financiacion', 'nombre_fuente',
            'cupo_aprobado', 'cupo_inicial', 'cupo_disponible',
            'total_anticipos', 'total_aplazamientos',
            'porcentaje_ejecucion',
            'activo', 'bloqueado',
            'aprobado_por', 'fecha_aprobacion', 'observaciones'
        ]
        read_only_fields = [
            'cupo_inicial', 'cupo_disponible', 
            'total_anticipos', 'total_aplazamientos',
            'aprobado_por', 'fecha_aprobacion'
        ]
