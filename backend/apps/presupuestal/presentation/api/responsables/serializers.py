"""
Serializers para Responsables de Documentos del Sistema
"""
from rest_framework import serializers
from apps.presupuestal.infrastructure.models.responsable_documento import (
    ResponsableDocumento,
    TipoResponsable,
    RolEnDocumento,
)

# Todos los campos rol_en_* del modelo agrupados por módulo
ROLES_PRESUPUESTAL = ['rol_en_cdp', 'rol_en_rp', 'rol_en_obligacion', 'rol_en_pago']
ROLES_CONTABILIDAD = ['rol_en_comprobante_egreso', 'rol_en_comprobante_pila']
ROLES_NOMINA = ['rol_en_nomina', 'rol_en_liquidacion_laboral', 'rol_en_prima_cesantias']
ROLES_CONTRATACION = [
    'rol_en_estudio_previo', 'rol_en_contrato', 'rol_en_acta_inicio',
    'rol_en_informe_supervision', 'rol_en_acta_liquidacion_contrato'
]
ROLES_COMERCIAL = ['rol_en_factura_comercial', 'rol_en_acuerdo_pago']

ALL_ROL_FIELDS = (
    ROLES_PRESUPUESTAL + ROLES_CONTABILIDAD + ROLES_NOMINA +
    ROLES_CONTRATACION + ROLES_COMERCIAL
)


class BeneficiarioSimpleSerializer(serializers.Serializer):
    """Serializer simple para datos de beneficiario"""
    id = serializers.IntegerField()
    nombre_completo = serializers.CharField()


class ResponsableDocumentoListSerializer(serializers.ModelSerializer):
    """Serializer para listado de responsables"""
    tipo_responsable_display = serializers.CharField(
        source='get_tipo_responsable_display', read_only=True
    )
    # Display fields para presupuestal
    rol_en_cdp_display = serializers.CharField(
        source='get_rol_en_cdp_display', read_only=True
    )
    rol_en_rp_display = serializers.CharField(
        source='get_rol_en_rp_display', read_only=True
    )
    rol_en_obligacion_display = serializers.CharField(
        source='get_rol_en_obligacion_display', read_only=True
    )
    rol_en_pago_display = serializers.CharField(
        source='get_rol_en_pago_display', read_only=True
    )
    # Display fields para contabilidad
    rol_en_comprobante_egreso_display = serializers.CharField(
        source='get_rol_en_comprobante_egreso_display', read_only=True
    )
    rol_en_comprobante_pila_display = serializers.CharField(
        source='get_rol_en_comprobante_pila_display', read_only=True
    )
    # Display fields para nómina
    rol_en_nomina_display = serializers.CharField(
        source='get_rol_en_nomina_display', read_only=True
    )
    rol_en_liquidacion_laboral_display = serializers.CharField(
        source='get_rol_en_liquidacion_laboral_display', read_only=True
    )
    rol_en_prima_cesantias_display = serializers.CharField(
        source='get_rol_en_prima_cesantias_display', read_only=True
    )
    # Display fields para contratación
    rol_en_estudio_previo_display = serializers.CharField(
        source='get_rol_en_estudio_previo_display', read_only=True
    )
    rol_en_contrato_display = serializers.CharField(
        source='get_rol_en_contrato_display', read_only=True
    )
    rol_en_acta_inicio_display = serializers.CharField(
        source='get_rol_en_acta_inicio_display', read_only=True
    )
    rol_en_informe_supervision_display = serializers.CharField(
        source='get_rol_en_informe_supervision_display', read_only=True
    )
    rol_en_acta_liquidacion_contrato_display = serializers.CharField(
        source='get_rol_en_acta_liquidacion_contrato_display', read_only=True
    )
    # Display fields para comercial
    rol_en_factura_comercial_display = serializers.CharField(
        source='get_rol_en_factura_comercial_display', read_only=True
    )
    rol_en_acuerdo_pago_display = serializers.CharField(
        source='get_rol_en_acuerdo_pago_display', read_only=True
    )
    beneficiario = BeneficiarioSimpleSerializer(read_only=True)
    nombre_completo = serializers.CharField(read_only=True)
    cargo = serializers.CharField(read_only=True)

    class Meta:
        model = ResponsableDocumento
        fields = [
            'id',
            'tipo_responsable',
            'tipo_responsable_display',
            'nombre_manual',
            'cargo_manual',
            'beneficiario',
            'nombre_completo',
            'cargo',
            # Presupuestal
            'rol_en_cdp', 'rol_en_cdp_display',
            'rol_en_rp', 'rol_en_rp_display',
            'rol_en_obligacion', 'rol_en_obligacion_display',
            'rol_en_pago', 'rol_en_pago_display',
            # Contabilidad
            'rol_en_comprobante_egreso', 'rol_en_comprobante_egreso_display',
            'rol_en_comprobante_pila', 'rol_en_comprobante_pila_display',
            # Nómina
            'rol_en_nomina', 'rol_en_nomina_display',
            'rol_en_liquidacion_laboral', 'rol_en_liquidacion_laboral_display',
            'rol_en_prima_cesantias', 'rol_en_prima_cesantias_display',
            # Contratación
            'rol_en_estudio_previo', 'rol_en_estudio_previo_display',
            'rol_en_contrato', 'rol_en_contrato_display',
            'rol_en_acta_inicio', 'rol_en_acta_inicio_display',
            'rol_en_informe_supervision', 'rol_en_informe_supervision_display',
            'rol_en_acta_liquidacion_contrato', 'rol_en_acta_liquidacion_contrato_display',
            # Comercial
            'rol_en_factura_comercial', 'rol_en_factura_comercial_display',
            'rol_en_acuerdo_pago', 'rol_en_acuerdo_pago_display',
            # Control
            'es_activo',
            'orden_visualizacion',
            'observaciones',
        ]


class ResponsableDocumentoCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer para crear/actualizar responsables — soporta arrays de roles por documento"""

    # Campos write_only para cada documento (un único valor por radio button)
    roles_cdp = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_rp = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_obligacion = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_pago = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_comprobante_egreso = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_comprobante_pila = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_nomina = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_liquidacion_laboral = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_prima_cesantias = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_estudio_previo = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_contrato = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_acta_inicio = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_informe_supervision = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_acta_liquidacion_contrato = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_factura_comercial = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    roles_acuerdo_pago = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)

    class Meta:
        model = ResponsableDocumento
        fields = [
            'tipo_responsable', 'nombre_manual', 'cargo_manual', 'beneficiario',
            # Campos reales del modelo
            *ALL_ROL_FIELDS,
            'es_activo', 'orden_visualizacion', 'observaciones',
            # Arrays write_only
            'roles_cdp', 'roles_rp', 'roles_obligacion', 'roles_pago',
            'roles_comprobante_egreso', 'roles_comprobante_pila',
            'roles_nomina', 'roles_liquidacion_laboral', 'roles_prima_cesantias',
            'roles_estudio_previo', 'roles_contrato', 'roles_acta_inicio',
            'roles_informe_supervision', 'roles_acta_liquidacion_contrato',
            'roles_factura_comercial', 'roles_acuerdo_pago',
        ]

    # Mapeo array_key -> campo_del_modelo
    _ARRAY_TO_FIELD = {
        'roles_cdp': 'rol_en_cdp',
        'roles_rp': 'rol_en_rp',
        'roles_obligacion': 'rol_en_obligacion',
        'roles_pago': 'rol_en_pago',
        'roles_comprobante_egreso': 'rol_en_comprobante_egreso',
        'roles_comprobante_pila': 'rol_en_comprobante_pila',
        'roles_nomina': 'rol_en_nomina',
        'roles_liquidacion_laboral': 'rol_en_liquidacion_laboral',
        'roles_prima_cesantias': 'rol_en_prima_cesantias',
        'roles_estudio_previo': 'rol_en_estudio_previo',
        'roles_contrato': 'rol_en_contrato',
        'roles_acta_inicio': 'rol_en_acta_inicio',
        'roles_informe_supervision': 'rol_en_informe_supervision',
        'roles_acta_liquidacion_contrato': 'rol_en_acta_liquidacion_contrato',
        'roles_factura_comercial': 'rol_en_factura_comercial',
        'roles_acuerdo_pago': 'rol_en_acuerdo_pago',
    }

    def validate(self, attrs):
        beneficiario = attrs.get('beneficiario')
        nombre_manual = attrs.get('nombre_manual')
        if not beneficiario and not nombre_manual:
            raise serializers.ValidationError(
                "Debe especificar un beneficiario o un nombre manual"
            )
        # Mapear campos write_only roles_* → campos reales del modelo rol_en_*
        for array_key, field_name in self._ARRAY_TO_FIELD.items():
            if array_key in attrs:
                val = attrs.pop(array_key)
                # val es ahora string o None; si está vacío se guarda como None
                attrs[field_name] = val if val else None
        return attrs


class TipoResponsableOptionSerializer(serializers.Serializer):
    """Serializer para opciones de tipo de responsable"""
    value = serializers.CharField()
    label = serializers.CharField()


class RolFirmaOptionSerializer(serializers.Serializer):
    """Serializer para opciones de rol de firma"""
    value = serializers.CharField()
    label = serializers.CharField()

