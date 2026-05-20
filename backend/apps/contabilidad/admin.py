from django.contrib import admin
from .infrastructure.models import (
    TipoComprobante,
    ComprobanteContable,
    AsientoContable,
    TaxonomiaSUI,
    MapeoTaxonomiaSUI
)

@admin.register(TaxonomiaSUI)
class TaxonomiaSUIAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'version', 'activo')
    list_filter = ('version', 'activo')
    search_fields = ('codigo', 'nombre')

@admin.register(MapeoTaxonomiaSUI)
class MapeoTaxonomiaSUIAdmin(admin.ModelAdmin):
    list_display = ('cuenta_contable', 'concepto_sui', 'empresa')
    list_filter = ('empresa', 'concepto_sui__version')
    search_fields = ('cuenta_contable__codigo', 'concepto_sui__codigo')
    autocomplete_fields = ['cuenta_contable', 'concepto_sui']

@admin.register(TipoComprobante)
class TipoComprobanteAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'empresa', 'consecutivo_actual')
    search_fields = ('codigo', 'nombre')
    list_filter = ('empresa',)

class AsientoContableInline(admin.TabularInline):
    model = AsientoContable
    extra = 1
    autocomplete_fields = ['cuenta', 'tercero']

# CentroCosto del módulo centros_costos ya está registrado en su propio admin.py
# No es necesario registrarlo aquí

@admin.register(ComprobanteContable)
class ComprobanteContableAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'tipo', 'numero', 'concepto', 'estado')
    list_filter = ('tipo', 'estado', 'fecha')
    search_fields = ('numero', 'concepto')
    inlines = [AsientoContableInline]

from .infrastructure.models import LibroDiario, LibroMayor, LibroAuxiliarBancos

@admin.register(LibroDiario)
class LibroDiarioAdmin(admin.ModelAdmin):
    list_display = ('numero_folio', 'fecha_registro', 'cuenta', 'comprobante', 'debito', 'credito')
    list_filter = ('empresa', 'fecha_registro')
    search_fields = ('numero_folio', 'cuenta__codigo', 'cuenta__nombre_cuenta', 'descripcion')
    readonly_fields = ('numero_folio', 'created_at', 'updated_at')
    autocomplete_fields = ['cuenta', 'comprobante']
    date_hierarchy = 'fecha_registro'

@admin.register(LibroMayor)
class LibroMayorAdmin(admin.ModelAdmin):
    list_display = ('cuenta', 'periodo', 'saldo_inicial', 'total_debitos', 'total_creditos', 'saldo_final', 'numero_movimientos')
    list_filter = ('empresa', 'periodo')
    search_fields = ('cuenta__codigo', 'cuenta__nombre_cuenta')
    readonly_fields = ('saldo_final', 'fecha_calculo', 'created_at', 'updated_at')
    autocomplete_fields = ['cuenta']

@admin.register(LibroAuxiliarBancos)
class LibroAuxiliarBancosAdmin(admin.ModelAdmin):
    list_display = ('fecha_movimiento', 'cuenta_bancaria', 'tipo_movimiento', 'numero_documento', 'debito', 'credito', 'saldo', 'conciliado')
    list_filter = ('empresa', 'tipo_movimiento', 'conciliado', 'fecha_movimiento')
    search_fields = ('numero_documento', 'beneficiario', 'concepto')
    readonly_fields = ('saldo', 'created_at')
    autocomplete_fields = ['cuenta_bancaria', 'comprobante']
    date_hierarchy = 'fecha_movimiento'

from .infrastructure.models import ConfiguracionContable

@admin.register(ConfiguracionContable)
class ConfiguracionContableAdmin(admin.ModelAdmin):
    list_display = ('empresa', 'cuenta_banco_defecto', 'cuenta_gasto_salarios', 'updated_at')
    fieldsets = (
        ('Empresa', {
            'fields': ('empresa',)
        }),
        ('Cuentas de Tesorería', {
            'fields': ('cuenta_banco_defecto', 'cuenta_caja_defecto')
        }),
        ('Cuentas de Nómina', {
            'fields': (
                'cuenta_gasto_salarios',
                'cuenta_gasto_auxilio_transporte',
                'cuenta_gasto_prestaciones',
                'cuenta_pasivo_salarios',
                'cuenta_pasivo_salud',
                'cuenta_pasivo_pension',
                'cuenta_pasivo_prestaciones',
            )
        }),
        ('Cuentas de Depreciación y Provisiones', {
            'fields': (
                'cuenta_gasto_depreciacion',
                'cuenta_gasto_provision_incobrables',
                'cuenta_provision_cartera'
            )
        }),
        ('Parámetros', {
            'fields': (
                'porcentaje_provision_cartera',
                'dias_cartera_vencida',
                'calcular_depreciacion_automatica'
            )
        })
    )
    autocomplete_fields = [
        'cuenta_banco_defecto',
        'cuenta_caja_defecto',
        'cuenta_gasto_salarios',
        'cuenta_gasto_auxilio_transporte',
        'cuenta_gasto_prestaciones',
        'cuenta_pasivo_salarios',
        'cuenta_pasivo_salud',
        'cuenta_pasivo_pension',
        'cuenta_pasivo_prestaciones',
        'cuenta_gasto_depreciacion',
        'cuenta_gasto_provision_incobrables',
        'cuenta_provision_cartera'
    ]
    readonly_fields = ('created_at', 'updated_at')

from .infrastructure.models import ComprobanteEgresoNomina, DetalleEgresoNomina

class DetalleEgresoNominaInline(admin.TabularInline):
    model = DetalleEgresoNomina
    extra = 0
    readonly_fields = ('nomina_empleado', 'beneficiario', 'tipo_concepto', 'concepto', 'valor')
    can_delete = False

@admin.register(ComprobanteEgresoNomina)
class ComprobanteEgresoNominaAdmin(admin.ModelAdmin):
    list_display = ('numero', 'fecha', 'periodo_nomina', 'total_neto', 'estado')
    list_filter = ('empresa', 'estado', 'fecha')
    search_fields = ('numero', 'concepto')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [DetalleEgresoNominaInline]

from .infrastructure.models import ActivoFijo, DepreciacionMensual

class DepreciacionMensualInline(admin.TabularInline):
    model = DepreciacionMensual
    extra = 0
    readonly_fields = ('periodo', 'valor_depreciacion', 'depreciacion_acumulada', 'valor_neto', 'created_at')
    can_delete = False

@admin.register(ActivoFijo)
class ActivoFijoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'categoria', 'valor_adquisicion', 'fecha_adquisicion', 'estado')
    list_filter = ('empresa', 'categoria', 'estado', 'metodo_depreciacion')
    search_fields = ('codigo', 'nombre', 'descripcion')
    fieldsets = (
        ('Identificación', {
            'fields': ('empresa', 'codigo', 'nombre', 'descripcion', 'categoria')
        }),
        ('Adquisición', {
            'fields': ('fecha_adquisicion', 'valor_adquisicion', 'proveedor', 'numero_factura')
        }),
        ('Depreciación', {
            'fields': ('vida_util_anos', 'valor_residual', 'metodo_depreciacion')
        }),
        ('Cuentas Contables', {
            'fields': ('cuenta_activo', 'cuenta_depreciacion_acumulada', 'cuenta_gasto_depreciacion')
        }),
        ('Ubicación', {
            'fields': ('ubicacion', 'responsable')
        }),
        ('Estado', {
            'fields': ('estado', 'fecha_baja', 'motivo_baja')
        })
    )
    autocomplete_fields = ['cuenta_activo', 'cuenta_depreciacion_acumulada', 'cuenta_gasto_depreciacion']
    readonly_fields = ('created_at', 'updated_at')
    inlines = [DepreciacionMensualInline]

@admin.register(DepreciacionMensual)
class DepreciacionMensualAdmin(admin.ModelAdmin):
    list_display = ('activo_fijo', 'periodo', 'valor_depreciacion', 'depreciacion_acumulada', 'valor_neto')
    list_filter = ('periodo', 'activo_fijo__categoria')
    search_fields = ('activo_fijo__codigo', 'activo_fijo__nombre')
    readonly_fields = ('created_at',)

from .infrastructure.models import (
    LibroAuxiliarCaja, CuentaPorCobrar, MovimientoCxC,
    CuentaPorPagar, MovimientoCxP
)

@admin.register(LibroAuxiliarCaja)
class LibroAuxiliarCajaAdmin(admin.ModelAdmin):
    list_display = ('fecha_movimiento', 'tipo_movimiento', 'beneficiario', 'ingreso', 'egreso', 'saldo', 'responsable')
    list_filter = ('empresa', 'tipo_movimiento', 'fecha_movimiento')
    search_fields = ('numero_documento', 'beneficiario', 'concepto')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'fecha_movimiento'

class MovimientoCxCInline(admin.TabularInline):
    model = MovimientoCxC
    extra = 0
    readonly_fields = ('created_at',)

@admin.register(CuentaPorCobrar)
class CuentaPorCobrarAdmin(admin.ModelAdmin):
    list_display = ('numero_factura', 'cliente', 'fecha_emision', 'fecha_vencimiento', 'valor_total', 'saldo_pendiente', 'estado', 'dias_vencidos')
    list_filter = ('empresa', 'estado', 'fecha_vencimiento')
    search_fields = ('numero_factura', 'cliente__nombre')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'fecha_emision'
    inlines = [MovimientoCxCInline]
    
    def save_model(self, request, obj, form, change):
        obj.dias_vencidos = obj.calcular_dias_vencidos()
        obj.actualizar_estado()
        super().save_model(request, obj, form, change)

@admin.register(MovimientoCxC)
class MovimientoCxCAdmin(admin.ModelAdmin):
    list_display = ('cuenta_por_cobrar', 'fecha', 'tipo', 'valor')
    list_filter = ('tipo', 'fecha')
    search_fields = ('cuenta_por_cobrar__numero_factura',)
    readonly_fields = ('created_at',)

class MovimientoCxPInline(admin.TabularInline):
    model = MovimientoCxP
    extra = 0
    readonly_fields = ('created_at',)

@admin.register(CuentaPorPagar)
class CuentaPorPagarAdmin(admin.ModelAdmin):
    list_display = ('numero_factura', 'proveedor', 'fecha_factura', 'fecha_vencimiento', 'valor_total', 'saldo_pendiente', 'estado', 'dias_para_vencimiento')
    list_filter = ('empresa', 'estado', 'fecha_vencimiento')
    search_fields = ('numero_factura', 'proveedor__nombre')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'fecha_factura'
    inlines = [MovimientoCxPInline]
    
    def save_model(self, request, obj, form, change):
        obj.dias_para_vencimiento = obj.calcular_dias_para_vencimiento()
        obj.actualizar_estado()
        super().save_model(request, obj, form, change)

@admin.register(MovimientoCxP)
class MovimientoCxPAdmin(admin.ModelAdmin):
    list_display = ('cuenta_por_pagar', 'fecha', 'tipo', 'valor')
    list_filter = ('tipo', 'fecha')
    search_fields = ('cuenta_por_pagar__numero_factura',)
    readonly_fields = ('created_at',)


from .infrastructure.models import ComprobantePagoPILA, DetalleEmpleadoPILA


class DetalleEmpleadoPILAInline(admin.TabularInline):
    model = DetalleEmpleadoPILA
    extra = 0
    readonly_fields = ('nomina_empleado', 'beneficiario', 'total_empleado')


@admin.register(ComprobantePagoPILA)
class ComprobantePagoPILAAdmin(admin.ModelAdmin):
    list_display = ('numero', 'periodo_cotizacion', 'estado', 'total_general', 'fecha_liquidacion')
    list_filter = ('estado', 'periodo_cotizacion')
    search_fields = ('numero', 'numero_planilla')
    inlines = [DetalleEmpleadoPILAInline]
