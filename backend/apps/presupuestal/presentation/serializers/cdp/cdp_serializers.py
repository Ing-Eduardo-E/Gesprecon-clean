"""
Serializers para CDP (Certificado de Disponibilidad Presupuestal)
"""
from decimal import Decimal
from rest_framework import serializers
from django.db import transaction

from apps.comun.serializers.fields import NaiveDateField
from apps.comun.validators.fecha_habil_validator import FechaHabilValidator
from apps.comun.models import EstadoVigencia

from apps.presupuestal.models import (
    CertificadoDisponibilidadPresupuestal,
    CDPDetalle,
    RubroPresupuestal,
)
from apps.presupuestal.infrastructure.models.aprobacion_presupuestal import AprobacionPresupuestalInicial


class CDPDetalleSerializer(serializers.ModelSerializer):
    """
    Serializer para detalles/líneas del CDP
    """
    rubro_codigo = serializers.CharField(source='rubro_presupuestal.codigo_completo', read_only=True)
    rubro_nombre = serializers.CharField(source='rubro_presupuestal.nombre_cuenta', read_only=True)
    saldo_disponible = serializers.DecimalField(
        source='rubro_presupuestal.disponible',
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    rubro_info = serializers.SerializerMethodField()
    
    class Meta:
        model = CDPDetalle
        fields = [
            'id',
            'rubro_presupuestal',
            'rubro_codigo',
            'rubro_nombre',
            'rubro_info',
            'valor',
            'porcentaje',
            'descripcion',
            'fuente_financiacion',
            'centro_costos',
            'saldo_disponible',
        ]
        read_only_fields = ['id', 'porcentaje']
    
    def get_rubro_info(self, obj):
        """Información adicional del rubro"""
        if obj.rubro_presupuestal:
            return {
                'codigo_completo': obj.rubro_presupuestal.codigo_completo,
                'nombre_cuenta': obj.rubro_presupuestal.nombre_cuenta,
                'presupuesto_actual': str(obj.rubro_presupuestal.presupuesto_actual),
                'ejecutado': str(obj.rubro_presupuestal.ejecutado),
                'disponible': str(obj.rubro_presupuestal.disponible),
            }
        return None


class CDPDetalleCreateSerializer(serializers.Serializer):
    """
    Serializer para crear detalles de CDP (entrada)
    """
    rubro_id = serializers.IntegerField()
    valor = serializers.DecimalField(max_digits=18, decimal_places=2)
    descripcion = serializers.CharField(required=False, allow_blank=True, default='')
    fuente_financiacion = serializers.CharField(required=False, default='FF1')
    centro_costos = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    
    def validate_rubro_id(self, value):
        """Validar que el rubro exista y sea de tipo GASTO"""
        try:
            rubro = RubroPresupuestal.objects.get(pk=value)
            if rubro.tipo_presupuesto != 'GASTO':
                raise serializers.ValidationError('El CDP solo puede afectar rubros de GASTOS')
            if not rubro.es_cuenta_final:
                raise serializers.ValidationError('El CDP solo puede afectar cuentas finales (tipo C)')
            return value
        except RubroPresupuestal.DoesNotExist:
            raise serializers.ValidationError(f'Rubro con ID {value} no existe')
    
    def validate_valor(self, value):
        """Validar que el valor sea positivo"""
        if value <= 0:
            raise serializers.ValidationError('El valor debe ser mayor a cero')
        return value


class CDPSerializer(serializers.ModelSerializer):
    """
    Serializer principal para CDP - Lectura
    """
    detalles = CDPDetalleSerializer(many=True, read_only=True)
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    elaborado_por_nombre = serializers.SerializerMethodField()
    responsable_presupuesto_nombre = serializers.SerializerMethodField()
    puede_editarse = serializers.BooleanField(read_only=True)
    puede_anularse = serializers.BooleanField(read_only=True)
    tiene_rps_relacionados = serializers.BooleanField(read_only=True)
    dias_vigencia = serializers.IntegerField(read_only=True)
    
    # Campos adicionales para el frontend
    rubro_presupuestal = serializers.IntegerField(
        source='detalles.first.rubro_presupuestal_id',
        read_only=True
    )
    rubro_presupuestal_codigo = serializers.SerializerMethodField()
    rubro_presupuestal_nombre = serializers.SerializerMethodField()
    valor_solicitado = serializers.DecimalField(
        source='valor_total',
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    
    class Meta:
        model = CertificadoDisponibilidadPresupuestal
        fields = [
            'id',
            'numero_cdp',
            'empresa',
            'empresa_nombre',
            'vigencia_fiscal',
            'valor_total',
            'valor_solicitado',
            'estado',
            'tipo_operacion',
            'objeto_gasto',
            'dependencia_solicitante',
            'situacion_fondos',
            'requiere_vigencias_futuras',
            'bpin_info',
            'fecha_elaboracion',
            'fecha_expedicion',
            'fecha_vencimiento',
            'fecha_anulacion',
            'dias_vigencia_cdp',
            'dias_vigencia',
            'elaborado_por',
            'elaborado_por_nombre',
            'responsable_presupuesto',
            'responsable_presupuesto_nombre',
            'cargo_responsable',
            'motivo_anulacion',
            'observaciones',
            'activo',
            'puede_editarse',
            'puede_anularse',
            'tiene_rps_relacionados',
            'detalles',
            'rubro_presupuestal',
            'rubro_presupuestal_codigo',
            'rubro_presupuestal_nombre',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id', 'numero_cdp', 'fecha_elaboracion', 'created_at', 'updated_at'
        ]
    
    def get_elaborado_por_nombre(self, obj):
        if obj.elaborado_por:
            return obj.elaborado_por.get_full_name() or obj.elaborado_por.email
        return None
    
    def get_responsable_presupuesto_nombre(self, obj):
        if obj.responsable_presupuesto:
            return obj.responsable_presupuesto.nombre_completo
        return None
    
    def get_rubro_presupuestal_codigo(self, obj):
        primer_detalle = obj.detalles.first()
        if primer_detalle and primer_detalle.rubro_presupuestal:
            return primer_detalle.rubro_presupuestal.codigo_completo
        return None
    
    def get_rubro_presupuestal_nombre(self, obj):
        primer_detalle = obj.detalles.first()
        if primer_detalle and primer_detalle.rubro_presupuestal:
            return primer_detalle.rubro_presupuestal.nombre_cuenta
        return None

    bpin_info = serializers.SerializerMethodField()

    def get_bpin_info(self, obj):
        detalle = obj.detalles.select_related('rubro_presupuestal').first()
        if not detalle or not detalle.rubro_presupuestal:
            return None
        rubro = detalle.rubro_presupuestal
        if not rubro.es_inversion:
            return None
        return {
            'codigo_bpin': rubro.codigo_bpin,
            'producto_meta': rubro.producto_meta,
            'unidad_medida': rubro.unidad_medida,
            'meta_fisica': str(rubro.meta_fisica) if rubro.meta_fisica else None,
        }


class CrearCDPSerializer(serializers.Serializer):
    """
    Serializer para crear CDP con detalles multirrubro
    """
    objeto_gasto = serializers.CharField()
    valor_total = serializers.DecimalField(max_digits=18, decimal_places=2)
    detalles = CDPDetalleCreateSerializer(many=True)
    
    # Campos opcionales
    tipo_operacion = serializers.CharField(required=False, default='C12')
    dependencia_solicitante = serializers.CharField(required=False, default='')
    situacion_fondos = serializers.CharField(required=False, default='APROPIACION')
    requiere_vigencias_futuras = serializers.BooleanField(required=False, default=False)
    dias_vigencia_cdp = serializers.IntegerField(required=False, default=30)
    fecha_expedicion = NaiveDateField(
        required=False,
        allow_null=True,
        validators=[FechaHabilValidator(
            mensaje="La fecha de expedición del CDP debe ser día hábil"
        )]
    )
    fecha_vencimiento = NaiveDateField(required=False, allow_null=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, default='')
    
    def validate_detalles(self, value):
        """Validar que haya al menos un detalle"""
        if not value or len(value) == 0:
            raise serializers.ValidationError('Debe incluir al menos un rubro')
        return value
    
    def validate(self, data):
        """Validaciones cruzadas"""
        # Validar que la suma de detalles coincida con valor_total
        suma_detalles = sum(Decimal(str(d['valor'])) for d in data['detalles'])
        valor_total = Decimal(str(data['valor_total']))
        
        # Permitir una pequeña tolerancia por redondeo
        if abs(suma_detalles - valor_total) > Decimal('0.01'):
            raise serializers.ValidationError({
                'valor_total': f'El valor total ({valor_total}) no coincide con la suma de detalles ({suma_detalles})'
            })

        # Validación BPIN para Alcaldías/Gobernaciones con rubros de inversión
        request = self.context.get('request')
        empresa = request.user.empresa if request else None
        if empresa and empresa.usa_bpin:
            for detalle in data.get('detalles', []):
                rubro_id = detalle.get('rubro_id')
                if rubro_id:
                    try:
                        rubro = RubroPresupuestal.objects.get(pk=rubro_id)
                        if rubro.es_inversion and not rubro.codigo_bpin:
                            raise serializers.ValidationError({
                                'detalles': f'El rubro {rubro.codigo_completo} es de inversión '
                                            f'pero no tiene código BPIN asignado. '
                                            f'Configure el BPIN en Gestión BPIN antes de crear el CDP.'
                            })
                    except RubroPresupuestal.DoesNotExist:
                        pass

        return data
    
    def create(self, validated_data):
        """Crear CDP con sus detalles en una transacción"""
        detalles_data = validated_data.pop('detalles')
        request = self.context.get('request')
        user = request.user if request else None
        empresa = getattr(user, 'empresa', None) if user else None
        
        if not empresa:
            raise serializers.ValidationError('Usuario sin empresa asignada')
        
        # Obtener vigencia fiscal de la empresa
        vigencia_actual = empresa.vigencia_actual
        if not vigencia_actual:
            raise serializers.ValidationError('La empresa no tiene vigencia fiscal activa')

        # CONTROL PRESUPUESTAL (Decreto 111/1996, Art. 84): no se pueden crear
        # documentos en una vigencia CERRADA. El cierre es irreversible salvo
        # reapertura formal por el área de Presupuesto.
        if vigencia_actual.estado == EstadoVigencia.CERRADA:
            raise serializers.ValidationError(
                f'No se pueden crear CDPs en la vigencia {vigencia_actual.anio} '
                f'porque está CERRADA. Si requiere ajustes, solicite la reapertura '
                f'al área de Presupuesto.'
            )

        # Validar que el presupuesto de gastos esté aprobado
        gastos_aprobado = AprobacionPresupuestalInicial.presupuesto_esta_aprobado(
            empresa=empresa,
            vigencia_fiscal=vigencia_actual.anio,
            tipo_presupuesto='GASTO'
        )
        
        if not gastos_aprobado:
            raise serializers.ValidationError(
                f'No se pueden crear CDPs. El presupuesto de GASTOS de la vigencia '
                f'{vigencia_actual.anio} NO está aprobado.'
            )
        
        with transaction.atomic():
            # Crear el CDP
            cdp = CertificadoDisponibilidadPresupuestal.objects.create(
                empresa=empresa,
                vigencia_fiscal=vigencia_actual.anio,
                elaborado_por=user,
                created_by=user,
                **validated_data
            )
            
            # Crear los detalles
            for detalle_data in detalles_data:
                rubro = RubroPresupuestal.objects.get(pk=detalle_data['rubro_id'])
                
                # Validar disponibilidad
                if rubro.disponible < detalle_data['valor']:
                    raise serializers.ValidationError({
                        'detalles': f'Saldo insuficiente en rubro {rubro.codigo_completo}. '
                                   f'Disponible: {rubro.disponible}, Solicitado: {detalle_data["valor"]}'
                    })
                
                CDPDetalle.objects.create(
                    cdp=cdp,
                    rubro_presupuestal=rubro,
                    valor=detalle_data['valor'],
                    porcentaje=Decimal('100.00'),  # Se recalcula en save()
                    descripcion=detalle_data.get('descripcion', ''),
                    fuente_financiacion=detalle_data.get('fuente_financiacion', 'FF1'),
                    centro_costos=detalle_data.get('centro_costos'),
                )
        
        return cdp


class ActualizarCDPSerializer(serializers.ModelSerializer):
    """
    Serializer para actualizar CDP
    """
    detalles = CDPDetalleCreateSerializer(many=True, required=False)
    
    class Meta:
        model = CertificadoDisponibilidadPresupuestal
        fields = [
            'objeto_gasto',
            'valor_total',
            'tipo_operacion',
            'dependencia_solicitante',
            'situacion_fondos',
            'requiere_vigencias_futuras',
            'dias_vigencia_cdp',
            'fecha_expedicion',
            'fecha_vencimiento',
            'observaciones',
            'detalles',
        ]

    fecha_expedicion = NaiveDateField(
        required=False,
        allow_null=True,
        validators=[FechaHabilValidator(
            mensaje="La fecha de expedición del CDP debe ser día hábil"
        )]
    )

    def update(self, instance, validated_data):
        """Actualizar CDP y sus detalles"""
        detalles_data = validated_data.pop('detalles', None)
        request = self.context.get('request')
        user = request.user if request else None
        
        # Validar que se puede editar
        if not instance.puede_editarse:
            raise serializers.ValidationError('Este CDP no puede ser editado')
        
        with transaction.atomic():
            # Actualizar campos del CDP
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            
            instance.updated_by = user
            instance.save()
            
            # Si vienen detalles, reemplazarlos
            if detalles_data is not None:
                # Eliminar detalles existentes
                instance.detalles.all().delete()
                
                # Crear nuevos detalles
                for detalle_data in detalles_data:
                    rubro = RubroPresupuestal.objects.get(pk=detalle_data['rubro_id'])
                    
                    CDPDetalle.objects.create(
                        cdp=instance,
                        rubro_presupuestal=rubro,
                        valor=detalle_data['valor'],
                        porcentaje=Decimal('100.00'),
                        descripcion=detalle_data.get('descripcion', ''),
                        fuente_financiacion=detalle_data.get('fuente_financiacion', 'FF1'),
                        centro_costos=detalle_data.get('centro_costos'),
                    )
        
        return instance


class AnularCDPSerializer(serializers.Serializer):
    """
    Serializer para anular un CDP
    """
    motivo_anulacion = serializers.CharField(min_length=10)
    
    def validate_motivo_anulacion(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError(
                'El motivo de anulación debe tener al menos 10 caracteres'
            )
        return value.strip()


class CambiarEstadoCDPSerializer(serializers.Serializer):
    """
    Serializer para cambiar estado del CDP
    """
    estado = serializers.ChoiceField(choices=[
        ('CERTIFICADO', 'Certificado'),
        ('ANULADO', 'Anulado'),
    ])
    observaciones = serializers.CharField(required=False, allow_blank=True)
    motivo_anulacion = serializers.CharField(required=False, allow_blank=True)
    
    def validate(self, data):
        if data['estado'] == 'ANULADO' and not data.get('motivo_anulacion'):
            raise serializers.ValidationError({
                'motivo_anulacion': 'Se requiere motivo de anulación'
            })
        return data
