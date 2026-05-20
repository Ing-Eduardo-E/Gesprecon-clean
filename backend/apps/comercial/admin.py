from django.contrib import admin
from django.utils.html import format_html
from .models import (
    ServicioPublico, ConceptoFacturacion, TipoConcepto, Tarifa,
    ClaseUso, Suscriptor, EstadoSuscriptor, Micromedicion,
    Factura, DetalleFactura, RecaudoComercial, ParametrosFacturacion,
    PeriodoFacturacion, EstadoPeriodo, HistorialConsumo,
    AuditoriaFacturacion, ParametrosFacturacionHistorial,
)
# FASE 2: Acuerdos de Pago
from .recaudos.models import AcuerdoPago, CuotaAcuerdoPago, PagoAcuerdo


@admin.register(ConceptoFacturacion)
class ConceptoFacturacionAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'tipo', 'servicio', 'es_obligatorio')
    list_filter = ('tipo', 'servicio', 'es_obligatorio')
    search_fields = ('codigo', 'nombre')


@admin.register(Tarifa)
class TarifaAdmin(admin.ModelAdmin):
    list_display = ('concepto', 'clase_uso', 'estrato', 'valor', 'vigencia_desde', 'vigencia_hasta')
    list_filter = ('clase_uso', 'estrato', 'vigencia_desde')
    search_fields = ('concepto__nombre',)
    date_hierarchy = 'vigencia_desde'


@admin.register(Suscriptor)
class SuscriptorAdmin(admin.ModelAdmin):
    list_display = ('nuid', 'deudor', 'clase_uso', 'estado_comercial', 'tiene_micromedicion')
    list_filter = ('clase_uso', 'estado_comercial', 'tiene_micromedicion')
    search_fields = ('nuid', 'deudor__numero_identificacion', 'deudor__razon_social')
    filter_horizontal = ('servicios',)


@admin.register(Micromedicion)
class MicromedicionAdmin(admin.ModelAdmin):
    list_display = ('suscriptor', 'fecha_lectura', 'lectura_anterior', 'lectura_actual', 'consumo')
    list_filter = ('fecha_lectura',)
    search_fields = ('suscriptor__nuid',)
    date_hierarchy = 'fecha_lectura'


@admin.register(Factura)
class FacturaAdmin(admin.ModelAdmin):
    list_display = ('numero_factura', 'suscriptor', 'estado_badge', 'periodo_facturacion',
                    'fecha_emision', 'total_facturado', 'saldo_pendiente', 'mora_badge')
    list_filter = ('estado', 'fecha_emision', 'periodo_facturacion')
    search_fields = ('numero_factura', 'suscriptor__nuid')
    date_hierarchy = 'fecha_emision'
    readonly_fields = ('created_at', 'updated_at', 'created_by', 'updated_by',
                       'fecha_liquidacion', 'liquidado_por', 'fecha_anulacion', 'anulado_por',
                       'dias_mora', 'intereses_calculados')

    fieldsets = (
        ('Información General', {
            'fields': ('empresa', 'suscriptor', 'numero_factura', 'periodo_facturacion', 'periodo_facturacion_obj')
        }),
        ('Fechas', {
            'fields': ('fecha_emision', 'fecha_vencimiento')
        }),
        ('Montos', {
            'fields': ('total_facturado', 'saldo_pendiente', 'saldo_anterior', 'intereses_mora')
        }),
        ('Mora (Solo Lectura)', {
            'fields': ('dias_mora', 'intereses_calculados'),
            'classes': ('collapse',)
        }),
        ('Estado', {
            'fields': ('estado', 'tipo_facturacion', 'factura_preliquidacion')
        }),
        ('Liquidación', {
            'fields': ('fecha_liquidacion', 'liquidado_por'),
            'classes': ('collapse',)
        }),
        ('Anulación', {
            'fields': ('fecha_anulacion', 'anulado_por', 'motivo_anulacion'),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )

    def estado_badge(self, obj):
        colors = {
            'PRELIQUIDADA': '#FFA500',
            'LIQUIDADA': '#2196F3',
            'PAGADA': '#4CAF50',
            'ANULADA': '#F44336'
        }
        color = colors.get(obj.estado, '#999999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_estado_display()
        )
    estado_badge.short_description = 'Estado'

    def mora_badge(self, obj):
        """Muestra badge de mora si la factura está vencida"""
        if obj.esta_en_mora:
            dias = obj.dias_mora if obj.dias_mora > 0 else (
                (obj.fecha_vencimiento - obj.fecha_emision).days if obj.fecha_vencimiento else 0
            )
            # Calcular días reales si no está en cache
            from django.utils import timezone
            if obj.estado == 'LIQUIDADA' and obj.saldo_pendiente > 0:
                dias = (timezone.now().date() - obj.fecha_vencimiento).days

            # Color según gravedad
            if dias > 60:
                color = '#D32F2F'  # Rojo oscuro
            elif dias > 30:
                color = '#F44336'  # Rojo
            else:
                color = '#FF9800'  # Naranja

            return format_html(
                '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">{} días</span>',
                color,
                dias
            )
        return format_html('<span style="color: #4CAF50;">Al día</span>')
    mora_badge.short_description = 'Mora'


@admin.register(DetalleFactura)
class DetalleFacturaAdmin(admin.ModelAdmin):
    list_display = ('factura', 'concepto', 'cantidad', 'valor_unitario', 'subtotal')
    list_filter = ('concepto',)
    search_fields = ('factura__numero_factura',)


@admin.register(RecaudoComercial)
class RecaudoComercialAdmin(admin.ModelAdmin):
    list_display = ('factura', 'fecha_pago', 'valor_pagado', 'metodo_pago', 'referencia')
    list_filter = ('metodo_pago', 'fecha_pago')
    search_fields = ('factura__numero_factura', 'referencia')
    date_hierarchy = 'fecha_pago'
    readonly_fields = ('created_at', 'created_by')


@admin.register(ParametrosFacturacion)
class ParametrosFacturacionAdmin(admin.ModelAdmin):
    list_display = ('empresa', 'altitud_promedio', 'consumo_basico_limite',
                    'porcentaje_subsidio_e1', 'porcentaje_contribucion_e5')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Información General', {
            'fields': ('empresa',)
        }),
        ('Rangos de Consumo (CRA 750/2016)', {
            'fields': ('altitud_promedio', 'consumo_basico_limite', 'consumo_complementario_limite')
        }),
        ('Subsidios (Estratos 1-3)', {
            'fields': ('porcentaje_subsidio_e1', 'porcentaje_subsidio_e2', 'porcentaje_subsidio_e3')
        }),
        ('Contribuciones (Estratos 5-6, Comercial, Industrial)', {
            'fields': ('porcentaje_contribucion_e5', 'porcentaje_contribucion_e6',
                      'porcentaje_contribucion_comercial', 'porcentaje_contribucion_industrial')
        }),
        ('Alcantarillado y Aseo', {
            'fields': ('porcentaje_alcantarillado', 'aseo_costo_fijo', 'aseo_costo_variable_por_tonelada')
        }),
        ('Mínimo Vital', {
            'fields': ('minimo_vital_habilitado', 'minimo_vital_metros_e1', 'minimo_vital_metros_e2')
        }),
        ('Otros Cargos', {
            'fields': ('tasa_interes_mora_mensual', 'cargo_reconexion', 'cargo_instalacion_medidor')
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'updated_by'),
            'classes': ('collapse',)
        }),
    )

    def has_add_permission(self, request):
        # Solo permite crear si no existe uno para la empresa del usuario
        if hasattr(request.user, 'empresa') and request.user.empresa:
            return not ParametrosFacturacion.objects.filter(empresa=request.user.empresa).exists()
        return super().has_add_permission(request)


@admin.register(PeriodoFacturacion)
class PeriodoFacturacionAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'estado_badge', 'periodo_consumo_inicio',
                    'periodo_consumo_fin', 'fecha_facturacion', 'total_suscriptores',
                    'total_preliquidado', 'total_liquidado')
    list_filter = ('estado', 'vigencia')
    search_fields = ('codigo', 'nombre')
    date_hierarchy = 'periodo_consumo_inicio'
    readonly_fields = ('created_at', 'created_by', 'fecha_preliquidacion', 'preliquidado_por',
                       'fecha_liquidacion', 'liquidado_por', 'fecha_cierre', 'cerrado_por',
                       'total_suscriptores', 'total_preliquidado', 'total_liquidado', 'total_recaudado')

    fieldsets = (
        ('Información General', {
            'fields': ('empresa', 'vigencia', 'codigo', 'nombre')
        }),
        ('Periodo de Consumo', {
            'fields': ('periodo_consumo_inicio', 'periodo_consumo_fin', 'fecha_facturacion', 'fecha_vencimiento')
        }),
        ('Estado', {
            'fields': ('estado',)
        }),
        ('Parámetros de Facturación', {
            'fields': ('parametros_facturacion',)
        }),
        ('Estadísticas', {
            'fields': ('total_suscriptores', 'total_preliquidado', 'total_liquidado', 'total_recaudado'),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'created_by', 'fecha_preliquidacion', 'preliquidado_por',
                      'fecha_liquidacion', 'liquidado_por', 'fecha_cierre', 'cerrado_por'),
            'classes': ('collapse',)
        }),
    )

    def estado_badge(self, obj):
        colors = {
            'ABIERTO': '#2196F3',
            'PRELIQUIDADO': '#FFA500',
            'LIQUIDADO': '#4CAF50',
            'CERRADO': '#999999'
        }
        color = colors.get(obj.estado, '#999999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_estado_display()
        )
    estado_badge.short_description = 'Estado'

    actions = ['preliquidar_periodo', 'liquidar_periodo']

    def preliquidar_periodo(self, request, queryset):
        exitosos = 0
        errores = 0
        for periodo in queryset:
            try:
                if periodo.puede_preliquidar:
                    periodo.preliquidar(usuario=request.user)
                    exitosos += 1
                else:
                    errores += 1
            except Exception as e:
                self.message_user(request, f'Error en {periodo.codigo}: {str(e)}', level='ERROR')
                errores += 1

        if exitosos > 0:
            self.message_user(request, f'{exitosos} periodo(s) preliquidado(s) exitosamente')
        if errores > 0:
            self.message_user(request, f'{errores} periodo(s) con errores', level='WARNING')

    preliquidar_periodo.short_description = 'Preliquidar periodos seleccionados'

    def liquidar_periodo(self, request, queryset):
        exitosos = 0
        errores = 0
        for periodo in queryset:
            try:
                if periodo.puede_liquidar:
                    periodo.liquidar_masivo(usuario=request.user)
                    exitosos += 1
                else:
                    errores += 1
            except Exception as e:
                self.message_user(request, f'Error en {periodo.codigo}: {str(e)}', level='ERROR')
                errores += 1

        if exitosos > 0:
            self.message_user(request, f'{exitosos} periodo(s) liquidado(s) exitosamente')
        if errores > 0:
            self.message_user(request, f'{errores} periodo(s) con errores', level='WARNING')

    liquidar_periodo.short_description = 'Liquidar periodos seleccionados'


@admin.register(HistorialConsumo)
class HistorialConsumoAdmin(admin.ModelAdmin):
    list_display = ('suscriptor', 'periodo', 'consumo', 'consumo_promedio_ultimos_6_meses',
                    'desviacion_porcentual', 'anomalia_badge', 'tiene_micromedicion')
    list_filter = ('es_anomalia', 'tiene_micromedicion', 'es_promedio', 'periodo')
    search_fields = ('suscriptor__nuid', 'factura__numero_factura')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'consumo_promedio_ultimos_6_meses', 'desviacion_porcentual',
                       'es_anomalia', 'motivo_anomalia')

    def anomalia_badge(self, obj):
        if obj.es_anomalia:
            color = '#F44336' if obj.motivo_anomalia == 'CONSUMO_EXCESIVO' else '#FF9800'
            return format_html(
                '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
                color,
                obj.motivo_anomalia
            )
        return format_html(
            '<span style="background-color: #4CAF50; color: white; padding: 3px 10px; border-radius: 3px;">NORMAL</span>'
        )
    anomalia_badge.short_description = 'Anomalía'

    fieldsets = (
        ('Información Básica', {
            'fields': ('suscriptor', 'periodo', 'factura')
        }),
        ('Datos de Consumo', {
            'fields': ('consumo', 'lectura_anterior', 'lectura_actual', 'tiene_micromedicion', 'es_promedio')
        }),
        ('Análisis', {
            'fields': ('consumo_promedio_ultimos_6_meses', 'desviacion_porcentual',
                      'es_anomalia', 'motivo_anomalia')
        }),
        ('Auditoría', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(AuditoriaFacturacion)
class AuditoriaFacturacionAdmin(admin.ModelAdmin):
    list_display = ('factura', 'accion_badge', 'usuario', 'timestamp', 'estado_anterior', 'estado_nuevo')
    list_filter = ('accion', 'timestamp')
    search_fields = ('factura__numero_factura', 'usuario__username')
    date_hierarchy = 'timestamp'
    readonly_fields = ('factura', 'accion', 'estado_anterior', 'estado_nuevo',
                       'valores_anteriores', 'valores_nuevos', 'usuario', 'motivo',
                       'ip_address', 'timestamp')

    def accion_badge(self, obj):
        colors = {
            'CREACION': '#2196F3',
            'PRELIQUIDACION': '#FFA500',
            'EDICION': '#9C27B0',
            'LIQUIDACION': '#4CAF50',
            'ANULACION': '#F44336',
            'PAGO_REGISTRADO': '#00BCD4'
        }
        color = colors.get(obj.accion, '#999999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_accion_display()
        )
    accion_badge.short_description = 'Acción'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ParametrosFacturacionHistorial)
class ParametrosFacturacionHistorialAdmin(admin.ModelAdmin):
    list_display = ('version', 'empresa', 'fecha_inicio_vigencia', 'fecha_fin_vigencia',
                    'activo_badge', 'created_by')
    list_filter = ('activo', 'empresa', 'fecha_inicio_vigencia')
    search_fields = ('empresa__nombre', 'motivo_cambio')
    date_hierarchy = 'fecha_inicio_vigencia'
    readonly_fields = ('empresa', 'parametros_actual', 'version', 'snapshot',
                       'fecha_inicio_vigencia', 'fecha_fin_vigencia', 'activo',
                       'motivo_cambio', 'created_at', 'created_by')

    def activo_badge(self, obj):
        if obj.activo:
            return format_html(
                '<span style="background-color: #4CAF50; color: white; padding: 3px 10px; border-radius: 3px;">ACTIVO</span>'
            )
        return format_html(
            '<span style="background-color: #999999; color: white; padding: 3px 10px; border-radius: 3px;">INACTIVO</span>'
        )
    activo_badge.short_description = 'Estado'

    fieldsets = (
        ('Información de Versión', {
            'fields': ('empresa', 'parametros_actual', 'version', 'activo')
        }),
        ('Vigencia Temporal', {
            'fields': ('fecha_inicio_vigencia', 'fecha_fin_vigencia')
        }),
        ('Snapshot de Parámetros', {
            'fields': ('snapshot',),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('motivo_cambio', 'created_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==================== FASE 2: Admin de Acuerdos de Pago ====================

class CuotaAcuerdoPagoInline(admin.TabularInline):
    """Inline para mostrar cuotas en el detalle del acuerdo"""
    model = CuotaAcuerdoPago
    extra = 0
    can_delete = False
    readonly_fields = ('numero_cuota', 'fecha_vencimiento', 'valor_capital', 'valor_interes',
                      'valor_total', 'saldo_pendiente', 'pagada', 'fecha_pago')
    fields = ('numero_cuota', 'fecha_vencimiento', 'valor_total', 'saldo_pendiente',
             'pagada', 'fecha_pago')


class PagoAcuerdoInline(admin.TabularInline):
    """Inline para mostrar pagos en el detalle del acuerdo"""
    model = PagoAcuerdo
    extra = 0
    can_delete = False
    readonly_fields = ('fecha_pago', 'valor_pago', 'metodo_pago', 'referencia', 'created_at')
    fields = ('fecha_pago', 'valor_pago', 'metodo_pago', 'referencia')


@admin.register(AcuerdoPago)
class AcuerdoPagoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'suscriptor_info', 'estado_badge', 'fecha_acuerdo',
                    'total_deuda', 'saldo_pendiente', 'porcentaje_avance_display',
                    'cuotas_vencidas_display')
    list_filter = ('estado', 'fecha_acuerdo', 'aplica_intereses')
    search_fields = ('codigo', 'suscriptor__nuid', 'suscriptor__deudor__razon_social')
    date_hierarchy = 'fecha_acuerdo'
    readonly_fields = ('codigo', 'created_at', 'created_by', 'fecha_cumplimiento',
                       'fecha_incumplimiento', 'fecha_anulacion', 'anulado_por',
                       'porcentaje_avance', 'cuotas_vencidas', 'esta_al_dia')
    inlines = [CuotaAcuerdoPagoInline, PagoAcuerdoInline]

    fieldsets = (
        ('Información General', {
            'fields': ('empresa', 'suscriptor', 'codigo', 'fecha_acuerdo', 'fecha_primer_vencimiento')
        }),
        ('Montos', {
            'fields': (
                ('total_deuda', 'total_capital', 'total_intereses_congelados'),
                ('cuota_inicial', 'saldo_financiado', 'saldo_pendiente')
            )
        }),
        ('Condiciones', {
            'fields': (
                ('numero_cuotas', 'valor_cuota'),
                ('aplica_intereses', 'tasa_interes_mensual')
            )
        }),
        ('Estado', {
            'fields': ('estado', 'porcentaje_avance', 'cuotas_vencidas', 'esta_al_dia')
        }),
        ('Facturas Incluidas', {
            'fields': ('facturas',),
            'classes': ('collapse',)
        }),
        ('Cumplimiento', {
            'fields': ('fecha_cumplimiento', 'fecha_incumplimiento'),
            'classes': ('collapse',)
        }),
        ('Anulación', {
            'fields': ('fecha_anulacion', 'anulado_por', 'motivo_anulacion'),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'created_by', 'datos_snapshot'),
            'classes': ('collapse',)
        }),
    )

    def suscriptor_info(self, obj):
        return f"{obj.suscriptor.nuid} - {obj.suscriptor.deudor.razon_social}"
    suscriptor_info.short_description = 'Suscriptor'

    def estado_badge(self, obj):
        colors = {
            'ACTIVO': '#2196F3',
            'CUMPLIDO': '#4CAF50',
            'INCUMPLIDO': '#F44336',
            'ANULADO': '#999999'
        }
        color = colors.get(obj.estado, '#999999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_estado_display()
        )
    estado_badge.short_description = 'Estado'

    def porcentaje_avance_display(self, obj):
        porcentaje = obj.porcentaje_avance
        if porcentaje >= 80:
            color = '#4CAF50'
        elif porcentaje >= 50:
            color = '#FF9800'
        else:
            color = '#2196F3'

        return format_html(
            '<span style="color: {}; font-weight: bold;">{:.1f}%</span>',
            color,
            porcentaje
        )
    porcentaje_avance_display.short_description = 'Avance'

    def cuotas_vencidas_display(self, obj):
        vencidas = obj.cuotas_vencidas
        if vencidas > 0:
            return format_html(
                '<span style="background-color: #F44336; color: white; padding: 2px 8px; border-radius: 3px;">{}</span>',
                vencidas
            )
        return format_html('<span style="color: #4CAF50;">Al día</span>')
    cuotas_vencidas_display.short_description = 'Cuotas Vencidas'


@admin.register(CuotaAcuerdoPago)
class CuotaAcuerdoPagoAdmin(admin.ModelAdmin):
    list_display = ('acuerdo_codigo', 'numero_cuota', 'fecha_vencimiento',
                    'valor_total', 'saldo_pendiente', 'estado_badge')
    list_filter = ('pagada', 'fecha_vencimiento', 'acuerdo__estado')
    search_fields = ('acuerdo__codigo', 'acuerdo__suscriptor__nuid')
    date_hierarchy = 'fecha_vencimiento'
    readonly_fields = ('created_at', 'updated_at')

    def acuerdo_codigo(self, obj):
        return obj.acuerdo.codigo
    acuerdo_codigo.short_description = 'Acuerdo'

    def estado_badge(self, obj):
        if obj.pagada:
            return format_html(
                '<span style="background-color: #4CAF50; color: white; padding: 3px 8px; border-radius: 3px;">Pagada</span>'
            )
        elif obj.esta_vencida:
            return format_html(
                '<span style="background-color: #F44336; color: white; padding: 3px 8px; border-radius: 3px;">Vencida ({} días)</span>',
                obj.dias_mora
            )
        else:
            return format_html('<span style="color: #2196F3;">Pendiente</span>')
    estado_badge.short_description = 'Estado'


@admin.register(PagoAcuerdo)
class PagoAcuerdoAdmin(admin.ModelAdmin):
    list_display = ('acuerdo_codigo', 'fecha_pago', 'valor_pago', 'metodo_pago', 'referencia')
    list_filter = ('metodo_pago', 'fecha_pago')
    search_fields = ('acuerdo__codigo', 'referencia')
    date_hierarchy = 'fecha_pago'
    readonly_fields = ('created_at', 'created_by', 'distribucion')

    def acuerdo_codigo(self, obj):
        return obj.acuerdo.codigo
    acuerdo_codigo.short_description = 'Acuerdo'
