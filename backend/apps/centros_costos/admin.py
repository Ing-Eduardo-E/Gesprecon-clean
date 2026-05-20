"""
Configuración Django Admin para módulo de Centros de Costos

Registra los modelos del módulo centros_costos en el panel
de administración de Django.
"""
from django.contrib import admin
from django.utils.html import format_html

from .infrastructure.models import (
    CentroCostoModel,
    DistribucionCentroCostosModel,
    HistoricoDistribucionModel,
)


@admin.register(CentroCostoModel)
class CentroCostoAdmin(admin.ModelAdmin):
    """
    Admin para gestión de Centros de Costos

    Permite CRUD básico de los centros de costos del catálogo global.
    """

    list_display = [
        'codigo',
        'nombre',
        'tipo_entidad',
        'orden',
        'activo',
        'created_at',
    ]
    list_filter = [
        'tipo_entidad',
        'activo',
    ]
    search_fields = [
        'codigo',
        'nombre',
        'descripcion',
    ]
    list_editable = [
        'activo',
        'orden',
    ]
    ordering = [
        'tipo_entidad',
        'orden',
        'codigo',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'tipo_entidad',
                'codigo',
                'nombre',
            )
        }),
        ('Detalles', {
            'fields': (
                'descripcion',
                'orden',
                'activo',
            )
        }),
        ('Auditoría', {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )

    readonly_fields = [
        'created_at',
        'updated_at',
    ]

    def get_queryset(self, request):
        """Optimiza consultas con prefetch_related"""
        return super().get_queryset(request).select_related()

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        """Personaliza los choices para mostrar códigos con nombres"""
        if db_field.name == 'codigo':
            # Filtrar códigos según el tipo de entidad seleccionado
            # Esto se maneja mejor en el frontend, pero aquí mostramos todos
            pass
        return super().formfield_for_choice_field(db_field, request, **kwargs)


@admin.register(DistribucionCentroCostosModel)
class DistribucionCentroCostosAdmin(admin.ModelAdmin):
    """
    Admin para gestión de Distribuciones de Centros de Costos

    Permite CRUD básico de las distribuciones porcentuales.
    """

    list_display = [
        'empresa_nombre',
        'vigencia_anio',
        'centro_costo_codigo',
        'porcentaje',
        'activo',
        'created_at',
    ]
    list_filter = [
        'empresa',
        'vigencia',
        'activo',
        'centro_costo',
    ]
    search_fields = [
        'empresa__nombre',
        'centro_costo__nombre',
        'centro_costo__codigo',
    ]
    list_editable = [
        'activo',
        'porcentaje',
    ]
    ordering = [
        '-vigencia__anio',
        'empresa__nombre',
        'centro_costo__orden',
        'centro_costo__codigo',
    ]

    fieldsets = (
        ('Identificación', {
            'fields': (
                'empresa',
                'vigencia',
                'centro_costo',
            )
        }),
        ('Valores', {
            'fields': (
                'porcentaje',
                'activo',
            )
        }),
        ('Auditoría', {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )

    readonly_fields = [
        'created_at',
        'updated_at',
    ]

    def get_queryset(self, request):
        """Optimiza consultas con select_related"""
        return super().get_queryset(request).select_related(
            'empresa',
            'vigencia',
            'centro_costo',
        )

    def empresa_nombre(self, obj):
        """Nombre de la empresa"""
        return obj.empresa.nombre
    empresa_nombre.short_description = 'Empresa'

    def vigencia_anio(self, obj):
        """Año de la vigencia"""
        return f"{obj.vigencia.anio}"
    vigencia_anio.short_description = 'Vigencia'

    def centro_costo_codigo(self, obj):
        """Código del centro de costos"""
        return f"{obj.centro_costo.codigo} - {obj.centro_costo.nombre}"
    centro_costo_codigo.short_description = 'Centro de Costos'

    # Acción personalizada: calcular suma de porcentajes
    actions = ['calcular_suma_porcentajes']

    def calcular_suma_porcentajes(self, request, queryset):
        """
        Calcula y muestra la suma de porcentajes por empresa y vigencia

        Agrupa las distribuciones seleccionadas por (empresa, vigencia)
        y calcula la suma de porcentajes para cada grupo.
        """
        from decimal import Decimal
        from collections import defaultdict

        # Agrupar por (empresa, vigencia)
        grupos = defaultdict(lambda: Decimal('0'))
        for dist in queryset:
            clave = (dist.empresa.id, dist.vigencia.id)
            grupos[clave] += dist.porcentaje

        # Mostrar resultados
        mensaje = "Suma de porcentajes por (empresa, vigencia):<br><ul>"
        for (empresa_id, vigencia_id), suma in grupos.items():
            empresa = queryset.filter(empresa_id=empresa_id).first().empresa
            vigencia = queryset.filter(vigencia_id=vigencia_id).first().vigencia
            color = 'green' if suma == Decimal('100.00') else 'red'
            mensaje += (
                f'<li>{empresa.nombre} - V{vigencia.anio}: '
                f'<span style="color:{color}; font-weight:bold;">{suma:.2f}%</span></li>'
            )
        mensaje += '</ul>'

        self.message_user(request, format_html(mensaje))

    calcular_suma_porcentajes.short_description = 'Calcular suma de porcentajes'


@admin.register(HistoricoDistribucionModel)
class HistoricoDistribucionAdmin(admin.ModelAdmin):
    """
    Admin para gestión de Histórico de Distribuciones

    Solo lectura, ya que es un registro histórico.
    """

    list_display = [
        'empresa_nombre',
        'vigencias',
        'fecha_creacion',
        'numero_registros',
        'usuario',
    ]
    list_filter = [
        'empresa',
        'vigencia_origen',
        'vigencia_destino',
    ]
    search_fields = [
        'empresa__nombre',
        'motivo',
        'usuario',
    ]
    ordering = [
        '-fecha_creacion',
    ]
    readonly_fields = [
        'empresa',
        'vigencia_origen',
        'vigencia_destino',
        'distribucion_snapshot',
        'motivo',
        'usuario',
        'fecha_creacion',
    ]

    def get_queryset(self, request):
        """Optimiza consultas con select_related"""
        return super().get_queryset(request).select_related(
            'empresa',
            'vigencia_origen',
            'vigencia_destino',
        )

    def has_add_permission(self, request):
        """Desactiva creación (solo se crea automáticamente)"""
        return False

    def has_change_permission(self, request, obj=None):
        """Desactiva edición (es histórico)"""
        return False

    def has_delete_permission(self, request, obj=None):
        """Permite eliminación solo a superusuarios"""
        return request.user.is_superuser

    def empresa_nombre(self, obj):
        """Nombre de la empresa"""
        return obj.empresa.nombre
    empresa_nombre.short_description = 'Empresa'

    def vigencias(self, obj):
        """Muestra vigencias origen y destino"""
        return f"V{obj.vigencia_origen.anio} -> V{obj.vigencia_destino.anio}"
    vigencias.short_description = 'Vigencias'

    def numero_registros(self, obj):
        """Número de registros en el snapshot"""
        return obj.numero_registros
    numero_registros.short_description = 'Registros'

    # Mostrar snapshot como JSON formateado
    def distribucion_snapshot_display(self, obj):
        """Muestra el snapshot formateado"""
        import json
        try:
            snapshot = json.dumps(obj.distribucion_snapshot, indent=2, ensure_ascii=False)
            return format_html('<pre style="max-height:300px;overflow:auto;">{}</pre>', snapshot)
        except:
            return str(obj.distribucion_snapshot)
    distribucion_snapshot_display.short_description = 'Snapshot'


# Configuración del sitio de admin
admin.site.site_header = 'GESPRECON - Gestión Presupuestal'
admin.site.site_title = 'GESPRECON'
admin.site.index_title = 'Panel de Administración'
