"""
SERIALIZERS: Configuración y Catálogos
Serializers para la gestión de configuración, parámetros y catálogos.
Adaptados a la estructura actual de modelos.
"""
from decimal import Decimal

from apps.nomina.infrastructure.models.catalogos import (
    ARL,
    EPS,
    Banco,
    CajaCompensacion,
    FondoCesantias,
    FondoPension,
    TipoNovedad,
)
from apps.nomina.infrastructure.models.configuracion import (
    AuditoriaCalculo,
    CompanyConfig,
    ConfiguracionContable,
    RangoRetencion,
    TablaRetencion,
)
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from rest_framework import serializers

# Alias para compatibilidad
ConfiguracionNomina = CompanyConfig
BancoNomina = Banco


# ============================================
# SERIALIZERS: Catálogos
# ============================================

class EPSSerializer(serializers.ModelSerializer):
    """Serializer para EPS — expone campos PILA y regimen"""
    display_nombre = serializers.ReadOnlyField()

    class Meta:
        model = EPS
        fields = [
            'id', 'codigo', 'codigo_pila', 'nit', 'nombre', 'nombre_corto',
            'display_nombre', 'tipo_regimen', 'departamentos_cobertura', 'is_active',
        ]


class FondoPensionSerializer(serializers.ModelSerializer):
    """Serializer para AFP (Fondos de Pensión)"""
    display_nombre = serializers.ReadOnlyField()

    class Meta:
        model = FondoPension
        fields = [
            'id', 'codigo', 'codigo_pila', 'nit', 'nombre', 'nombre_corto',
            'display_nombre', 'tipo', 'is_active',
        ]


class FondoCesantiasSerializer(serializers.ModelSerializer):
    """Serializer para Fondos de Cesantías"""
    display_nombre = serializers.ReadOnlyField()

    class Meta:
        model = FondoCesantias
        fields = [
            'id', 'codigo', 'codigo_pila', 'nit', 'nombre', 'nombre_corto',
            'display_nombre', 'es_fna', 'is_active',
        ]


class CajaCompensacionSerializer(serializers.ModelSerializer):
    """Serializer para Cajas de Compensación"""
    display_nombre = serializers.ReadOnlyField()

    class Meta:
        model = CajaCompensacion
        fields = [
            'id', 'codigo', 'codigo_pila', 'nit', 'nombre', 'nombre_corto',
            'display_nombre', 'departamento', 'codigo_departamento', 'is_active',
        ]


class ARLSerializer(serializers.ModelSerializer):
    """Serializer para ARL"""
    display_nombre = serializers.ReadOnlyField()

    class Meta:
        model = ARL
        fields = [
            'id', 'codigo', 'codigo_pila', 'nit', 'nombre', 'nombre_corto',
            'display_nombre', 'tipo', 'is_active',
        ]


class BancoNominaSerializer(serializers.ModelSerializer):
    """Serializer para Bancos"""
    class Meta:
        model = Banco
        fields = ['id', 'codigo', 'nombre', 'is_active']


class TipoNovedadSerializer(serializers.ModelSerializer):
    """Serializer para Tipos de Novedad"""

    class Meta:
        model = TipoNovedad
        fields = [
            'id', 'codigo', 'nombre', 'descripcion', 'categoria',
            'afecta_devengado', 'afecta_deduccion', 'requiere_fechas',
            'requiere_horas', 'requiere_valor',
            'activo',
        ]
        read_only_fields = ['id']


# ============================================
# SERIALIZERS: Configuración de Empresa
# ============================================

class ConfiguracionNominaSerializer(serializers.ModelSerializer):
    """Serializer para configuración de nómina (CompanyConfig)"""

    class Meta:
        model = CompanyConfig
        fields = [
            'empresa_id', 'razon_social', 'nit', 'digito_verificacion',
            'tipo_persona', 'direccion', 'municipio', 'departamento',
            'telefono', 'email',
            'representante_legal', 'representante_legal_documento',
            'clase_riesgo_arl', 'arl_id', 'periodicidad_pago',
            'metodo_pago', 'fecha_inicio_calculo',
            'nomina_electronica_activa', 'logo_url',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['empresa_id', 'created_at', 'updated_at']


class ConfiguracionNominaUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar configuración"""

    class Meta:
        model = CompanyConfig
        fields = [
            'razon_social', 'nit', 'digito_verificacion', 'tipo_persona',
            'direccion', 'municipio', 'departamento', 'telefono', 'email',
            'representante_legal', 'representante_legal_documento',
            'clase_riesgo_arl', 'arl_id', 'periodicidad_pago',
            'metodo_pago', 'fecha_inicio_calculo',
            'nomina_electronica_activa', 'logo_url',
        ]


# ============================================
# SERIALIZERS: Parámetros Anuales
# ============================================

class ParametrosAnualesSerializer(serializers.ModelSerializer):
    """Serializer para parámetros de nómina (ParametroNomina por empresa+vigencia)."""
    anio = serializers.IntegerField(source='vigencia.anio', read_only=True)
    vigencia_id = serializers.IntegerField(source='vigencia.id', read_only=True)
    # Aliases para compatibilidad con el frontend existente
    smlmv = serializers.DecimalField(source='salario_minimo_mensual', max_digits=14, decimal_places=2)
    auxilio_transporte = serializers.DecimalField(source='auxilio_transporte_valor', max_digits=14, decimal_places=2)
    auxilio_conectividad_digital = serializers.DecimalField(source='auxilio_conectividad_valor', max_digits=14, decimal_places=2)
    subsidio_alimentacion = serializers.DecimalField(source='subsidio_alimentacion_valor', max_digits=14, decimal_places=2)
    tope_auxilio_transporte = serializers.DecimalField(read_only=True, max_digits=14, decimal_places=2)
    tope_maximo_ibc = serializers.DecimalField(read_only=True, max_digits=14, decimal_places=2)
    tope_minimo_ibc = serializers.DecimalField(read_only=True, max_digits=14, decimal_places=2)
    vigente = serializers.SerializerMethodField()

    def get_vigente(self, obj):
        return True  # Si existe el registro, es vigente para su empresa+vigencia

    class Meta:
        model = ParametroNomina
        fields = [
            'id', 'vigencia_id', 'anio',
            'smlmv', 'auxilio_transporte', 'auxilio_conectividad_digital',
            'subsidio_alimentacion', 'uvt',
            'tope_auxilio_transporte', 'tope_maximo_ibc', 'tope_minimo_ibc',
            'umbral_bonificacion_servicios',
            # Tasas seguridad social (empleado)
            'tasa_salud_empleado', 'tasa_pension_empleado',
            # Tasas seguridad social y parafiscales (empleador)
            'tasa_salud_empleador', 'tasa_pension_empleador',
            'tasa_caja_compensacion', 'tasa_icbf', 'tasa_sena',
            # Aportes especiales sector público
            'tasa_esap', 'tasa_ministerio_educacion',
            # Prestaciones
            'tasa_intereses_cesantias',
            'porcentaje_bonificacion_bajo', 'porcentaje_bonificacion_alto',
            'vigente',
        ]
        read_only_fields = ['id', 'vigencia_id', 'anio', 'tope_auxilio_transporte', 'tope_maximo_ibc', 'tope_minimo_ibc']


class ParametrosAnualesCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear parámetros de nómina (empresa+vigencia).
    Todos los campos salvo vigencia_id, smlmv y auxilio_transporte son opcionales
    y usan los valores por defecto del modelo cuando no se proporcionan.
    """
    vigencia_id = serializers.IntegerField(write_only=True)
    # Aliases para compatibilidad con el frontend existente
    smlmv = serializers.DecimalField(source='salario_minimo_mensual', max_digits=14, decimal_places=2, required=False, default=Decimal('0'))
    auxilio_transporte = serializers.DecimalField(source='auxilio_transporte_valor', max_digits=14, decimal_places=2, required=False, default=Decimal('0'))
    auxilio_conectividad_digital = serializers.DecimalField(source='auxilio_conectividad_valor', max_digits=14, decimal_places=2, required=False, default=Decimal('0'))
    subsidio_alimentacion = serializers.DecimalField(source='subsidio_alimentacion_valor', max_digits=14, decimal_places=2, required=False, default=Decimal('0'))
    # Campos con default en el modelo — opcionales en creación
    uvt = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, default=Decimal('0'))
    umbral_bonificacion_servicios = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, default=Decimal('0'))
    tasa_salud_empleado = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.04000'))
    tasa_pension_empleado = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.04000'))
    tasa_salud_empleador = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.08500'))
    tasa_pension_empleador = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.12000'))
    tasa_caja_compensacion = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.04000'))
    tasa_icbf = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.03000'))
    tasa_sena = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.00500'))
    tasa_esap = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.00500'))
    tasa_ministerio_educacion = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.01000'))
    tasa_intereses_cesantias = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.12000'))
    porcentaje_bonificacion_bajo = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.50000'))
    porcentaje_bonificacion_alto = serializers.DecimalField(max_digits=7, decimal_places=5, required=False, default=Decimal('0.35000'))

    class Meta:
        model = ParametroNomina
        fields = [
            'vigencia_id', 'smlmv', 'auxilio_transporte',
            'auxilio_conectividad_digital', 'subsidio_alimentacion', 'uvt',
            'umbral_bonificacion_servicios',
            # Tasas seguridad social (empleado)
            'tasa_salud_empleado', 'tasa_pension_empleado',
            # Tasas seguridad social y parafiscales (empleador)
            'tasa_salud_empleador', 'tasa_pension_empleador',
            'tasa_caja_compensacion', 'tasa_icbf', 'tasa_sena',
            # Aportes especiales sector público
            'tasa_esap', 'tasa_ministerio_educacion',
            # Prestaciones
            'tasa_intereses_cesantias',
            'porcentaje_bonificacion_bajo', 'porcentaje_bonificacion_alto',
        ]


# ============================================
# SERIALIZERS: Retención en la Fuente
# ============================================

class RangoRetencionSerializer(serializers.ModelSerializer):
    """Serializer para rangos de retención"""

    class Meta:
        model = RangoRetencion
        fields = ['id', 'uvt_desde', 'uvt_hasta', 'tarifa_marginal', 'uvt_adicional']
        read_only_fields = ['id']


class TablaRetencionSerializer(serializers.ModelSerializer):
    """Serializer para tabla de retención"""
    rangos = RangoRetencionSerializer(many=True, read_only=True)

    class Meta:
        model = TablaRetencion
        fields = [
            'id', 'anio', 'tipo_procedimiento', 'descripcion', 'vigente',
            'rangos', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TablaRetencionCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear tabla de retención"""
    rangos = RangoRetencionSerializer(many=True)

    class Meta:
        model = TablaRetencion
        fields = ['anio', 'tipo_procedimiento', 'descripcion', 'rangos']

    def create(self, validated_data):
        rangos_data = validated_data.pop('rangos')
        tabla = TablaRetencion.objects.create(**validated_data)
        for rango_data in rangos_data:
            RangoRetencion.objects.create(tabla=tabla, **rango_data)
        return tabla


# ============================================
# SERIALIZERS: Configuración Contable
# ============================================

class ConfiguracionContableSerializer(serializers.ModelSerializer):
    """Serializer para configuración contable"""

    class Meta:
        model = ConfiguracionContable
        fields = [
            'id', 'empresa_id',
            'cuenta_salarios', 'cuenta_auxilio_transporte',
            'cuenta_horas_extras', 'cuenta_comisiones', 'cuenta_bonificaciones',
            'cuenta_vacaciones', 'cuenta_primas', 'cuenta_cesantias',
            'cuenta_intereses_cesantias',
            'cuenta_salud_empleador', 'cuenta_pension_empleador',
            'cuenta_arl', 'cuenta_sena', 'cuenta_icbf', 'cuenta_caja',
            'cuenta_provision_cesantias', 'cuenta_provision_intereses',
            'cuenta_provision_prima', 'cuenta_provision_vacaciones',
            'cuenta_retencion_fuente', 'cuenta_salud_empleado',
            'cuenta_pension_empleado', 'cuenta_fsp',
            'cuenta_embargos', 'cuenta_prestamos', 'cuenta_otras_deducciones',
            'cuenta_nomina_por_pagar', 'cuenta_banco_nomina',
            'activa', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# ============================================
# SERIALIZERS: Auditoría
# ============================================

class AuditoriaCalculoSerializer(serializers.ModelSerializer):
    """Serializer para auditoría de cálculos"""

    class Meta:
        model = AuditoriaCalculo
        fields = [
            'id', 'periodo_id', 'nomina_empleado_id',
            'concepto_codigo', 'concepto_nombre', 'tipo_operacion',
            'base_calculo', 'porcentaje', 'factor', 'dias', 'horas',
            'valor_calculado', 'formula_aplicada', 'parametros_usados',
            'observaciones', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


# ============================================
# SERIALIZERS: Resumen Dashboard
# ============================================

class DashboardNominaSerializer(serializers.Serializer):
    """Serializer para dashboard de nómina"""
    total_empleados = serializers.IntegerField()
    empleados_activos = serializers.IntegerField()
    total_nomina_mes = serializers.DecimalField(max_digits=18, decimal_places=2)
    total_aportes_mes = serializers.DecimalField(max_digits=18, decimal_places=2)
    periodos_abiertos = serializers.IntegerField()
    novedades_pendientes = serializers.IntegerField()
    solicitudes_vacaciones_pendientes = serializers.IntegerField()
    proximos_vencimientos = serializers.ListField(
        child=serializers.DictField()
    )


class ResumenPeriodoSerializer(serializers.Serializer):
    """Serializer para resumen de período"""
    periodo_id = serializers.IntegerField()
    codigo = serializers.CharField()
    tipo_nomina = serializers.CharField()
    estado = serializers.CharField()
    total_empleados = serializers.IntegerField()
    total_devengados = serializers.DecimalField(max_digits=18, decimal_places=2)
    total_deducciones = serializers.DecimalField(max_digits=18, decimal_places=2)
    total_neto = serializers.DecimalField(max_digits=18, decimal_places=2)
    total_aportes_empleador = serializers.DecimalField(max_digits=18, decimal_places=2)
    costo_total = serializers.DecimalField(max_digits=18, decimal_places=2)
    empleados_por_estado = serializers.DictField()


# ============================================
# SERIALIZERS: Configuración de Rubros Nómina
# ============================================

class ConfiguracionRubroNominaSerializer(serializers.ModelSerializer):
    """
    Serializer para ConfiguracionRubroNomina.
    Para entidades PÚB: centro_costos = null  (una config por grupo).
    Para EICE:       centro_costos = FK a CentroCostoModel (N configs por grupo).
    """
    from apps.nomina.infrastructure.models.configuracion_rubros import ConfiguracionRubroNomina

    grupo_label       = serializers.SerializerMethodField()
    rubro_codigo      = serializers.SerializerMethodField()
    rubro_nombre      = serializers.SerializerMethodField()
    centro_costos_label = serializers.SerializerMethodField()
    centro_costos_codigo = serializers.CharField(
        source='centro_costos.codigo',
        read_only=True,
        default=None
    )

    class Meta:
        from apps.nomina.infrastructure.models.configuracion_rubros import ConfiguracionRubroNomina
        model  = ConfiguracionRubroNomina
        fields = [
            'id', 'vigencia', 'grupo', 'grupo_label',
            'centro_costos', 'centro_costos_codigo', 'centro_costos_label',
            'rubro', 'rubro_codigo', 'rubro_nombre',
            'activo',
        ]
        extra_kwargs = {
            'rubro': {'write_only': False},
        }

    def get_grupo_label(self, obj):
        from apps.nomina.infrastructure.models.configuracion_rubros import GrupoGasto
        return GrupoGasto(obj.grupo).label if obj.grupo else ''

    def get_centro_costos_label(self, obj):
        if obj.centro_costos:
            return obj.centro_costos.nombre
        return ''

    def get_rubro_codigo(self, obj):
        try:
            return obj.rubro.codigo_completo if obj.rubro else ''
        except Exception:
            return ''

    def get_rubro_nombre(self, obj):
        try:
            return obj.rubro.nombre if obj.rubro else ''
        except Exception:
            return ''

    def validate(self, data):
        request = self.context.get('request')
        empresa = getattr(getattr(request, 'user', None), 'empresa', None)
        if not empresa:
            raise serializers.ValidationError("Usuario sin empresa asignada.")

        vigencia     = data.get('vigencia',      getattr(self.instance, 'vigencia', None))
        grupo        = data.get('grupo',          getattr(self.instance, 'grupo', None))
        centro_costos = data.get('centro_costos', getattr(self.instance, 'centro_costos', None))
        rubro        = data.get('rubro',          getattr(self.instance, 'rubro', None))

        # ─── Validar vigencia fiscal ──────────────────────────────────────────
        # El año DEBE corresponder a una VigenciaFiscal existente de la empresa.
        # Esto impide crear/actualizar configuraciones fuera de la vigencia activa.
        if vigencia:
            from apps.comun.models import VigenciaFiscal
            if not VigenciaFiscal.objects.filter(empresa=empresa, anio=vigencia).exists():
                raise serializers.ValidationError(
                    {'vigencia': (
                        f'No existe una vigencia fiscal para el año {vigencia} en esta empresa. '
                        f'Cree la vigencia en Vigencias Fiscales antes de configurar rubros de nómina.'
                    )}
                )

        # Para EICE: centro_costos es obligatorio
        if empresa.es_eice and not centro_costos:
            raise serializers.ValidationError(
                {'centro_costos': 'Para empresas EICE el centro de costos es obligatorio.'}
            )

        # Para entidades públicas: centro_costos debe ser null
        if not empresa.es_eice and centro_costos:
            raise serializers.ValidationError(
                {'centro_costos': 'El centro de costos solo aplica para empresas EICE.'}
            )

        # Validar que el rubro tenga el mismo centro_costos (solo para EICE)
        if empresa.es_eice and rubro and centro_costos:
            if rubro.centro_costos and rubro.centro_costos != centro_costos:
                raise serializers.ValidationError(
                    {'rubro': f'El rubro seleccionado pertenece al centro {rubro.centro_costos} '
                               f'pero la configuración es para {centro_costos}.'}
                )

        # Validar unicidad empresa+vigencia+grupo+centro_costos
        from apps.nomina.infrastructure.models.configuracion_rubros import ConfiguracionRubroNomina
        qs = ConfiguracionRubroNomina.objects.filter(
            empresa=empresa, vigencia=vigencia, grupo=grupo, centro_costos=centro_costos
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            cc_label = f" [{centro_costos.codigo if centro_costos else ''}]" if centro_costos else ''
            raise serializers.ValidationError(
                f"Ya existe una configuración para el grupo '{grupo}'{cc_label} en la vigencia {vigencia}."
            )
        return data

    def create(self, validated_data):
        request = self.context.get('request')
        empresa = request.user.empresa
        from apps.nomina.infrastructure.models.configuracion_rubros import ConfiguracionRubroNomina
        return ConfiguracionRubroNomina.objects.create(empresa=empresa, **validated_data)

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance
