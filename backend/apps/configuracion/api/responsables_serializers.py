"""
Serializers para Etapa E4 — API REST de ResponsableSistema.

Expone CRUD del modelo nuevo con:
- Lista compacta para selectores (`ResponsableSistemaListSerializer`).
- Detalle/creación/edición con roles M:N (`ResponsableSistemaCreateUpdateSerializer`).
- PII protegida: `numero_tarjeta_profesional` solo se expone a usuarios con permiso explícito.
"""
from __future__ import annotations

from rest_framework import serializers

from apps.configuracion.models import (
    ResponsableSistema,
    ResponsableRolDocumento,
    RolEnDocumento,
    TipoDocumentoFirmable,
    TipoResponsable,
    TipoVinculo,
)


class ResponsableRolDocumentoSerializer(serializers.ModelSerializer):
    """Cada par (tipo_documento, rol) asignado al responsable."""

    class Meta:
        model = ResponsableRolDocumento
        fields = ['tipo_documento', 'rol', 'orden']


class ResponsableSistemaListSerializer(serializers.ModelSerializer):
    """Lista compacta para selectores y dropdowns."""
    nombre_completo = serializers.CharField(read_only=True)
    cargo = serializers.CharField(read_only=True)
    tipo_responsable_display = serializers.CharField(
        source='get_tipo_responsable_display', read_only=True,
    )
    tipo_vinculo_display = serializers.CharField(
        source='get_tipo_vinculo_display', read_only=True,
    )
    contrato_ops_vigente = serializers.BooleanField(read_only=True)

    class Meta:
        model = ResponsableSistema
        fields = [
            'id',
            'tipo_responsable', 'tipo_responsable_display',
            'tipo_vinculo', 'tipo_vinculo_display',
            'beneficiario',
            'nombre_manual', 'cargo_manual',
            'nombre_completo', 'cargo',
            'es_activo', 'orden_visualizacion',
            'contrato_ops_vigente',
        ]


class ResponsableSistemaDetailSerializer(serializers.ModelSerializer):
    """Detalle completo. PII (`numero_tarjeta_profesional`) protegida."""
    roles_documento = ResponsableRolDocumentoSerializer(many=True, read_only=True)
    nombre_completo = serializers.CharField(read_only=True)
    cargo = serializers.CharField(read_only=True)
    contrato_ops_vigente = serializers.BooleanField(read_only=True)
    tipo_responsable_display = serializers.CharField(
        source='get_tipo_responsable_display', read_only=True,
    )

    class Meta:
        model = ResponsableSistema
        fields = [
            'id', 'empresa',
            'tipo_responsable', 'tipo_responsable_display',
            'tipo_vinculo',
            'beneficiario',
            'nombre_manual', 'cargo_manual',
            'numero_tarjeta_profesional',  # PII — filtrar en to_representation si no autorizado
            'numero_contrato_ops', 'fecha_inicio_ops', 'fecha_fin_ops',
            'es_activo', 'orden_visualizacion', 'observaciones',
            'roles_documento',
            'nombre_completo', 'cargo', 'contrato_ops_vigente',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['empresa', 'created_at', 'updated_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get('request')
        user = getattr(request, 'user', None) if request else None
        # Mostrar PII solo si el usuario tiene permiso 'configuracion.ver_pii_responsables'
        # o es superusuario. Usamos getattr para tolerar usuarios anónimos en tests.
        autorizado = bool(
            user
            and getattr(user, 'is_authenticated', False)
            and (
                getattr(user, 'is_superuser', False)
                or user.has_perm('configuracion.ver_pii_responsables')
            )
        )
        if not autorizado and data.get('numero_tarjeta_profesional'):
            data['numero_tarjeta_profesional'] = '***'
        return data


class ResponsableSistemaCreateUpdateSerializer(serializers.ModelSerializer):
    """Para POST/PUT/PATCH. Acepta `roles_documento` como lista de dicts."""
    roles_documento = ResponsableRolDocumentoSerializer(many=True, required=False)

    class Meta:
        model = ResponsableSistema
        fields = [
            'id',
            'tipo_responsable', 'tipo_vinculo',
            'beneficiario',
            'nombre_manual', 'cargo_manual',
            'numero_tarjeta_profesional',
            'numero_contrato_ops', 'fecha_inicio_ops', 'fecha_fin_ops',
            'es_activo', 'orden_visualizacion', 'observaciones',
            'roles_documento',
        ]

    def validate(self, attrs):
        nombre = attrs.get('nombre_manual', getattr(self.instance, 'nombre_manual', '') or '')
        beneficiario = attrs.get('beneficiario', getattr(self.instance, 'beneficiario', None))
        if not beneficiario and not nombre:
            raise serializers.ValidationError(
                'Debe especificar un beneficiario o un nombre manual.'
            )
        # OPS: validar fechas
        tipo_vinculo = attrs.get('tipo_vinculo', getattr(self.instance, 'tipo_vinculo', None))
        if tipo_vinculo == TipoVinculo.OPS:
            f_ini = attrs.get('fecha_inicio_ops', getattr(self.instance, 'fecha_inicio_ops', None))
            f_fin = attrs.get('fecha_fin_ops', getattr(self.instance, 'fecha_fin_ops', None))
            if f_ini and f_fin and f_ini > f_fin:
                raise serializers.ValidationError(
                    {'fecha_fin_ops': 'No puede ser anterior a fecha_inicio_ops.'}
                )
        return attrs

    def create(self, validated_data):
        roles = validated_data.pop('roles_documento', [])
        instance = ResponsableSistema.objects.create(**validated_data)
        for rol in roles:
            ResponsableRolDocumento.objects.create(responsable=instance, **rol)
        return instance

    def update(self, instance, validated_data):
        roles = validated_data.pop('roles_documento', None)
        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()
        if roles is not None:
            # Reemplazo total — coherente con el comportamiento del dual-write.
            instance.roles_documento.all().delete()
            for rol in roles:
                ResponsableRolDocumento.objects.create(responsable=instance, **rol)
        return instance


class TipoResponsableOptionSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()


class RolEnDocumentoOptionSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()


class TipoDocumentoFirmableOptionSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()
