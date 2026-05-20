"""Serializers para IngresoReconocido (REC-YYYY-NNNN)
Sincronizado con frontend types: ingreso-reconocido.types.ts
"""
from decimal import Decimal
from rest_framework import serializers
from apps.comun.serializers.fields import NaiveDateField
from apps.presupuestal.models import IngresoReconocido


class IngresoReconocidoListSerializer(serializers.ModelSerializer):
    """
    Serializer para listar reconocimientos
    Campos alineados con IngresoReconocidoList del frontend
    """
    # Rubro - usar campos correctos de RubroPresupuestal
    rubro_codigo = serializers.CharField(source="rubro_ingreso.codigo_completo", read_only=True)
    rubro_nombre = serializers.CharField(source="rubro_ingreso.nombre_cuenta", read_only=True)
    
    # Deudor - campos del nuevo modelo Deudor (con fallback a tercero legacy)
    deudor_nit = serializers.SerializerMethodField()
    deudor_nombre = serializers.SerializerMethodField()
    
    # Legacy - mantener por compatibilidad
    tercero_nit = serializers.SerializerMethodField()
    tercero_nombre = serializers.SerializerMethodField()
    
    # Vigencia
    vigencia_anio = serializers.IntegerField(source="vigencia.anio", read_only=True)
    
    # Empresa
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    
    # Usuario
    reconocido_por_nombre = serializers.CharField(source="created_by.get_full_name", read_only=True)
    
    # Porcentaje calculado
    porcentaje_recaudado = serializers.SerializerMethodField()
    
    # Booleanos calculados
    esta_vencido = serializers.SerializerMethodField()
    puede_recaudarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()
    puede_modificarse = serializers.SerializerMethodField()
    tiene_modificaciones = serializers.SerializerMethodField()
    
    class Meta:
        model = IngresoReconocido
        fields = [
            "id",
            "numero_reconocimiento",
            "fecha_reconocimiento",
            "vigencia",
            "vigencia_anio",
            "empresa_nombre",
            "rubro_codigo",
            "rubro_nombre",
            "valor_reconocido",
            "valor_recaudado",
            "saldo_por_recaudar",
            "porcentaje_recaudado",
            "valor_original",
            "total_modificaciones",
            "deudor",
            "deudor_nit",
            "deudor_nombre",
            "tercero",
            "tercero_nit",
            "tercero_nombre",
            "concepto",
            "estado",
            "fecha_vencimiento",
            "dias_vencidos",
            "esta_vencido",
            "reconocido_por_nombre",
            "puede_recaudarse",
            "puede_anularse",
            "puede_modificarse",
            "tiene_modificaciones",
            "created_at",
        ]
    
    def get_deudor_nit(self, obj):
        if obj.deudor:
            return obj.deudor.numero_identificacion
        elif obj.tercero:
            return obj.tercero.numero_identificacion
        return None
    
    def get_deudor_nombre(self, obj):
        if obj.deudor:
            return obj.deudor.nombre_completo
        elif obj.tercero:
            return obj.tercero.razon_social or obj.tercero.nombre_completo
        return None
    
    # Legacy aliases
    def get_tercero_nit(self, obj):
        return self.get_deudor_nit(obj)
    
    def get_tercero_nombre(self, obj):
        return self.get_deudor_nombre(obj)
    
    def get_porcentaje_recaudado(self, obj):
        if obj.valor_reconocido and obj.valor_reconocido > 0:
            pct = (obj.valor_recaudado / obj.valor_reconocido) * 100
            return f"{pct:.2f}"
        return "0.00"
    
    def get_esta_vencido(self, obj):
        return obj.dias_vencidos > 0 if obj.dias_vencidos else False
    
    def get_puede_recaudarse(self, obj):
        return obj.estado in ['RECONOCIDO', 'RECAUDADO_PARCIAL'] and obj.saldo_por_recaudar > 0
    
    def get_puede_anularse(self, obj):
        return obj.estado == 'RECONOCIDO' and obj.valor_recaudado == 0
    
    def get_puede_modificarse(self, obj):
        return obj.puede_modificarse()
    
    def get_tiene_modificaciones(self, obj):
        return obj.tiene_modificaciones


class IngresoReconocidoDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado con recaudos asociados"""
    rubro_codigo = serializers.CharField(source="rubro_ingreso.codigo_completo", read_only=True)
    rubro_nombre = serializers.CharField(source="rubro_ingreso.nombre_cuenta", read_only=True)
    
    # Deudor - nuevo modelo
    deudor_nit = serializers.SerializerMethodField()
    deudor_nombre = serializers.SerializerMethodField()
    deudor_direccion = serializers.SerializerMethodField()
    deudor_telefono = serializers.SerializerMethodField()
    deudor_email = serializers.SerializerMethodField()
    
    # Legacy - mantener por compatibilidad
    tercero_nit = serializers.SerializerMethodField()
    tercero_nombre = serializers.SerializerMethodField()
    tercero_direccion = serializers.SerializerMethodField()
    tercero_telefono = serializers.SerializerMethodField()
    tercero_email = serializers.SerializerMethodField()
    
    vigencia_anio = serializers.IntegerField(source="vigencia.anio", read_only=True)
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    reconocido_por_nombre = serializers.CharField(source="created_by.get_full_name", read_only=True)
    anulado_por_nombre = serializers.SerializerMethodField()
    porcentaje_recaudado = serializers.SerializerMethodField()
    esta_vencido = serializers.SerializerMethodField()
    puede_recaudarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()
    puede_modificarse = serializers.SerializerMethodField()
    tiene_modificaciones = serializers.SerializerMethodField()
    recaudos = serializers.SerializerMethodField()
    
    class Meta:
        model = IngresoReconocido
        fields = [
            "id",
            "numero_reconocimiento",
            "fecha_reconocimiento",
            "vigencia",
            "vigencia_anio",
            "empresa_nombre",
            "ingreso_proyectado",
            "rubro_ingreso",
            "rubro_codigo",
            "rubro_nombre",
            "valor_reconocido",
            "valor_recaudado",
            "saldo_por_recaudar",
            "porcentaje_recaudado",
            "valor_original",
            "total_modificaciones",
            "deudor",
            "deudor_nit",
            "deudor_nombre",
            "deudor_direccion",
            "deudor_telefono",
            "deudor_email",
            "tercero",
            "tercero_nit",
            "tercero_nombre",
            "tercero_direccion",
            "tercero_telefono",
            "tercero_email",
            "concepto",
            "numero_factura",
            "fecha_vencimiento",
            "dias_vencidos",
            "esta_vencido",
            "estado",
            "reconocido_por_nombre",
            "anulado_por_nombre",
            "puede_recaudarse",
            "puede_anularse",
            "puede_modificarse",
            "tiene_modificaciones",
            "observaciones",
            "fecha_anulacion",
            "motivo_anulacion",
            "created_at",
            "updated_at",
            "recaudos",
        ]
    
    def _get_deudor_or_tercero(self, obj):
        """Helper para obtener deudor o tercero legacy"""
        return obj.deudor if obj.deudor else obj.tercero
    
    def get_deudor_nit(self, obj):
        source = self._get_deudor_or_tercero(obj)
        return source.numero_identificacion if source else None
    
    def get_deudor_nombre(self, obj):
        source = self._get_deudor_or_tercero(obj)
        if source:
            return getattr(source, 'nombre_completo', None) or getattr(source, 'razon_social', None)
        return None
    
    def get_deudor_direccion(self, obj):
        source = self._get_deudor_or_tercero(obj)
        return source.direccion if source else None
    
    def get_deudor_telefono(self, obj):
        source = self._get_deudor_or_tercero(obj)
        return source.telefono if source else None
    
    def get_deudor_email(self, obj):
        source = self._get_deudor_or_tercero(obj)
        return source.email if source else None
    
    # Legacy aliases
    def get_tercero_nit(self, obj):
        return self.get_deudor_nit(obj)
    
    def get_tercero_nombre(self, obj):
        return self.get_deudor_nombre(obj)
    
    def get_tercero_direccion(self, obj):
        return self.get_deudor_direccion(obj)
    
    def get_tercero_telefono(self, obj):
        return self.get_deudor_telefono(obj)
    
    def get_tercero_email(self, obj):
        return self.get_deudor_email(obj)
    
    def get_porcentaje_recaudado(self, obj):
        if obj.valor_reconocido and obj.valor_reconocido > 0:
            pct = (obj.valor_recaudado / obj.valor_reconocido) * 100
            return f"{pct:.2f}"
        return "0.00"
    
    def get_esta_vencido(self, obj):
        return obj.dias_vencidos > 0 if obj.dias_vencidos else False
    
    def get_puede_recaudarse(self, obj):
        return obj.estado in ['RECONOCIDO', 'RECAUDADO_PARCIAL'] and obj.saldo_por_recaudar > 0
    
    def get_puede_anularse(self, obj):
        return obj.estado == 'RECONOCIDO' and obj.valor_recaudado == 0
    
    def get_puede_modificarse(self, obj):
        return obj.puede_modificarse()
    
    def get_tiene_modificaciones(self, obj):
        return obj.tiene_modificaciones
    
    def get_anulado_por_nombre(self, obj):
        if obj.updated_by and obj.estado == 'ANULADO':
            return obj.updated_by.get_full_name()
        return None
    
    def get_recaudos(self, obj):
        from .ingreso_recaudado_serializers import IngresoRecaudadoListSerializer
        return IngresoRecaudadoListSerializer(
            obj.recaudos.all(), many=True
        ).data


class ReconocerIngresoSerializer(serializers.Serializer):
    """
    Serializer para crear reconocimiento de ingreso
    
    Campos simplificados - el ViewSet deriva empresa, vigencia e ingreso_proyectado
    del contexto del usuario y del rubro seleccionado.
    """
    # Campo principal: rubro de ingreso (cuenta tipo C)
    rubro_id = serializers.IntegerField(help_text="ID del rubro de ingreso (cuenta tipo C)")
    
    # Valor a reconocer
    valor_reconocido = serializers.DecimalField(max_digits=20, decimal_places=2, min_value=Decimal('0.01'))
    
    # Deudor (nuevo modelo) o Tercero (legacy)
    deudor_id = serializers.IntegerField(required=False, allow_null=True)
    tercero_id = serializers.IntegerField(required=False, allow_null=True)
    
    # Datos del reconocimiento
    concepto = serializers.CharField(min_length=10)
    numero_factura = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    fecha_reconocimiento = NaiveDateField()
    fecha_vencimiento = NaiveDateField(required=False, allow_null=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    
    def validate(self, attrs):
        """Valida que se provea deudor_id o tercero_id"""
        if not attrs.get('deudor_id') and not attrs.get('tercero_id'):
            raise serializers.ValidationError({
                'deudor_id': 'Debe seleccionar un deudor'
            })
        return attrs


class AnularReconocimientoSerializer(serializers.Serializer):
    """Serializer para anular reconocimiento"""
    motivo_anulacion = serializers.CharField(min_length=10)
    fecha_anulacion = NaiveDateField()


class ModificarReconocimientoSerializer(serializers.Serializer):
    """
    Serializer para modificar (adicion/reduccion) un reconocimiento de ingreso.
    
    Permite incrementar o disminuir el valor reconocido, manteniendo
    el historial de cambios para auditoria.
    """
    tipo = serializers.ChoiceField(
        choices=[('ADICION', 'Adicion'), ('REDUCCION', 'Reduccion')],
        help_text="Tipo de modificacion: ADICION aumenta, REDUCCION disminuye"
    )
    valor_modificacion = serializers.DecimalField(
        max_digits=20, 
        decimal_places=2, 
        min_value=Decimal('0.01'),
        help_text="Valor de la modificacion (siempre positivo)"
    )
    fecha_modificacion = NaiveDateField(
        help_text="Fecha efectiva de la modificacion"
    )
    justificacion = serializers.CharField(
        min_length=10,
        help_text="Motivo de la modificacion (ej: Incremento presupuestal por resolucion X)"
    )
    documento_soporte = serializers.CharField(
        required=False, 
        allow_blank=True, 
        allow_null=True,
        help_text="Numero de resolucion o documento de soporte"
    )


class ModificacionReconocimientoSerializer(serializers.ModelSerializer):
    """Serializer para el historial de modificaciones de un reconocimiento."""
    
    modificado_por = serializers.CharField(source='created_by.get_full_name', read_only=True)
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    
    class Meta:
        from apps.presupuestal.models import ModificacionReconocimiento
        model = ModificacionReconocimiento
        fields = [
            'id',
            'numero_modificacion',
            'fecha_modificacion',
            'tipo',
            'tipo_display',
            'valor_modificacion',
            'valor_anterior',
            'valor_nuevo',
            'justificacion',
            'documento_soporte',
            'modificado_por',
            'created_at',
        ]
