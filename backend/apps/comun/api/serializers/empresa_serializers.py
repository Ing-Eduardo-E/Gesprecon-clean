from rest_framework import serializers
from apps.comun.models import Empresa


class EmpresaSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Empresa"""
    
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    departamento_display = serializers.CharField(source='get_departamento_display', read_only=True)
    tipo_horario_display = serializers.CharField(source='get_tipo_horario_display', read_only=True)
    direccion_completa = serializers.CharField(read_only=True)
    razon_social_o_nombre = serializers.CharField(read_only=True)
    servicios_display = serializers.CharField(read_only=True)
    es_eice = serializers.BooleanField(read_only=True)
    es_publica = serializers.BooleanField(read_only=True)
    
    # Campos de licencia
    licencia_vigente = serializers.BooleanField(read_only=True)
    dias_restantes_licencia = serializers.IntegerField(read_only=True)
    estado_licencia = serializers.CharField(read_only=True)
    
    # URL completa del logotipo
    logotipo_url = serializers.SerializerMethodField()
    
    # Configuración de días laborales calculada
    dias_laborales_config = serializers.SerializerMethodField()
    
    def get_logotipo_url(self, obj):
        """Obtener URL completa del logotipo"""
        if obj.logotipo:
            # Retornar solo la ruta relativa, no la URL absoluta
            # Esto permite que funcione con el proxy de Vite
            return obj.logotipo.url
        return None
    
    def get_dias_laborales_config(self, obj):
        """Obtener configuración de días laborales calculada"""
        return obj.get_dias_laborales_config()
    
    class Meta:
        model = Empresa
        fields = [
            'id',
            'nombre',
            'razon_social',
            'razon_social_o_nombre',
            'nit',
            'tipo',
            'tipo_display',
            'departamento',
            'departamento_display',
            'ciudad',
            'direccion',
            'direccion_completa',
            'codigo_dane_municipio',
            'email',
            'telefono',
            'representante_legal',
            'cargo_representante',
            'servicios',
            'servicios_display',
            'nuid',
            'nups',
            'logotipo',
            'logotipo_url',  # Agregado campo logotipo_url
            'activa',
            'es_eice',
            'es_publica',
            'fecha_activacion_licencia',
            'fecha_vencimiento_licencia',
            'dias_licencia',
            'licencia_vigente',
            'dias_restantes_licencia',
            'estado_licencia',
            'vigencia_actual',
            'anio_base_vigencia',
            'tipo_horario',
            'tipo_horario_display',
            'dias_laborales',
            'dias_laborales_config',  # Configuración calculada
            'ajustar_pagos_primeros_dias',
            'dia_limite_pago_mes',
            # Nuevos campos: Rango de días de pago (25-30 del mes)
            'dia_inicio_rango_pago',
            'dia_fin_rango_pago',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class EmpresaListSerializer(serializers.ModelSerializer):
    """Serializer simplificado para listados de empresas"""
    
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    estado_licencia = serializers.CharField(read_only=True)
    
    class Meta:
        model = Empresa
        fields = [
            'id',
            'nombre',
            'nit',
            'tipo',
            'tipo_display',
            'ciudad',
            'email',
            'activa',
            'estado_licencia',
        ]


class CrearEmpresaSerializer(serializers.ModelSerializer):
    """
    Serializer para crear empresa por SuperAdmin
    Permite escritura en campos que normalmente son read-only (nit, tipo, nuid, nups)
    """

    logotipo = serializers.ImageField(required=False, allow_null=True, write_only=True)

    class Meta:
        model = Empresa
        fields = [
            'nombre', 'razon_social', 'nit', 'tipo',
            'departamento', 'ciudad', 'codigo_dane_municipio',
            'direccion', 'email', 'telefono',
            'representante_legal', 'cargo_representante',
            'servicios', 'nuid', 'nups',
            'logotipo'
        ]

    def validate_nit(self, value):
        """Validar formato y unicidad del NIT"""
        if not value:
            raise serializers.ValidationError("El NIT es obligatorio")

        # Si no tiene guion, intentar agregarlo
        if '-' not in value:
            clean_nit = value.replace('.', '').replace(' ', '')
            if len(clean_nit) >= 10:
                value = f"{clean_nit[:-1]}-{clean_nit[-1]}"

        # Validar formato final
        import re
        if not re.match(r'^\d{9,12}-\d$', value):
            raise serializers.ValidationError(
                "NIT debe tener formato: 123456789-1 (9-12 dígitos, guion, 1 dígito verificador)"
            )

        # Validar unicidad
        if Empresa.objects.filter(nit=value).exists():
            raise serializers.ValidationError(f"Ya existe una empresa con NIT {value}")

        return value

    def validate_email(self, value):
        """Validar unicidad del email"""
        if Empresa.objects.filter(email=value).exists():
            raise serializers.ValidationError(f"Ya existe una empresa con email {value}")
        return value

    def validate_nuid(self, value):
        """Validar unicidad del NUID si se proporciona"""
        if value:
            if Empresa.objects.filter(nuid=value).exists():
                raise serializers.ValidationError(f"Ya existe una empresa con NUID {value}")
        return value

    def validate_nups(self, value):
        """Validar unicidad del NUPS si se proporciona"""
        if value:
            if Empresa.objects.filter(nups=value).exists():
                raise serializers.ValidationError(f"Ya existe una empresa con NUPS {value}")
        return value


class ActualizarEmpresaSerializer(serializers.ModelSerializer):
    """Serializer para actualizar información básica de empresa"""

    logotipo = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Empresa
        fields = [
            'nombre', 'razon_social', 'email', 'telefono', 'direccion',
            'representante_legal', 'cargo_representante',
            'departamento', 'ciudad', 'codigo_dane_municipio', 'servicios',
            'tipo_horario', 'dias_laborales', 
            'ajustar_pagos_primeros_dias', 'dia_limite_pago_mes',
            'logotipo'
        ]
