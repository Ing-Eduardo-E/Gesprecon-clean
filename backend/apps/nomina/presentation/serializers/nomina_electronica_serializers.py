"""
Serializers para Nómina Electrónica Colombia.

Serializers para la gestión de documentos de nómina electrónica DIAN.
"""


from apps.nomina.infrastructure.models import (
    ConfigNominaElectronica,
    DocumentoNominaElectronica,
)
from rest_framework import serializers


class DocumentoNEListSerializer(serializers.ModelSerializer):
    """Serializer para lista de documentos de nómina electrónica."""

    empleado_codigo = serializers.CharField(source='empleado.codigo', read_only=True)
    empleado_nombre = serializers.SerializerMethodField()
    periodo_codigo = serializers.CharField(source='periodo.codigo', read_only=True)
    estado_dian_display = serializers.CharField(
        source='get_estado_dian_display',
        read_only=True
    )
    tipo_documento_display = serializers.CharField(
        source='get_tipo_documento_display',
        read_only=True
    )

    class Meta:
        model = DocumentoNominaElectronica
        fields = [
            'id',
            'numero_completo',
            'tipo_documento',
            'tipo_documento_display',
            'empleado_codigo',
            'empleado_nombre',
            'periodo_codigo',
            'fecha_generacion',
            'fecha_emision',
            'devengados',
            'deducciones',
            'total_pagar',
            'estado_dian',
            'estado_dian_display',
            'cune',
            'intentos_envio',
            'created_at',
        ]

    def get_empleado_nombre(self, obj):
        """Obtiene nombre completo del empleado."""
        if obj.empleado and obj.empleado.beneficiario:
            return obj.empleado.beneficiario.nombre_completo
        return ''


class DocumentoNEDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle de documento de nómina electrónica."""

    empleado = serializers.SerializerMethodField()
    periodo = serializers.SerializerMethodField()
    estado_dian_display = serializers.CharField(
        source='get_estado_dian_display',
        read_only=True
    )
    tipo_documento_display = serializers.CharField(
        source='get_tipo_documento_display',
        read_only=True
    )
    documento_referencia_numero = serializers.SerializerMethodField()

    class Meta:
        model = DocumentoNominaElectronica
        fields = [
            'id',
            'numero_completo',
            'prefijo',
            'numero',
            'tipo_documento',
            'tipo_documento_display',
            'empleado',
            'periodo',
            'fecha_generacion',
            'fecha_emision',
            'fecha_inicio_pago',
            'fecha_fin_pago',
            'fecha_pago',
            'devengados',
            'deducciones',
            'total_pagar',
            'cune',
            'estado_dian',
            'estado_dian_display',
            'fecha_envio',
            'fecha_respuesta',
            'track_id',
            'codigo_respuesta',
            'mensaje_respuesta',
            'errores',
            'intentos_envio',
            'ultimo_error',
            'documento_referencia',
            'documento_referencia_numero',
            'observaciones',
            'created_at',
            'updated_at',
        ]

    def get_empleado(self, obj):
        """Retorna datos del empleado."""
        if not obj.empleado:
            return None

        beneficiario = obj.empleado.beneficiario
        return {
            'id': obj.empleado.id,
            'codigo': obj.empleado.codigo,
            'nombre_completo': beneficiario.nombre_completo if beneficiario else '',
            'tipo_identificacion': beneficiario.tipo_identificacion if beneficiario else '',
            'numero_identificacion': beneficiario.numero_identificacion if beneficiario else '',
            'cargo': obj.empleado.cargo,
        }

    def get_periodo(self, obj):
        """Retorna datos del periodo."""
        if not obj.periodo:
            return None

        return {
            'id': obj.periodo.id,
            'codigo': obj.periodo.codigo,
            'anio': obj.periodo.anio,
            'mes': obj.periodo.mes,
            'tipo_periodo': obj.periodo.tipo_periodo,
            'fecha_inicio': obj.periodo.fecha_inicio,
            'fecha_fin': obj.periodo.fecha_fin,
        }

    def get_documento_referencia_numero(self, obj):
        """Retorna número del documento de referencia."""
        if obj.documento_referencia:
            return obj.documento_referencia.numero_completo
        return None


class ConfigNESerializer(serializers.ModelSerializer):
    """Serializer para configuración de nómina electrónica."""

    ambiente_display = serializers.CharField(
        source='get_ambiente_display',
        read_only=True
    )
    proveedor_display = serializers.CharField(
        source='get_proveedor_display',
        read_only=True
    )

    class Meta:
        model = ConfigNominaElectronica
        fields = [
            'habilitado',
            'ambiente',
            'ambiente_display',
            'proveedor',
            'proveedor_display',
            'numero_resolucion',
            'fecha_resolucion',
            'prefijo',
            'rango_desde',
            'rango_hasta',
            'software_id',
            'software_pin',
            'test_set_id',
            'fecha_habilitacion',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['fecha_habilitacion', 'created_at', 'updated_at']
        extra_kwargs = {
            'software_pin': {'write_only': True},
            'certificado_password': {'write_only': True},
        }


class GenerarDocumentoSerializer(serializers.Serializer):
    """Serializer para generar documento de un empleado."""

    nomina_empleado_id = serializers.IntegerField(required=True)


class GenerarPeriodoSerializer(serializers.Serializer):
    """Serializer para generar documentos de un periodo."""

    periodo_id = serializers.IntegerField(required=True)
    empleados_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True,
    )


class EnviarDocumentoSerializer(serializers.Serializer):
    """Serializer para enviar documento a DIAN."""

    documento_id = serializers.IntegerField(required=True)


class NotaAjusteSerializer(serializers.Serializer):
    """Serializer para generar nota de ajuste."""

    documento_original_id = serializers.IntegerField(required=True)
    nomina_empleado_id = serializers.IntegerField(required=True)
    tipo_nota = serializers.ChoiceField(
        choices=['reemplazo', 'eliminacion'],
        default='reemplazo',
        required=False,
        help_text='Tipo de nota: reemplazo (corregir) o eliminacion (anular)'
    )


class EstadisticasNESerializer(serializers.Serializer):
    """Serializer para estadísticas de nómina electrónica."""

    total_nominas = serializers.IntegerField()
    total_documentos = serializers.IntegerField()
    pendientes_generar = serializers.IntegerField()
    por_estado = serializers.DictField(child=serializers.IntegerField())
    totales = serializers.DictField()


class ResultadoGeneracionSerializer(serializers.Serializer):
    """Serializer para resultado de generación."""

    exitoso = serializers.BooleanField()
    documento_id = serializers.IntegerField(allow_null=True)
    numero_documento = serializers.CharField()
    cune = serializers.CharField()
    mensaje = serializers.CharField()
    errores = serializers.ListField(child=serializers.CharField())


class ResultadoEnvioSerializer(serializers.Serializer):
    """Serializer para resultado de envío."""

    exitoso = serializers.BooleanField()
    documento_id = serializers.IntegerField()
    numero_documento = serializers.CharField()
    cune = serializers.CharField()
    track_id = serializers.CharField()
    estado_dian = serializers.CharField()
    mensaje = serializers.CharField()
    errores = serializers.ListField(child=serializers.CharField())
    tiempo_ms = serializers.IntegerField()


class ResumenGeneracionSerializer(serializers.Serializer):
    """Serializer para resumen de generación masiva."""

    total_procesados = serializers.IntegerField()
    exitosos = serializers.IntegerField()
    fallidos = serializers.IntegerField()
    resultados = ResultadoGeneracionSerializer(many=True)
