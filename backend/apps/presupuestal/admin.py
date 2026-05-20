from django.contrib import admin
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
from apps.presupuestal.infrastructure.models.reservas import (
    ReservaPresupuestal,
    MovimientoReserva,
    TipoReserva,
    EstadoReserva
)

@admin.register(CatalogoContable)
class CatalogoContableAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'denominacion', 'tipo_entidad', 'naturaleza')
    search_fields = ('codigo', 'denominacion')
    list_filter = ('tipo_entidad', 'naturaleza', 'clase_contable')
    ordering = ('codigo',)


class MovimientoReservaInline(admin.TabularInline):
    """Inline para ver los movimientos de una reserva"""
    model = MovimientoReserva
    extra = 0
    readonly_fields = (
        'tipo_movimiento', 'valor', 'fecha', 'usuario',
        'observacion', 'pago_relacionado'
    )
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(ReservaPresupuestal)
class ReservaPresupuestalAdmin(admin.ModelAdmin):
    """Admin para Reservas Presupuestales y Cuentas por Pagar"""
    
    list_display = (
        'numero_reserva', 'tipo_reserva', 'estado',
        'vigencia_origen', 'vigencia_ejecucion',
        'valor_constituido', 'valor_ejecutado', 'saldo_pendiente',
        'tipo_gasto', 'fecha_constitucion'
    )
    list_filter = (
        'tipo_reserva', 'estado', 'tipo_gasto',
        'vigencia_origen', 'vigencia_ejecucion',
        'empresa'
    )
    search_fields = (
        'numero_reserva', 'concepto',
        'rp_origen__numero', 'op_origen__numero',
        'rubro__codigo', 'beneficiario_nombre'
    )
    readonly_fields = (
        'numero_reserva', 'fecha_constitucion',
        'fecha_ejecucion', 'fecha_cancelacion',
        'valor_ejecutado', 'valor_cancelado', 'saldo_pendiente',
        'created_by', 'ejecutado_por', 'cancelado_por',
        'created_at', 'updated_at'
    )
    raw_id_fields = (
        'empresa', 'vigencia_origen', 'vigencia_ejecucion',
        'rubro', 'rp_origen', 'op_origen', 'acto_constitucion'
    )
    date_hierarchy = 'fecha_constitucion'
    inlines = [MovimientoReservaInline]
    
    fieldsets = (
        ('Identificación', {
            'fields': (
                'empresa', 'numero_reserva', 'tipo_reserva', 'estado'
            )
        }),
        ('Vigencias', {
            'fields': (
                'vigencia_origen', 'vigencia_ejecucion'
            )
        }),
        ('Origen', {
            'fields': (
                'rp_origen', 'op_origen', 'rubro', 'tipo_gasto'
            )
        }),
        ('Valores', {
            'fields': (
                'valor_constituido', 'valor_ejecutado',
                'valor_cancelado', 'saldo_pendiente'
            )
        }),
        ('Beneficiario', {
            'fields': (
                'beneficiario_nombre', 'beneficiario_tipo_documento',
                'beneficiario_documento'
            )
        }),
        ('Información', {
            'fields': (
                'concepto', 'justificacion_constitucion', 'observaciones',
                'acto_constitucion', 'fecha_limite_ejecucion'
            )
        }),
        ('Fechas', {
            'fields': (
                'fecha_constitucion', 'fecha_ejecucion',
                'fecha_cancelacion'
            ),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': (
                'created_by', 'created_at', 'updated_at',
                'ejecutado_por', 'cancelado_por'
            ),
            'classes': ('collapse',)
        }),
    )
    
    def saldo_pendiente(self, obj):
        """Calcula el saldo pendiente"""
        return obj.valor_constituido - obj.valor_ejecutado - obj.valor_cancelado
    saldo_pendiente.short_description = 'Saldo Pendiente'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'empresa', 'vigencia_origen', 'vigencia_ejecucion',
            'rubro', 'rp_origen', 'op_origen'
        )


@admin.register(MovimientoReserva)
class MovimientoReservaAdmin(admin.ModelAdmin):
    """Admin para Movimientos de Reserva"""
    
    list_display = (
        'reserva', 'tipo_movimiento', 'valor', 'fecha', 'usuario'
    )
    list_filter = ('tipo_movimiento', 'fecha')
    search_fields = ('reserva__numero_reserva', 'observacion')
    readonly_fields = ('reserva', 'tipo_movimiento', 'valor', 'fecha', 'usuario')
    raw_id_fields = ('pago_relacionado',)
    date_hierarchy = 'fecha'
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False

