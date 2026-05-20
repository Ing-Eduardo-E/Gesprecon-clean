from rest_framework import serializers
from apps.contabilidad.infrastructure.models import (
    TipoComprobante,
    ComprobanteContable,
    AsientoContable,
    TaxonomiaSUI,
    MapeoTaxonomiaSUI,
    ReglaMapeoPUC,
    MapeoPersonalizadoEmpresa,
)
from apps.presupuestal.presentation.serializers.catalogos_serializers import CatalogoContableSerializer
from apps.beneficiarios.serializers.beneficiario_serializers import BeneficiarioDetailSerializer

class TaxonomiaSUISerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxonomiaSUI
        fields = '__all__'

class MapeoTaxonomiaSUISerializer(serializers.ModelSerializer):
    cuenta_detalle = CatalogoContableSerializer(source='cuenta_contable', read_only=True)
    concepto_detalle = TaxonomiaSUISerializer(source='concepto_sui', read_only=True)

    class Meta:
        model = MapeoTaxonomiaSUI
        fields = '__all__'


class ReglaMapeoPUCSerializer(serializers.ModelSerializer):
    """Regla global PUC → fila Excel SSPD (catálogo)."""

    class Meta:
        model = ReglaMapeoPUC
        fields = '__all__'


class MapeoPersonalizadoEmpresaSerializer(serializers.ModelSerializer):
    """Override por empresa de una ReglaMapeoPUC."""
    regla_detalle = ReglaMapeoPUCSerializer(source='regla', read_only=True)

    class Meta:
        model = MapeoPersonalizadoEmpresa
        fields = '__all__'
        read_only_fields = ('empresa',)

class TipoComprobanteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoComprobante
        fields = '__all__'

class AsientoContableSerializer(serializers.ModelSerializer):
    # cuenta_detalle = CatalogoContableSerializer(source='cuenta', read_only=True)
    # tercero_detalle = BeneficiarioSerializer(source='tercero', read_only=True)
    
    class Meta:
        model = AsientoContable
        fields = '__all__'

class ComprobanteContableSerializer(serializers.ModelSerializer):
    asientos = AsientoContableSerializer(many=True, read_only=True)
    tipo_detalle = TipoComprobanteSerializer(source='tipo', read_only=True)
    total_debito = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    total_credito = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    diferencia = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    descripcion = serializers.CharField(source='concepto', read_only=True)
    
    class Meta:
        model = ComprobanteContable
        fields = '__all__'
        read_only_fields = ('fecha', 'created_at', 'updated_at', 'fecha_aprobacion')

# ── Nuevos Serializers RCP-CGN ──
from apps.contabilidad.infrastructure.models import (
    PeriodoContable, SoporteContable,
    PoliticaContable, ParametrizacionEntidad, NotaEstadosFinancieros
)

class PeriodoContableSerializer(serializers.ModelSerializer):
    nombre_mes = serializers.CharField(read_only=True)
    codigo_periodo = serializers.CharField(read_only=True)
    esta_abierto = serializers.BooleanField(read_only=True)
    esta_cerrado = serializers.BooleanField(read_only=True)

    class Meta:
        model = PeriodoContable
        fields = '__all__'


class SoporteContableSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)

    class Meta:
        model = SoporteContable
        fields = '__all__'


class ParametrizacionEntidadSerializer(serializers.ModelSerializer):
    marco_normativo_display = serializers.CharField(
        source='get_marco_normativo_display', read_only=True
    )

    class Meta:
        model = ParametrizacionEntidad
        fields = '__all__'


class PoliticaContableSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    categoria_display = serializers.CharField(source='get_categoria_display', read_only=True)
    cuentas_codigos = serializers.SerializerMethodField()

    class Meta:
        model = PoliticaContable
        fields = '__all__'

    def get_cuentas_codigos(self, obj):
        return list(obj.cuentas_relacionadas.values('id', 'codigo', 'denominacion'))


class NotaEstadosFinancierosSerializer(serializers.ModelSerializer):
    estado_financiero_display = serializers.CharField(
        source='get_estado_financiero_display', read_only=True
    )

    class Meta:
        model = NotaEstadosFinancieros
        fields = '__all__'


# ── Serializers para Libros Contables ──
from apps.contabilidad.infrastructure.models import LibroDiario, LibroMayor, LibroAuxiliarBancos

class LibroDiarioSerializer(serializers.ModelSerializer):
    cuenta_detalle = CatalogoContableSerializer(source='cuenta', read_only=True)
    comprobante_numero = serializers.CharField(source='comprobante.numero', read_only=True)
    comprobante_tipo = serializers.CharField(source='comprobante.tipo.nombre', read_only=True)
    
    class Meta:
        model = LibroDiario
        fields = '__all__'

class LibroMayorSerializer(serializers.ModelSerializer):
    cuenta_detalle = CatalogoContableSerializer(source='cuenta', read_only=True)
    
    class Meta:
        model = LibroMayor
        fields = '__all__'

class LibroAuxiliarBancosSerializer(serializers.ModelSerializer):
    cuenta_detalle = CatalogoContableSerializer(source='cuenta_bancaria', read_only=True)
    comprobante_numero = serializers.CharField(source='comprobante.numero', read_only=True)
    
    class Meta:
        model = LibroAuxiliarBancos
        fields = '__all__'

# Serializer para Configuración Contable
from apps.contabilidad.infrastructure.models import ConfiguracionContable

class ConfiguracionContableSerializer(serializers.ModelSerializer):
    # Detalles de cuentas (solo lectura)
    banco_detalle = CatalogoContableSerializer(source='cuenta_banco_defecto', read_only=True)
    caja_detalle = CatalogoContableSerializer(source='cuenta_caja_defecto', read_only=True)
    
    class Meta:
        model = ConfiguracionContable
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


# ── Serializers para Comprobante Egreso Nómina ──
from apps.contabilidad.infrastructure.models import (
    ComprobanteEgresoNomina, DetalleEgresoNomina,
)


class DetalleEgresoNominaSerializer(serializers.ModelSerializer):
    beneficiario_nombre = serializers.SerializerMethodField()
    beneficiario_identificacion = serializers.CharField(
        source='beneficiario.numero_identificacion', read_only=True,
    )
    empleado_codigo = serializers.CharField(
        source='nomina_empleado.empleado.codigo', read_only=True,
    )
    tipo_concepto_display = serializers.CharField(
        source='get_tipo_concepto_display', read_only=True,
    )

    class Meta:
        model = DetalleEgresoNomina
        fields = '__all__'

    def get_beneficiario_nombre(self, obj):
        if obj.beneficiario:
            return obj.beneficiario.nombre_completo
        return ''


class ComprobanteEgresoNominaSerializer(serializers.ModelSerializer):
    detalles = DetalleEgresoNominaSerializer(many=True, read_only=True)
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True,
    )

    class Meta:
        model = ComprobanteEgresoNomina
        fields = '__all__'
        read_only_fields = ('fecha', 'created_at', 'updated_at')


# ── Serializers para Comprobante Pago PILA ──
from apps.contabilidad.infrastructure.models import (
    ComprobantePagoPILA,
    DetalleEmpleadoPILA,
)


class DetalleEmpleadoPILASerializer(serializers.ModelSerializer):
    beneficiario_nombre = serializers.SerializerMethodField()
    beneficiario_identificacion = serializers.CharField(
        source='beneficiario.numero_identificacion', read_only=True, default='',
    )

    class Meta:
        model = DetalleEmpleadoPILA
        fields = '__all__'

    def get_beneficiario_nombre(self, obj):
        if obj.beneficiario:
            return obj.beneficiario.nombre_completo
        return ''


class ComprobantePagoPILASerializer(serializers.ModelSerializer):
    detalles_empleado = DetalleEmpleadoPILASerializer(many=True, read_only=True)
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True,
    )

    class Meta:
        model = ComprobantePagoPILA
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
