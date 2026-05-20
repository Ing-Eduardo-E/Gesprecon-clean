"""
Serializers para los modelos de Reportes Contables
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Incluye serializers para:
- CentroServicio (SUI)
- EntidadPublicaCGN, ReglaEliminacionReciproca, OperacionReciproca (CHIP)
- DeudorMorosoBDME, AcuerdoPagoBDME (BDME)
- PreguntaECIC, EvaluacionECIC, RespuestaECIC (ECIC)
- ReporteGenerado, CalendarioReportes (control)
"""

from rest_framework import serializers
from apps.contabilidad.infrastructure.models import (
    CentroServicio,
    EntidadPublicaCGN,
    ReglaEliminacionReciproca,
    OperacionReciproca,
    DeudorMorosoBDME,
    AcuerdoPagoBDME,
    PreguntaECIC,
    EvaluacionECIC,
    RespuestaECIC,
    ReporteGenerado,
    CalendarioReportes,
)


# ━━━ Centro de Servicio (SUI) ━━━

class CentroServicioSerializer(serializers.ModelSerializer):
    servicio_display = serializers.CharField(source='get_codigo_display', read_only=True)

    class Meta:
        model = CentroServicio
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


# ━━━ Entidades Recíprocas (CHIP) ━━━

class EntidadPublicaCGNSerializer(serializers.ModelSerializer):
    tipo_entidad_display = serializers.CharField(source='get_tipo_entidad_display', read_only=True)

    class Meta:
        model = EntidadPublicaCGN
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class ReglaEliminacionReciprocaSerializer(serializers.ModelSerializer):
    cuenta_fuente_codigo = serializers.CharField(
        source='cuenta_fuente.codigo', read_only=True
    )
    cuenta_fuente_nombre = serializers.CharField(
        source='cuenta_fuente.denominacion', read_only=True
    )

    class Meta:
        model = ReglaEliminacionReciproca
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class OperacionReciprocaSerializer(serializers.ModelSerializer):
    entidad_nombre = serializers.CharField(
        source='entidad_reciproca.nombre', read_only=True
    )
    entidad_codigo_cgn = serializers.CharField(
        source='entidad_reciproca.codigo_cgn', read_only=True
    )
    cuenta_codigo = serializers.CharField(
        source='cuenta.codigo', read_only=True
    )
    cuenta_nombre = serializers.CharField(
        source='cuenta.denominacion', read_only=True
    )
    regla_codigo = serializers.CharField(
        source='regla.codigo_regla', read_only=True
    )
    comprobante_numero = serializers.CharField(
        source='comprobante.numero', read_only=True
    )

    class Meta:
        model = OperacionReciproca
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


# ━━━ BDME ━━━

class AcuerdoPagoBDMESerializer(serializers.ModelSerializer):
    class Meta:
        model = AcuerdoPagoBDME
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class DeudorMorosoBDMESerializer(serializers.ModelSerializer):
    condicion_display = serializers.CharField(
        source='get_condicion_display', read_only=True
    )
    naturaleza_display = serializers.CharField(
        source='get_naturaleza_display', read_only=True
    )
    tipo_id_display = serializers.CharField(
        source='get_tipo_identificacion_display', read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_deuda_display', read_only=True
    )
    acuerdos_pago = AcuerdoPagoBDMESerializer(many=True, read_only=True)

    class Meta:
        model = DeudorMorosoBDME
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


# ━━━ ECIC ━━━

class PreguntaECICSerializer(serializers.ModelSerializer):
    categoria_display = serializers.CharField(
        source='get_categoria_display', read_only=True
    )

    class Meta:
        model = PreguntaECIC
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class RespuestaECICSerializer(serializers.ModelSerializer):
    pregunta_texto = serializers.CharField(
        source='pregunta.texto', read_only=True
    )
    pregunta_codigo = serializers.CharField(
        source='pregunta.codigo', read_only=True
    )
    pregunta_categoria = serializers.CharField(
        source='pregunta.get_categoria_display', read_only=True
    )

    class Meta:
        model = RespuestaECIC
        fields = '__all__'
        read_only_fields = (
            'created_at', 'updated_at',
            'puntaje_existencia', 'puntaje_efectividad', 'puntaje_total',
        )


class EvaluacionECICSerializer(serializers.ModelSerializer):
    respuestas = RespuestaECICSerializer(many=True, read_only=True)
    total_preguntas = serializers.SerializerMethodField()

    class Meta:
        model = EvaluacionECIC
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'calificacion_total')

    def get_total_preguntas(self, obj):
        return obj.respuestas.count()


# ━━━ Control de Reportes ━━━

class ReporteGeneradoSerializer(serializers.ModelSerializer):
    plataforma_display = serializers.CharField(
        source='get_plataforma_display', read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True
    )
    formato_display = serializers.CharField(
        source='get_formato_archivo_display', read_only=True
    )

    class Meta:
        model = ReporteGenerado
        fields = '__all__'
        read_only_fields = (
            'created_at', 'updated_at',
            'fecha_generacion', 'tamano_bytes',
        )


class CalendarioReportesSerializer(serializers.ModelSerializer):
    dias_restantes = serializers.SerializerMethodField()
    estado_alerta = serializers.SerializerMethodField()
    reporte_detalle = ReporteGeneradoSerializer(
        source='reporte', read_only=True
    )

    class Meta:
        model = CalendarioReportes
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

    def get_dias_restantes(self, obj):
        from datetime import date
        delta = obj.fecha_limite - date.today()
        return delta.days

    def get_estado_alerta(self, obj):
        """
        Determina alerta visual:
          - 'critico'   → ≤ 5 días
          - 'urgente'   → ≤ 15 días
          - 'proximo'   → ≤ 30 días
          - 'normal'    → > 30 días
          - 'completado'→ ya enviado
        """
        if obj.completado:
            return 'completado'
        from datetime import date
        dias = (obj.fecha_limite - date.today()).days
        if dias <= 5:
            return 'critico'
        elif dias <= 15:
            return 'urgente'
        elif dias <= 30:
            return 'proximo'
        return 'normal'
