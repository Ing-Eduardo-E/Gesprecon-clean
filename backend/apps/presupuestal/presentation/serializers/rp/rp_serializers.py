"""
Serializers para RP (Registro Presupuestal)
Decreto 111 de 1996 - Artículos 76-80
"""

from decimal import Decimal
from rest_framework import serializers
from django.db import transaction
from dateutil.relativedelta import relativedelta

from apps.comun.serializers.fields import NaiveDateField
from apps.comun.validators.fecha_habil_validator import FechaHabilValidator

from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
    CronogramaPago,
)
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.beneficiarios.models import Beneficiario


class RPDetalleCDPSerializer(serializers.ModelSerializer):
    """Serializer para detalle de CDP en RP"""

    cdp_numero = serializers.CharField(source='cdp.numero_cdp', read_only=True)
    cdp_objeto = serializers.CharField(source='cdp.objeto_gasto', read_only=True)
    cdp_estado = serializers.CharField(source='cdp.estado', read_only=True)
    cdp_saldo = serializers.DecimalField(
        source='cdp.disponible',
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    # Información del detalle específico del CDP (para EICE)
    cdp_detalle_info = serializers.SerializerMethodField()

    class Meta:
        model = RPDetalleCDP
        fields = [
            'id',
            'cdp',
            'cdp_detalle',
            'cdp_numero',
            'cdp_objeto',
            'cdp_estado',
            'cdp_saldo',
            'cdp_detalle_info',
            'valor_comprometido',
            'valor_disponible_cdp',
            'created_at',
        ]
        read_only_fields = ['id', 'valor_disponible_cdp', 'created_at']

    def get_cdp_detalle_info(self, obj):
        """Información del detalle específico del CDP vinculado"""
        if obj.cdp_detalle:
            return {
                'id': obj.cdp_detalle.id,
                'rubro_codigo': obj.cdp_detalle.rubro_codigo,
                'rubro_nombre': obj.cdp_detalle.rubro_nombre,
                'valor': obj.cdp_detalle.valor,
                'descripcion': obj.cdp_detalle.descripcion,
            }
        return None


class RPDetalleRubroSerializer(serializers.ModelSerializer):
    """Serializer para detalle de rubro en RP"""

    rubro_codigo = serializers.CharField(source='rubro_presupuestal.codigo_completo', read_only=True)
    rubro_nombre = serializers.CharField(source='rubro_presupuestal.nombre_cuenta', read_only=True)
    rubro_saldo = serializers.DecimalField(
        source='rubro_presupuestal.disponible',
        max_digits=18,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = RPDetalleRubro
        fields = [
            'id',
            'rubro_presupuestal',
            'rubro_codigo',
            'rubro_nombre',
            'rubro_saldo',
            'valor',
            'porcentaje',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class CronogramaPagoSerializer(serializers.ModelSerializer):
    """Serializer para cronograma de pagos"""

    esta_vencida = serializers.BooleanField(read_only=True)
    dias_hasta_pago = serializers.IntegerField(read_only=True)

    # Campos de fecha con NaiveDateField para evitar conversiones de timezone
    fecha_pago_programada = NaiveDateField(read_only=True)
    fecha_pago_real = NaiveDateField(read_only=True)

    # Aliases para compatibilidad con Frontend
    fecha_pago = NaiveDateField(source='fecha_pago_programada', read_only=True)
    porcentaje = serializers.ReadOnlyField(source='porcentaje_cuota')
    concepto = serializers.ReadOnlyField(source='descripcion')

    class Meta:
        model = CronogramaPago
        fields = [
            'id',
            'numero_cuota',
            'valor_cuota',
            'porcentaje_cuota',
            'porcentaje',  # Alias para FE
            'descripcion',
            'concepto',  # Alias para FE
            'fecha_pago_programada',
            'fecha_pago',  # Alias para FE
            'fecha_pago_real',
            'estado',
            'esta_vencida',
            'dias_hasta_pago',
            'obligacion_id',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'esta_vencida',
            'dias_hasta_pago',
            'obligacion_id',
            'created_at',
        ]


class RegistroPresupuestalSerializer(serializers.ModelSerializer):
    """
    Serializer principal para RP - Lectura
    """

    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    beneficiario_info = serializers.SerializerMethodField()
    beneficiario_nombre = serializers.SerializerMethodField()
    beneficiario_documento = serializers.SerializerMethodField()
    plazo_ejecucion = serializers.SerializerMethodField()
    duracion_meses = serializers.SerializerMethodField()
    cdps = RPDetalleCDPSerializer(many=True, read_only=True)
    detalles_rubro = RPDetalleRubroSerializer(many=True, read_only=True)
    cronograma_pagos = CronogramaPagoSerializer(many=True, read_only=True)

    puede_editarse = serializers.BooleanField(read_only=True)
    puede_expedirse = serializers.BooleanField(read_only=True)
    puede_anularse = serializers.BooleanField(read_only=True)
    porcentaje_ejecucion = serializers.FloatField(read_only=True)
    saldo_disponible = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True
    )

    # Campos de fecha con NaiveDateField para evitar conversiones de timezone
    fecha_elaboracion = NaiveDateField(read_only=True)
    fecha_expedicion = NaiveDateField(read_only=True)
    fecha_inicio_contrato = NaiveDateField(read_only=True)
    fecha_fin_contrato = NaiveDateField(read_only=True)
    fecha_anulacion = NaiveDateField(read_only=True)

    # Aliases para compatibilidad con Frontend
    objeto_contractual = serializers.ReadOnlyField(source='objeto_contrato')
    tipo_pago_contraloria = serializers.ReadOnlyField(source='tipo_pago')
    valor_total_cdps = serializers.ReadOnlyField(source='valor_cdp_total')
    valor_diferencia_total = serializers.ReadOnlyField(source='valor_diferencia')
    fecha_contrato = NaiveDateField(source='fecha_inicio_contrato', read_only=True)

    # Campos del CDP principal para trazabilidad en reportes (Art. 71 D.111/96)
    cdp_numero = serializers.SerializerMethodField()
    cdp_fecha_expedicion = serializers.SerializerMethodField()

    # Centro de costos (para EICE)
    centro_costos_info = serializers.SerializerMethodField()

    class Meta:
        model = RegistroPresupuestal
        fields = [
            'id',
            'numero_rp',
            'empresa',
            'empresa_nombre',
            'vigencia_fiscal',
            'numero_contrato',
            'objeto_contrato',
            'objeto_contractual',
            'tipo_contrato',
            'modalidad_seleccion',
            'valor_cdp_total',
            'valor_total_cdps',  # Alias para FE
            'valor_contrato',
            'valor_diferencia',
            'valor_diferencia_total',  # Alias para FE
            'estado',
            'tipo_compromiso',
            'beneficiario',
            'beneficiario_info',
            'beneficiario_nombre',
            'beneficiario_documento',
            'plazo_ejecucion',
            'duracion_meses',
            'tiene_cronograma',
            'tipo_pago',
            'tipo_pago_contraloria',
            'fuente_financiacion',
            'es_nomina',
            'fecha_elaboracion',
            'fecha_expedicion',
            'fecha_inicio_contrato',
            'fecha_fin_contrato',
            'fecha_contrato',  # Alias para FE
            'fecha_anulacion',
            'motivo_anulacion',
            'observaciones',
            'activo',
            'puede_editarse',
            'puede_expedirse',
            'puede_anularse',
            'porcentaje_ejecucion',
            'saldo_disponible',
            'cdps',
            'cdp_numero',  # Número del CDP principal para trazabilidad
            'cdp_fecha_expedicion',  # Fecha del CDP para trazabilidad
            'detalles_rubro',
            'cronograma_pagos',
            'centro_costos',
            'centro_costos_info',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'numero_rp',
            'fecha_elaboracion',
            'fecha_expedicion',
            'fecha_anulacion',
            'valor_diferencia',
            'puede_editarse',
            'puede_expedirse',
            'puede_anularse',
            'porcentaje_ejecucion',
            'saldo_disponible',
            'created_at',
            'updated_at',
        ]

    def get_beneficiario_info(self, obj):
        """Información completa del beneficiario"""
        if obj.beneficiario:
            return {
                'id': obj.beneficiario.id,
                'nombre_completo': obj.beneficiario.nombre_completo,
                'numero_identificacion': obj.beneficiario.numero_identificacion,
                'tipo_beneficiario': obj.beneficiario.tipo_beneficiario,
                'email': obj.beneficiario.email,
                'telefono': obj.beneficiario.telefono,
            }
        return None

    def get_beneficiario_nombre(self, obj):
        """Nombre completo del beneficiario (campo plano para frontend)"""
        if obj.beneficiario:
            return obj.beneficiario.nombre_completo
        return None

    def get_beneficiario_documento(self, obj):
        """Número de identificación del beneficiario (campo plano para frontend)"""
        if obj.beneficiario:
            return obj.beneficiario.numero_identificacion
        return None

    def get_plazo_ejecucion(self, obj):
        """Plazo de ejecución en días calculado de las fechas del contrato"""
        if obj.fecha_inicio_contrato and obj.fecha_fin_contrato:
            delta = obj.fecha_fin_contrato - obj.fecha_inicio_contrato
            return delta.days + 1  # Incluir ambos días
        return None

    def get_duracion_meses(self, obj):
        """Duración en meses calculada de las fechas del contrato"""
        if obj.fecha_inicio_contrato and obj.fecha_fin_contrato:
            delta = relativedelta(obj.fecha_fin_contrato, obj.fecha_inicio_contrato)
            duracion = delta.years * 12 + delta.months + (1 if delta.days > 0 else 0)
            return max(1, duracion)
        return None

    def get_cdp_numero(self, obj):
        """Número del CDP principal para trazabilidad (Art. 71 D.111/96)"""
        # Obtener el primer CDP asociado al RP
        primer_cdp = obj.cdps.first()
        if primer_cdp and primer_cdp.cdp:
            return primer_cdp.cdp.numero_cdp
        return None

    def get_cdp_fecha_expedicion(self, obj):
        """Fecha de expedición del CDP principal"""
        primer_cdp = obj.cdps.first()
        if primer_cdp and primer_cdp.cdp and primer_cdp.cdp.fecha_expedicion:
            return primer_cdp.cdp.fecha_expedicion.isoformat()
        return None

    def get_centro_costos_info(self, obj):
        """Información del centro de costos (principalmente para EICE)"""
        if obj.centro_costos:
            return {
                'id': obj.centro_costos.id,
                'codigo': obj.centro_costos.codigo,
                'nombre': obj.centro_costos.nombre,
                'descripcion': obj.centro_costos.descripcion,
                'tipo_entidad': obj.centro_costos.tipo_entidad,
            }
        return None


class CrearRPDetalleSerializer(serializers.Serializer):
    """Serializer para crear detalles de RP (detalles de CDP y rubros)"""

    # Detalles de CDPs
    cdp_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text='IDs de los CDPs a vincular'
    )

    # Detalles de distribución de rubros
    detalles_rubro = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField()
        ),
        help_text='Lista de rubros con sus valores'
    )

    def validate_cdp_ids(self, value):
        """Validar que los CDPs existan y estén certificados"""
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(pk__in=value)
        if cdps.count() != len(value):
            raise serializers.ValidationError('Uno o más CDPs no existen')

        cdps_no_certificados = cdps.exclude(estado='CERTIFICADO')
        if cdps_no_certificados.exists():
            raise serializers.ValidationError('Todos los CDPs deben estar certificados')

        return value

    def validate_detalles_rubro(self, value):
        """Validar detalles de rubros"""
        if not value:
            raise serializers.ValidationError('Debe haber al menos un rubro')

        for detalle in value:
            if 'rubro_id' not in detalle or 'valor' not in detalle:
                raise serializers.ValidationError(
                    'Cada detalle debe tener rubro_id y valor'
                )

        return value


class CrearRPSerializer(serializers.Serializer):
    """
    Serializer para crear RP completo
    """

    # Información básica del contrato
    numero_contrato = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True)
    objeto_contrato = serializers.CharField(required=False)
    objeto_contractual = serializers.CharField(required=False)
    tipo_compromiso = serializers.ChoiceField(
        choices=['CONTRACTUAL', 'NO_CONTRACTUAL'],
        default='CONTRACTUAL'
    )
    tipo_contrato = serializers.ChoiceField(
        choices=[
            'OBRA_PUBLICA', 'CONSULTORIA', 'PRESTACION_SERVICIOS',
            'SUMINISTRO', 'CONCESION', 'INTERADMINISTRATIVO',
            'CONVENIO_ASOCIACION', 'ARRENDAMIENTO', 'COMODATO',
            'ENCARGO_FIDUCIARIO', 'FIDUCIA_PUBLICA', 'EMPRESTITO',
            'NOMINA', 'SEGURIDAD_SOCIAL', 'SERVICIOS_PUBLICOS',
            'TRANSFERENCIAS', 'SENTENCIAS', 'IMPUESTOS',
            'GASTOS_GENERALES', 'OTRO_NO_CONTRACTUAL'
        ],
        required=False,
        allow_null=True
    )
    modalidad_seleccion = serializers.ChoiceField(
        choices=[
            'LICITACION_PUBLICA', 'SELECCION_ABREVIADA', 'CONCURSO_MERITOS',
            'CONTRATACION_DIRECTA', 'MINIMA_CUANTIA', 'SUBASTA_INVERSA',
            'REGIMEN_ESPECIAL', 'OTRA_MODALIDAD'
        ],
        required=False,
        allow_null=True
    )

    # Valores
    valor_contrato = serializers.DecimalField(
        max_digits=18, 
        decimal_places=2, 
        required=False, 
        allow_null=True
    )

    # CDPs
    cdp_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text='IDs de CDPs a vincular'
    )

    # Beneficiario
    beneficiario_id = serializers.IntegerField()

    # Información del pago
    tipo_pago = serializers.CharField(max_length=5, required=False)
    tipo_pago_contraloria = serializers.CharField(max_length=5, required=False)
    fuente_financiacion = serializers.CharField(max_length=10)
    es_nomina = serializers.BooleanField(required=False, default=False)

    # Fechas
    fecha_inicio_contrato = NaiveDateField(required=False, allow_null=True)
    fecha_fin_contrato = NaiveDateField(required=False, allow_null=True)

    # Campos opcionales
    observaciones = serializers.CharField(required=False, allow_blank=True)
    tiene_cronograma = serializers.BooleanField(required=False, default=False)

    # Detalles de distribución por rubros
    detalles_rubro = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list
    )

    def validate_valor_contrato(self, value):
        """Validar que el valor sea positivo (si se proporciona)"""
        if value is not None and value <= 0:
            raise serializers.ValidationError('El valor debe ser mayor a cero')
        return value

    def validate_cdp_ids(self, value):
        """Validar CDPs"""
        if not value:
            raise serializers.ValidationError('Debe vincular al menos un CDP')

        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(pk__in=value)
        if cdps.count() != len(value):
            raise serializers.ValidationError('Uno o más CDPs no existen')

        cdps_no_certificados = cdps.exclude(estado='CERTIFICADO')
        if cdps_no_certificados.exists():
            raise serializers.ValidationError('Todos los CDPs deben estar certificados')

        return value

    def validate_beneficiario_id(self, value):
        """Validar beneficiario"""
        try:
            beneficiario = Beneficiario.objects.get(pk=value)
            if beneficiario.estado != 'ACTIVO':
                raise serializers.ValidationError('El beneficiario debe estar activo')
            return value
        except Beneficiario.DoesNotExist:
            raise serializers.ValidationError('Beneficiario no encontrado')

    def validate_fecha_fin_contrato(self, value):
        """Validar fecha de fin"""
        if self.initial_data.get('fecha_inicio_contrato'):
            from datetime import datetime
            fecha_inicio = datetime.strptime(
                self.initial_data['fecha_inicio_contrato'],
                '%Y-%m-%d'
            ).date()
            if value <= fecha_inicio:
                raise serializers.ValidationError(
                    'La fecha de fin debe ser posterior a la de inicio'
                )
        return value

    def validate(self, data):
        """Mapeo de nombres para compatibilidad con FE y validaciones dinámicas"""
        # Mapear objeto_contractual -> objeto_contrato
        if 'objeto_contractual' in data and not data.get('objeto_contrato'):
            data['objeto_contrato'] = data.pop('objeto_contractual')
        elif 'objeto_contractual' in data:
            data.pop('objeto_contractual') # Limpiar alias si ya existe el original

        # Mapear tipo_pago_contraloria -> tipo_pago
        if 'tipo_pago_contraloria' in data and not data.get('tipo_pago'):
            data['tipo_pago'] = data.pop('tipo_pago_contraloria')
        elif 'tipo_pago_contraloria' in data:
            data.pop('tipo_pago_contraloria')

        # Determinar si es contractual o no basándose en tipo_pago
        tipo_pago = data.get('tipo_pago', '')

        # TP1-TP5: Gastos no contractuales (nómina, seguridad social, impuestos, etc.)
        TIPO_PAGO_NO_CONTRACTUALES = ['TP1', 'TP2', 'TP3', 'TP4', 'TP5']
        # C1-C12: Contratos formales que requieren proceso de contratación
        # C12: Otros contratos (Encargos fiduciarios, Fiducia pública, gastos diversos con proceso contractual)
        TIPO_PAGO_CONTRACTUALES = ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12']
        
        es_no_contractual = tipo_pago in TIPO_PAGO_NO_CONTRACTUALES
        es_contractual = tipo_pago in TIPO_PAGO_CONTRACTUALES
        
        # Si es un gasto NO contractual (TP1-TP5)
        if es_no_contractual:
            # Establecer tipo_compromiso automáticamente
            data['tipo_compromiso'] = 'NO_CONTRACTUAL'
            
            # Campos NO requeridos para gastos no contractuales
            if not data.get('modalidad_seleccion'):
                data.pop('modalidad_seleccion', None)
            if not data.get('numero_contrato'):
                data.pop('numero_contrato', None)
            if not data.get('tipo_contrato'):
                data.pop('tipo_contrato', None)
                
        # Si es un contrato (C1-C12)
        elif es_contractual:
            data['tipo_compromiso'] = 'CONTRACTUAL'
            
            # Campos REQUERIDOS para contratos
            campos_requeridos_contrato = {
                'numero_contrato': 'El número de contrato es requerido para contratos (C1-C12)',
                'tipo_contrato': 'El tipo de contrato es requerido para contratos (C1-C12)',
                'modalidad_seleccion': 'La modalidad de selección es requerida para contratos (C1-C12)',
                'valor_contrato': 'El valor del contrato es requerido para contratos (C1-C12)',
                'fecha_inicio_contrato': 'La fecha de inicio es requerida para contratos (C1-C12)',
                'fecha_fin_contrato': 'La fecha de fin es requerida para contratos (C1-C12)'
            }
            
            errores = {}
            for campo, mensaje in campos_requeridos_contrato.items():
                if not data.get(campo):
                    errores[campo] = mensaje
            
            if errores:
                raise serializers.ValidationError(errores)
        else:
            # Si no se especificó tipo_pago, asumir que es un error
            raise serializers.ValidationError({
                'tipo_pago': 'El tipo de pago es requerido. Use TP1-TP5 para gastos no contractuales o C1-C12 para contratos'
            })

        return data

    @transaction.atomic
    def create(self, validated_data):
        """Crear RP con todos los detalles"""
        # Será implementado en use case
        pass


class ActualizarRPSerializer(serializers.ModelSerializer):
    """Serializer para actualizar RP (solo en estado BORRADOR)"""

    objeto_contractual = serializers.CharField(required=False)
    tipo_pago_contraloria = serializers.CharField(required=False)

    # Campos de fecha con NaiveDateField para evitar conversiones de timezone
    fecha_inicio_contrato = NaiveDateField(required=False, allow_null=True)
    fecha_fin_contrato = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = RegistroPresupuestal
        fields = [
            'objeto_contrato',
            'objeto_contractual',
            'tipo_contrato',
            'modalidad_seleccion',
            'valor_contrato',
            'beneficiario',
            'tipo_pago',
            'tipo_pago_contraloria',
            'fuente_financiacion',
            'es_nomina',
            'fecha_inicio_contrato',
            'fecha_fin_contrato',
            'observaciones',
            'tiene_cronograma',
        ]

    def validate(self, data):
        """Validar y mapear alias"""
        # Mapear objeto_contractual -> objeto_contrato
        if 'objeto_contractual' in data:
            data['objeto_contrato'] = data.pop('objeto_contractual')

        # Mapear tipo_pago_contraloria -> tipo_pago
        if 'tipo_pago_contraloria' in data:
            data['tipo_pago'] = data.pop('tipo_pago_contraloria')

        rp = self.instance
        if rp and rp.estado != 'BORRADOR':
            raise serializers.ValidationError(
                'Solo se pueden editar RPs en estado BORRADOR'
            )
        return data


class AnularRPSerializer(serializers.Serializer):
    """Serializer para anular RP"""
    motivo_anulacion = serializers.CharField(required=False, allow_blank=True)
    motivo = serializers.CharField(required=False, allow_blank=True)

    def validate(self, data):
        """Validar motivo de anulación"""
        motivo = data.get('motivo_anulacion') or data.get('motivo')
        if not motivo:
            raise serializers.ValidationError(
                {'motivo_anulacion': 'El motivo de anulación es obligatorio'}
            )
        if len(motivo) < 10:
            raise serializers.ValidationError(
                {'motivo_anulacion': 'El motivo debe tener al menos 10 caracteres'}
            )
        data['motivo'] = motivo  # Normalizar a 'motivo' para el uso en la vista
        return data


class ExpedirRPSerializer(serializers.Serializer):
    """Serializer para expedir RP"""

    # Campo de fecha con validador de día hábil
    fecha_expedicion = NaiveDateField(
        required=False,
        allow_null=True,
        validators=[FechaHabilValidator(
            mensaje="La fecha de expedición del RP debe ser día hábil"
        )]
    )


class LiberarDiferenciasSerializer(serializers.Serializer):
    """Serializer para liberar diferencias CDP - Contrato"""

    # Sin campos, la lógica está en el modelo
    pass
