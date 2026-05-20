from rest_framework import serializers
from ..models import Deudor, TipoDeudor, TipoIdentificacion, TipoPersona, EstadoDeudor


class DeudorSerializer(serializers.ModelSerializer):
    """Serializer completo para Deudor"""
    nombre_completo = serializers.ReadOnlyField()
    identificacion_completa = serializers.ReadOnlyField()
    tipo_deudor_display = serializers.CharField(source='get_tipo_deudor_display', read_only=True)
    tipo_persona_display = serializers.CharField(source='get_tipo_persona_display', read_only=True)
    tipo_identificacion_display = serializers.CharField(source='get_tipo_identificacion_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    class Meta:
        model = Deudor
        fields = [
            'id', 'empresa',
            # Tipo y clasificación
            'tipo_deudor', 'tipo_deudor_display',
            'tipo_persona', 'tipo_persona_display',
            # Identificación
            'tipo_identificacion', 'tipo_identificacion_display',
            'numero_identificacion', 'digito_verificacion',
            # Nombres
            'primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
            'razon_social',
            # Calculados
            'nombre_completo', 'identificacion_completa',
            # Dirección
            'direccion', 'ciudad', 'departamento',
            # Contacto
            'telefono', 'celular', 'email',
            # EICE
            'codigo_cliente', 'numero_cuenta_servicio', 'estrato', 'zona', 'ruta',
            # Estado
            'estado', 'estado_display',
            # Otros
            'observaciones',
            # Auditoría
            'created_at', 'updated_at', 'created_by', 'updated_by'
        ]
        read_only_fields = ['created_at', 'updated_at', 'created_by', 'updated_by']


class DeudorListSerializer(serializers.ModelSerializer):
    """Serializer reducido para listas"""
    nombre_completo = serializers.ReadOnlyField()
    identificacion_completa = serializers.ReadOnlyField()
    tipo_deudor_display = serializers.CharField(source='get_tipo_deudor_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    class Meta:
        model = Deudor
        fields = [
            'id', 'numero_identificacion', 'nombre_completo', 'identificacion_completa',
            'tipo_deudor', 'tipo_deudor_display', 'estado', 'estado_display',
            'telefono', 'email', 'codigo_cliente'
        ]


class DeudorSelectSerializer(serializers.ModelSerializer):
    """Serializer mínimo para selectores/combos"""
    nombre_completo = serializers.ReadOnlyField()
    identificacion_completa = serializers.ReadOnlyField()
    label = serializers.SerializerMethodField()
    value = serializers.IntegerField(source='id', read_only=True)

    class Meta:
        model = Deudor
        fields = ['id', 'value', 'label', 'numero_identificacion', 'nombre_completo', 'identificacion_completa']

    def get_label(self, obj):
        return f"{obj.numero_identificacion} - {obj.nombre_completo}"


class DeudorCreateSerializer(serializers.ModelSerializer):
    """Serializer para creación de deudores"""
    # empresa es opcional porque se asigna automáticamente desde el usuario autenticado
    empresa = serializers.PrimaryKeyRelatedField(read_only=True)
    
    class Meta:
        model = Deudor
        fields = [
            'empresa', 'tipo_deudor', 'tipo_persona',
            'tipo_identificacion', 'numero_identificacion', 'digito_verificacion',
            'primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
            'razon_social', 'direccion', 'ciudad', 'departamento',
            'telefono', 'celular', 'email',
            'codigo_cliente', 'numero_cuenta_servicio', 'estrato', 'zona', 'ruta',
            'estado', 'observaciones'
        ]

    def validate(self, attrs):
        tipo_persona = attrs.get('tipo_persona')
        
        if tipo_persona == TipoPersona.NATURAL:
            if not attrs.get('primer_nombre') or not attrs.get('primer_apellido'):
                raise serializers.ValidationError({
                    'tipo_persona': 'Persona natural requiere primer nombre y primer apellido'
                })
        elif tipo_persona == TipoPersona.JURIDICA:
            if not attrs.get('razon_social'):
                raise serializers.ValidationError({
                    'razon_social': 'Persona jurídica requiere razón social'
                })
        
        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['updated_by'] = request.user
        return super().update(instance, validated_data)


class DeudorImportSerializer(serializers.Serializer):
    """Serializer para importación masiva desde Excel"""
    tipo_deudor = serializers.ChoiceField(choices=TipoDeudor.choices)
    tipo_persona = serializers.ChoiceField(choices=TipoPersona.choices)
    tipo_identificacion = serializers.ChoiceField(choices=TipoIdentificacion.choices)
    numero_identificacion = serializers.CharField(max_length=50)
    digito_verificacion = serializers.CharField(max_length=1, required=False, allow_blank=True)
    
    # Persona Natural
    primer_nombre = serializers.CharField(max_length=50, required=False, allow_blank=True)
    segundo_nombre = serializers.CharField(max_length=50, required=False, allow_blank=True)
    primer_apellido = serializers.CharField(max_length=50, required=False, allow_blank=True)
    segundo_apellido = serializers.CharField(max_length=50, required=False, allow_blank=True)
    
    # Persona Jurídica
    razon_social = serializers.CharField(max_length=200, required=False, allow_blank=True)
    
    # Dirección
    direccion = serializers.CharField(max_length=200)
    ciudad = serializers.CharField(max_length=100, required=False, allow_blank=True)
    departamento = serializers.CharField(max_length=100, required=False, allow_blank=True)
    
    # Contacto
    telefono = serializers.CharField(max_length=20, required=False, allow_blank=True)
    celular = serializers.CharField(max_length=20, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    
    # EICE
    codigo_cliente = serializers.CharField(max_length=50, required=False, allow_blank=True)
    numero_cuenta_servicio = serializers.CharField(max_length=50, required=False, allow_blank=True)
    estrato = serializers.IntegerField(min_value=1, max_value=6, required=False, allow_null=True)
    zona = serializers.CharField(max_length=100, required=False, allow_blank=True)
    ruta = serializers.CharField(max_length=50, required=False, allow_blank=True)
