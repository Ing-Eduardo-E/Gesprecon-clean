"""
Serializers para Comisión de Servicio.
"""
from rest_framework import serializers
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from ...infrastructure.models.comision_servicio import ComisionServicio
from ...infrastructure.models.escala_viaticos import EscalaViaticos
from ...infrastructure.models.configuracion_viaticos import ConfiguracionViaticos
from ...domain.services.calculo_viaticos_service import CalculoViaticosService
from ...domain.entities.escala_viaticos_entity import EscalaViaticosEntity, RangoEscalaEntity
from ...domain.enums.estado_comision import EstadoComision


class ComisionServicioListSerializer(serializers.ModelSerializer):
    """Serializer para listado de comisiones."""
    empleado_nombre = serializers.SerializerMethodField()
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    class Meta:
        model = ComisionServicio
        fields = [
            'id', 'numero', 'empleado', 'empleado_nombre', 'cargo_empleado',
            'tipo_destino', 'municipio_destino', 'departamento_destino',
            'fecha_inicio', 'fecha_fin', 'dias_comision',
            'valor_total', 'estado', 'estado_display',
            'fecha_creacion',
        ]

    def get_empleado_nombre(self, obj):
        try:
            beneficiario = obj.empleado.beneficiario
            return f"{beneficiario.primer_nombre} {beneficiario.primer_apellido}"
        except Exception:
            return str(obj.empleado_id)


class ComisionServicioDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado para vista de comisión."""
    empleado_nombre = serializers.SerializerMethodField()
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    es_editable = serializers.BooleanField(read_only=True)
    cdp_numero = serializers.CharField(source='cdp_viatico.numero', read_only=True, default=None)
    rp_numero = serializers.CharField(source='rp_viatico.numero', read_only=True, default=None)
    op_numero = serializers.CharField(source='op_viatico.numero', read_only=True, default=None)
    pp_numero = serializers.CharField(source='pp_viatico.numero', read_only=True, default=None)

    class Meta:
        model = ComisionServicio
        fields = [
            'id', 'numero', 'empresa', 'vigencia',
            'empleado', 'empleado_nombre', 'cargo_empleado', 'salario_base_empleado',
            'tipo_destino', 'municipio_destino', 'departamento_destino',
            'objeto_comision', 'fecha_inicio', 'fecha_fin', 'dias_comision',
            'pernocta', 'valor_diario_viatico', 'factor_pernoctacion',
            'subtotal_viaticos', 'incluye_transporte', 'tipo_transporte',
            'valor_transporte', 'valor_total',
            'estado', 'estado_display', 'es_editable',
            'cdp_viatico', 'cdp_numero', 'rp_viatico', 'rp_numero',
            'op_viatico', 'op_numero', 'pp_viatico', 'pp_numero',
            'documentos_certificados',
            'numero_resolucion', 'fecha_resolucion',
            'fecha_retorno', 'fecha_limite_legalizacion',
            'informe_ejecutivo', 'legalizado_a_tiempo', 'valor_reintegro',
            'solicitado_por', 'aprobado_por',
            'fecha_creacion', 'fecha_actualizacion',
        ]

    def get_empleado_nombre(self, obj):
        try:
            beneficiario = obj.empleado.beneficiario
            return f"{beneficiario.primer_nombre} {beneficiario.primer_apellido}"
        except Exception:
            return str(obj.empleado_id)


class ComisionServicioCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear una comisión (BORRADOR)."""

    class Meta:
        model = ComisionServicio
        fields = [
            'empleado', 'tipo_destino', 'municipio_destino',
            'departamento_destino', 'objeto_comision',
            'fecha_inicio', 'fecha_fin', 'pernocta',
            'incluye_transporte', 'tipo_transporte', 'valor_transporte',
        ]

    def validate(self, data):
        if data['fecha_fin'] < data['fecha_inicio']:
            raise serializers.ValidationError(
                {'fecha_fin': 'La fecha fin no puede ser anterior a la fecha inicio.'}
            )
        if data.get('incluye_transporte') and not data.get('valor_transporte'):
            raise serializers.ValidationError(
                {'valor_transporte': 'Debe indicar el valor del transporte.'}
            )
        return data

    def _build_escala_entity(self, escala_model):
        """Construye la entidad de dominio de la escala desde el modelo ORM."""
        rangos = [
            RangoEscalaEntity(
                id=r.id,
                numero=r.numero,
                salario_desde=r.salario_desde,
                salario_hasta=r.salario_hasta,
                valor_diario_dentro_depto=r.valor_diario_dentro_depto,
                valor_diario_fuera_depto=r.valor_diario_fuera_depto,
            )
            for r in escala_model.rangos.all()
        ]
        return EscalaViaticosEntity(
            id=escala_model.id,
            rangos=rangos,
        )

    def create(self, validated_data):
        request = self.context['request']
        empresa = request.user.empresa
        empleado = validated_data['empleado']

        # Verificar que el empleado pertenece a la misma empresa
        if empleado.empresa_id != empresa.id:
            raise serializers.ValidationError(
                {'empleado': 'El empleado no pertenece a esta empresa.'}
            )

        # Obtener vigencia activa
        from apps.comun.models import VigenciaFiscal
        vigencia = VigenciaFiscal.objects.filter(
            empresa=empresa, estado='ABIERTA'
        ).first()
        if not vigencia:
            raise serializers.ValidationError('No hay una vigencia fiscal abierta.')

        # Obtener escala vigente
        escala = EscalaViaticos.objects.filter(
            empresa=empresa, vigencia=vigencia, activa=True
        ).first()
        if not escala:
            raise serializers.ValidationError(
                'No hay una escala de viáticos activa para la vigencia actual.'
            )

        # Snapshot del salario
        salario_base = empleado.salario_base

        # Calcular viáticos usando servicio de dominio
        escala_entity = self._build_escala_entity(escala)
        calculo = CalculoViaticosService.calcular_viatico(
            escala=escala_entity,
            salario_base=salario_base,
            tipo_destino=validated_data['tipo_destino'],
            fecha_inicio=validated_data['fecha_inicio'],
            fecha_fin=validated_data['fecha_fin'],
            pernocta=validated_data['pernocta'],
            valor_transporte=validated_data.get('valor_transporte', 0),
        )

        # Generar número secuencial via MAX+select_for_update para evitar
        # (a) duplicados tras delete de BORRADOR intermedio y
        # (b) race condition entre requests concurrentes leyendo count().
        anio = vigencia.anio
        prefijo = f"COM-{anio}-"
        with transaction.atomic():
            ultimo_numero = (
                ComisionServicio.objects
                .select_for_update()
                .filter(empresa=empresa, vigencia=vigencia, numero__startswith=prefijo)
                .aggregate(Max('numero'))['numero__max']
            )
            if ultimo_numero:
                try:
                    siguiente = int(ultimo_numero.rsplit('-', 1)[1]) + 1
                except (ValueError, IndexError):
                    siguiente = 1
            else:
                siguiente = 1
            numero = f"{prefijo}{siguiente:03d}"

        # Snapshot del cargo
        cargo_empleado = getattr(empleado, 'cargo', '') or getattr(empleado, 'cargo_actual', '') or ''

        comision = ComisionServicio.objects.create(
            empresa=empresa,
            vigencia=vigencia,
            numero=numero,
            empleado=empleado,
            cargo_empleado=cargo_empleado,
            salario_base_empleado=salario_base,
            tipo_destino=validated_data['tipo_destino'],
            municipio_destino=validated_data['municipio_destino'],
            departamento_destino=validated_data['departamento_destino'],
            objeto_comision=validated_data['objeto_comision'],
            fecha_inicio=validated_data['fecha_inicio'],
            fecha_fin=validated_data['fecha_fin'],
            dias_comision=calculo['dias_comision'],
            pernocta=validated_data['pernocta'],
            valor_diario_viatico=calculo['valor_diario_viatico'],
            factor_pernoctacion=calculo['factor_pernoctacion'],
            subtotal_viaticos=calculo['subtotal_viaticos'],
            incluye_transporte=validated_data.get('incluye_transporte', False),
            tipo_transporte=validated_data.get('tipo_transporte', ''),
            valor_transporte=calculo['valor_transporte'],
            valor_total=calculo['valor_total'],
            estado=EstadoComision.BORRADOR,
            solicitado_por=request.user,
        )
        return comision


class ComisionServicioUpdateSerializer(serializers.ModelSerializer):
    """Serializer para editar una comisión (solo BORRADOR)."""

    class Meta:
        model = ComisionServicio
        fields = [
            'tipo_destino', 'municipio_destino', 'departamento_destino',
            'objeto_comision', 'fecha_inicio', 'fecha_fin', 'pernocta',
            'incluye_transporte', 'tipo_transporte', 'valor_transporte',
        ]

    def validate(self, data):
        instance = self.instance
        if not instance.es_editable:
            raise serializers.ValidationError(
                'Solo se pueden editar comisiones en estado BORRADOR.'
            )
        fecha_inicio = data.get('fecha_inicio', instance.fecha_inicio)
        fecha_fin = data.get('fecha_fin', instance.fecha_fin)
        if fecha_fin < fecha_inicio:
            raise serializers.ValidationError(
                {'fecha_fin': 'La fecha fin no puede ser anterior a la fecha inicio.'}
            )
        return data

    def update(self, instance, validated_data):
        # Actualizar campos básicos
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        # Recalcular viáticos
        empresa = instance.empresa
        from apps.comun.models import VigenciaFiscal
        vigencia = VigenciaFiscal.objects.filter(
            empresa=empresa, estado='ABIERTA'
        ).first()
        escala = EscalaViaticos.objects.filter(
            empresa=empresa, vigencia=vigencia or instance.vigencia, activa=True
        ).first()

        if escala:
            from ...domain.entities.escala_viaticos_entity import EscalaViaticosEntity, RangoEscalaEntity
            rangos = [
                RangoEscalaEntity(
                    id=r.id, numero=r.numero,
                    salario_desde=r.salario_desde, salario_hasta=r.salario_hasta,
                    valor_diario_dentro_depto=r.valor_diario_dentro_depto,
                    valor_diario_fuera_depto=r.valor_diario_fuera_depto,
                ) for r in escala.rangos.all()
            ]
            escala_entity = EscalaViaticosEntity(id=escala.id, rangos=rangos)
            calculo = CalculoViaticosService.calcular_viatico(
                escala=escala_entity,
                salario_base=instance.salario_base_empleado,
                tipo_destino=instance.tipo_destino,
                fecha_inicio=instance.fecha_inicio,
                fecha_fin=instance.fecha_fin,
                pernocta=instance.pernocta,
                valor_transporte=instance.valor_transporte,
            )
            instance.dias_comision = calculo['dias_comision']
            instance.valor_diario_viatico = calculo['valor_diario_viatico']
            instance.factor_pernoctacion = calculo['factor_pernoctacion']
            instance.subtotal_viaticos = calculo['subtotal_viaticos']
            instance.valor_total = calculo['valor_total']

        instance.save()
        return instance


class CalculoPreviewSerializer(serializers.Serializer):
    """Serializer para preview de cálculo sin guardar."""
    empleado = serializers.IntegerField()
    tipo_destino = serializers.ChoiceField(choices=['DENTRO_DEPTO', 'FUERA_DEPTO'])
    fecha_inicio = serializers.DateField()
    fecha_fin = serializers.DateField()
    pernocta = serializers.BooleanField(default=True)
    valor_transporte = serializers.DecimalField(
        max_digits=15, decimal_places=2, default=0
    )


class SolicitarComisionSerializer(serializers.Serializer):
    """Sin campos adicionales — solo transita el estado."""
    pass


class AprobarComisionSerializer(serializers.Serializer):
    """Opcionalmente puede incluir observaciones."""
    observaciones = serializers.CharField(required=False, allow_blank=True)


class LegalizarComisionSerializer(serializers.Serializer):
    """Datos de legalización."""
    fecha_retorno = serializers.DateField()
    informe_ejecutivo = serializers.CharField()


class AnularComisionSerializer(serializers.Serializer):
    """Motivo de anulación."""
    motivo = serializers.CharField()
