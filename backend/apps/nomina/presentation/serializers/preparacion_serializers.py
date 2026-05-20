"""
Serializers de Preparación de Nómina - API
Serializers para estado de preparación y banderas de control
"""
from apps.comun.serializers.fields import NaiveDateField
from apps.nomina.infrastructure.models.estado_preparacion import (
    EstadoPreparacionNomina,
    PasoPreparacion,
)
from rest_framework import serializers


class EstadoPreparacionSerializer(serializers.ModelSerializer):
    """
    Serializer para consultar estado de preparación de nómina
    """
    porcentaje_completado = serializers.SerializerMethodField()
    esta_preparada = serializers.SerializerMethodField()
    siguiente_paso = serializers.SerializerMethodField()
    puede_generar_cdps = serializers.SerializerMethodField()
    puede_aprobar_nomina = serializers.SerializerMethodField()

    class Meta:
        model = EstadoPreparacionNomina
        fields = [
            'id',
            'empresa',
            'vigencia',
            'anio',
            'paso_1_beneficiarios_creados',
            'paso_2_parametros_generales',
            'paso_3_rubros_vinculados',
            'cdps_anuales_creados',
            'paso_1_fecha_completado',
            'paso_2_fecha_completado',
            'paso_3_fecha_completado',
            'porcentaje_completado',
            'esta_preparada',
            'siguiente_paso',
            'puede_generar_cdps',
            'puede_aprobar_nomina',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_porcentaje_completado(self, obj):
        """Porcentaje completado de los 3 pasos"""
        return obj.porcentaje_completado

    def get_esta_preparada(self, obj):
        """Indica si la preparación está completa"""
        return obj.esta_preparada

    def get_siguiente_paso(self, obj):
        """Siguiente paso a completar"""
        return obj.siguiente_paso

    def get_puede_generar_cdps(self, obj):
        """Indica si se pueden generar CDPs"""
        return obj.puede_generar_cdps

    def get_puede_aprobar_nomina(self, obj):
        """Indica si se puede aprobar nómina"""
        return obj.puede_aprobar_nomina


class PasoPreparacionSerializer(serializers.Serializer):
    """
    Serializer para información detallada de un paso
    """
    completado = serializers.BooleanField()
    nombre = serializers.CharField()
    fecha_completado = NaiveDateField(allow_null=True)
    detalles = serializers.DictField(allow_null=True, required=False)


class EstadoPreparacionDetalladoSerializer(serializers.ModelSerializer):
    """
    Serializer con información detallada de cada paso
    """
    porcentaje_completado = serializers.SerializerMethodField()
    esta_preparada = serializers.SerializerMethodField()
    siguiente_paso = serializers.SerializerMethodField()
    puede_generar_cdps = serializers.SerializerMethodField()
    puede_aprobar_nomina = serializers.SerializerMethodField()
    pasos = serializers.SerializerMethodField()

    class Meta:
        model = EstadoPreparacionNomina
        fields = [
            'id',
            'empresa',
            'vigencia',
            'anio',
            'porcentaje_completado',
            'esta_preparada',
            'siguiente_paso',
            'puede_generar_cdps',
            'puede_aprobar_nomina',
            'cdps_anuales_creados',
            'pasos',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_porcentaje_completado(self, obj):
        return obj.porcentaje_completado

    def get_esta_preparada(self, obj):
        return obj.esta_preparada

    def get_siguiente_paso(self, obj):
        return obj.siguiente_paso

    def get_puede_generar_cdps(self, obj):
        return obj.puede_generar_cdps

    def get_puede_aprobar_nomina(self, obj):
        return obj.puede_aprobar_nomina

    def get_pasos(self, obj):
        """Información detallada de cada paso"""
        from apps.nomina.infrastructure.models.empleados import Empleado
        from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
        from apps.nomina.infrastructure.models.vinculo_rubro import VinculoRubroNomina

        empresa_id = obj.empresa_id if obj.empresa else None
        anio = obj.anio

        # Paso 1: Beneficiarios
        num_empleados = Empleado.objects.filter(
            empresa_id=empresa_id,
            estado=Empleado.EstadoEmpleado.ACTIVO
        ).count() if empresa_id else 0

        paso_1 = {
            'completado': obj.paso_1_beneficiarios_creados,
            'nombre': 'Paso 1: Beneficiarios y Empleados',
            'fecha_completado': obj.paso_1_fecha_completado,
            'detalles': {
                'empleados_activos': num_empleados,
                'empleado_completo': num_empleados > 0,
            }
        }

        # Paso 2: Parámetros
        paso_2 = {
            'completado': obj.paso_2_parametros_generales,
            'nombre': 'Paso 2: Parámetros Generales',
            'fecha_completado': obj.paso_2_fecha_completado,
            'detalles': {
                'parametros_configurados': ParametroNomina.objects.filter(
                    empresa_id=empresa_id,
                    anio=anio
                ).exists() if empresa_id and anio else False,
            }
        }

        # Paso 3: Rubros
        num_rubros = VinculoRubroNomina.objects.filter(
            empresa_id=empresa_id,
            activo=True
        ).count() if empresa_id else 0

        conceptos_requeridos = VinculoRubroNomina.conceptos_requeridos()
        paso_3 = {
            'completado': obj.paso_3_rubros_vinculados,
            'nombre': 'Paso 3: Rubros Presupuestales',
            'fecha_completado': obj.paso_3_fecha_completado,
            'detalles': {
                'rubros_vinculados': num_rubros,
                'conceptos_requeridos': len(conceptos_requeridos),
                'completo': num_rubros >= len(conceptos_requeridos),
            }
        }

        return {
            'paso_1_beneficiarios': paso_1,
            'paso_2_parametros': paso_2,
            'paso_3_rubros': paso_3,
        }


class CompletarPasoSerializer(serializers.Serializer):
    """
    Serializer para completar un paso de preparación
    """
    paso = serializers.ChoiceField(
        choices=PasoPreparacion.values,
        required=True,
        help_text='Paso a completar'
    )
    observaciones = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Observaciones sobre la finalización del paso'
    )


class CrearEstadoPreparacionSerializer(serializers.Serializer):
    """
    Serializer para crear estado de preparación.
    Solo valida el año — empresa y vigencia los resuelve la vista.
    """
    anio = serializers.IntegerField(
        required=True,
        min_value=2000,
        max_value=2100,
        help_text='Año fiscal para el que se crea el estado de preparación',
    )