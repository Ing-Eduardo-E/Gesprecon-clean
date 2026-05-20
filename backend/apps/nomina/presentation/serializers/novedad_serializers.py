"""
SERIALIZERS: Novedades
Serializers para la gestión de novedades (incapacidades, horas extras, licencias, etc.)
Adaptados a la estructura donde Novedad es un modelo flat con campos condicionales.
"""

from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.novedades import (
    DeduccionFija,
    Embargo,
    Novedad,
    Prestamo,
)
from rest_framework import serializers

# ============================================
# SERIALIZERS: Novedad Principal
# ============================================

class NovedadListSerializer(serializers.ModelSerializer):
    """Serializer para listar novedades (resumen)"""
    empleado_nombre = serializers.CharField(source='empleado.nombre_completo', read_only=True)
    empleado_codigo = serializers.CharField(source='empleado.codigo', read_only=True)
    tipo_nombre = serializers.CharField(source='get_tipo_display', read_only=True)
    categoria_nombre = serializers.CharField(source='get_categoria_display', read_only=True)

    class Meta:
        model = Novedad
        fields = [
            'id', 'empleado_id', 'empleado_nombre', 'empleado_codigo',
            'tipo', 'tipo_nombre', 'categoria', 'categoria_nombre',
            'clasificacion_operativa', 'frecuencia',
            'fecha_inicio', 'fecha_fin', 'cantidad', 'valor',
            'estado',
            # Recobro EPS/ARL
            'genera_recobro', 'tipo_entidad_recobro', 'recobro_cobrado',
            'created_at',
        ]


class NovedadDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle completo de novedad"""
    empleado_nombre = serializers.CharField(source='empleado.nombre_completo', read_only=True)
    empleado_codigo = serializers.CharField(source='empleado.codigo', read_only=True)
    tipo_nombre = serializers.CharField(source='get_tipo_display', read_only=True)
    categoria_nombre = serializers.CharField(source='get_categoria_display', read_only=True)

    class Meta:
        model = Novedad
        fields = [
            'id', 'empresa_id', 'empleado_id', 'empleado_nombre', 'empleado_codigo',
            'periodo_id',
            # Clasificación
            'tipo', 'tipo_nombre', 'categoria', 'categoria_nombre',
            'clasificacion_operativa', 'descripcion',
            # Valores
            'valor', 'cantidad', 'porcentaje',
            # Fechas
            'fecha_inicio', 'fecha_fin', 'frecuencia',
            'numero_cuotas', 'cuota_actual',
            # Control
            'estado', 'afecta_ibc', 'afecta_provision',
            # Datos incapacidad
            'diagnostico', 'codigo_diagnostico', 'entidad_pago',
            # Recobro EPS/ARL
            'genera_recobro', 'tipo_entidad_recobro', 'valor_recobro_esperado', 'recobro_cobrado',
            # Datos embargo
            'numero_proceso', 'juzgado', 'beneficiario_embargo',
            # Datos libranza
            'entidad_financiera', 'numero_obligacion',
            # Auditoría
            'observaciones', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# Tipos que dan derecho a recobro por parte de la empresa
_TIPOS_RECOBRO_EPS = frozenset({
    'incapacidad_enfermedad_general',
    'incapacidad_maternidad',
    'incapacidad_paternidad',
    'licencia_maternidad',
    'licencia_paternidad',
})
_TIPOS_RECOBRO_ARL = frozenset({
    'incapacidad_accidente_trabajo',
    'incapacidad_enfermedad_laboral',
})


class NovedadCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear novedades"""

    class Meta:
        model = Novedad
        fields = [
            'empleado_id', 'periodo_id',
            'tipo', 'categoria', 'clasificacion_operativa', 'descripcion',
            'valor', 'cantidad', 'porcentaje',
            'fecha_inicio', 'fecha_fin', 'frecuencia',
            'numero_cuotas',
            'afecta_ibc', 'afecta_provision',
            # Incapacidad
            'diagnostico', 'codigo_diagnostico', 'entidad_pago',
            # Recobro EPS/ARL (valor_recobro_esperado editable; genera_recobro y
            # tipo_entidad_recobro se auto-asignan según el tipo de novedad)
            'valor_recobro_esperado',
            # Embargo
            'numero_proceso', 'juzgado', 'beneficiario_embargo',
            # Libranza
            'entidad_financiera', 'numero_obligacion',
            'observaciones',
        ]

    def validate(self, data):
        """Validaciones de la novedad"""
        # Validar fechas
        fecha_inicio = data.get('fecha_inicio')
        fecha_fin = data.get('fecha_fin')
        if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
            raise serializers.ValidationError({
                'fecha_fin': 'La fecha fin debe ser posterior a la fecha inicio'
            })

        # Validar valor positivo
        valor = data.get('valor', 0)
        if valor < 0:
            raise serializers.ValidationError({
                'valor': 'El valor no puede ser negativo'
            })

        # Auto-asignar campos de recobro según tipo de novedad
        tipo = data.get('tipo', '')
        if tipo in _TIPOS_RECOBRO_EPS:
            data['genera_recobro'] = True
            data.setdefault('tipo_entidad_recobro', 'eps')
        elif tipo in _TIPOS_RECOBRO_ARL:
            data['genera_recobro'] = True
            data.setdefault('tipo_entidad_recobro', 'arl')
        else:
            data['genera_recobro'] = False
            data['tipo_entidad_recobro'] = None

        return data


class AprobarNovedadSerializer(serializers.Serializer):
    """Serializer para aprobar novedad"""
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )


class RechazarNovedadSerializer(serializers.Serializer):
    """Serializer para rechazar novedad"""
    motivo = serializers.CharField(
        max_length=500,
        help_text='Motivo del rechazo'
    )


# ============================================
# SERIALIZERS: Deducciones Fijas
# ============================================

class DeduccionFijaSerializer(serializers.ModelSerializer):
    """Serializer para deducciones fijas"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    tipo_nombre = serializers.CharField(source='get_tipo_display', read_only=True)

    class Meta:
        model = DeduccionFija
        fields = [
            'id', 'empleado_id', 'empleado_nombre',
            'tipo', 'tipo_nombre', 'descripcion',
            'valor', 'porcentaje',
            'beneficiario', 'nit_beneficiario', 'numero_cuenta',
            'fecha_inicio', 'fecha_fin', 'activa',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DeduccionFijaCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear deducciones fijas"""

    class Meta:
        model = DeduccionFija
        fields = [
            'empleado_id', 'tipo', 'descripcion',
            'valor', 'porcentaje',
            'beneficiario', 'nit_beneficiario', 'numero_cuenta',
            'fecha_inicio', 'fecha_fin',
        ]

    def validate(self, data):
        """Validaciones"""
        valor = data.get('valor')
        porcentaje = data.get('porcentaje')

        if not valor and not porcentaje:
            raise serializers.ValidationError(
                'Debe especificar un valor fijo o un porcentaje'
            )

        return data


# ============================================
# SERIALIZERS: Préstamos
# ============================================

class PrestamoSerializer(serializers.ModelSerializer):
    """Serializer para préstamos"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    tipo_nombre = serializers.CharField(source='get_tipo_display', read_only=True)
    progreso_pago = serializers.SerializerMethodField()

    class Meta:
        model = Prestamo
        fields = [
            'id', 'empleado_id', 'empleado_nombre',
            'tipo', 'tipo_nombre', 'descripcion',
            'entidad', 'numero_obligacion',
            'valor_total', 'valor_cuota', 'numero_cuotas',
            'cuotas_pagadas', 'saldo_pendiente',
            'fecha_inicio', 'fecha_fin',
            'estado', 'progreso_pago',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'cuotas_pagadas', 'saldo_pendiente', 'created_at', 'updated_at']

    def get_progreso_pago(self, obj):
        if obj.numero_cuotas and obj.numero_cuotas > 0:
            return {
                'cuotas_pagadas': obj.cuotas_pagadas,
                'cuotas_pendientes': obj.numero_cuotas - obj.cuotas_pagadas,
                'porcentaje': round((obj.cuotas_pagadas / obj.numero_cuotas) * 100, 2),
                'saldo': m2(obj.saldo_pendiente or 0),
            }
        return None


class PrestamoCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear préstamos"""

    class Meta:
        model = Prestamo
        fields = [
            'empleado_id', 'tipo', 'descripcion',
            'entidad', 'numero_obligacion',
            'valor_total', 'valor_cuota', 'numero_cuotas',
            'fecha_inicio', 'fecha_fin',
        ]

    def validate_valor_total(self, value):
        if value <= 0:
            raise serializers.ValidationError('El monto debe ser mayor a cero')
        return value

    def validate_numero_cuotas(self, value):
        if value <= 0:
            raise serializers.ValidationError('El número de cuotas debe ser mayor a cero')
        return value

    def create(self, validated_data):
        """Calcula saldo pendiente inicial"""
        validated_data['saldo_pendiente'] = validated_data['valor_total']
        return super().create(validated_data)


class AprobarPrestamoSerializer(serializers.Serializer):
    """Serializer para aprobar préstamo"""
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )


# ============================================
# SERIALIZERS: Embargos
# ============================================

class EmbargoSerializer(serializers.ModelSerializer):
    """Serializer para embargos"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    tipo_nombre = serializers.CharField(source='get_tipo_display', read_only=True)

    class Meta:
        model = Embargo
        fields = [
            'id', 'empleado_id', 'empleado_nombre',
            'tipo', 'tipo_nombre',
            'numero_proceso', 'juzgado', 'beneficiario', 'cedula_beneficiario',
            'valor_total', 'valor_cuota', 'porcentaje', 'saldo_descontado',
            'entidad_bancaria', 'tipo_cuenta', 'numero_cuenta',
            'fecha_inicio', 'fecha_fin',
            'estado', 'observaciones',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'saldo_descontado', 'created_at', 'updated_at']


class EmbargoCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear embargos"""

    class Meta:
        model = Embargo
        fields = [
            'empleado_id', 'tipo',
            'numero_proceso', 'juzgado', 'beneficiario', 'cedula_beneficiario',
            'valor_total', 'valor_cuota', 'porcentaje',
            'entidad_bancaria', 'tipo_cuenta', 'numero_cuenta',
            'fecha_inicio', 'fecha_fin',
            'observaciones',
        ]

    def validate(self, data):
        """Validaciones de embargo"""
        tipo = data.get('tipo')
        porcentaje = data.get('porcentaje')

        if porcentaje:
            if tipo == 'alimentos':
                if porcentaje > 50:
                    raise serializers.ValidationError({
                        'porcentaje': 'El embargo por alimentos no puede exceder el 50%'
                    })
            else:
                if porcentaje > 20:
                    raise serializers.ValidationError({
                        'porcentaje': 'El embargo no puede exceder el 20% (excepto alimentos)'
                    })

        return data
