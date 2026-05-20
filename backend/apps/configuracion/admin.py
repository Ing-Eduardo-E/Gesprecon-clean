from django.contrib import admin

from .models import (
    AsignacionResponsableDocumento,
    CentroCostoCatalogo,
    DistribucionCentroCostoVigencia,
    ResponsableRolDocumento,
    ResponsableSistema,
)


@admin.register(CentroCostoCatalogo)
class CentroCostoCatalogoAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'nombre', 'es_servicio_publico', 'orden', 'activo']
    list_filter = ['es_servicio_publico', 'activo']
    ordering = ['orden']


@admin.register(DistribucionCentroCostoVigencia)
class DistribucionCentroCostoVigenciaAdmin(admin.ModelAdmin):
    list_display = ['empresa', 'vigencia', 'centro_costo', 'porcentaje_aporte', 'activo']
    list_filter = ['activo', 'vigencia__anio']
    list_select_related = ['empresa', 'vigencia', 'centro_costo']


class ResponsableRolDocumentoInline(admin.TabularInline):
    model = ResponsableRolDocumento
    extra = 0


@admin.register(ResponsableSistema)
class ResponsableSistemaAdmin(admin.ModelAdmin):
    list_display = ['empresa', 'tipo_responsable', 'nombre_completo',
                    'tipo_vinculo', 'es_activo', 'orden_visualizacion']
    list_filter = ['empresa', 'tipo_responsable', 'tipo_vinculo', 'es_activo']
    search_fields = ['nombre_manual', 'cargo_manual', 'beneficiario__nombre_completo']
    list_select_related = ['empresa', 'beneficiario']
    inlines = [ResponsableRolDocumentoInline]
    autocomplete_fields = ['beneficiario']


@admin.register(AsignacionResponsableDocumento)
class AsignacionResponsableDocumentoAdmin(admin.ModelAdmin):
    """Read-only — los snapshots son inmutables."""
    list_display = ['created_at', 'modulo', 'tipo_documento', 'documento_numero',
                    'rol', 'nombre', 'tipo_responsable']
    list_filter = ['modulo', 'tipo_documento', 'rol', 'empresa']
    search_fields = ['documento_numero', 'nombre']
    date_hierarchy = 'created_at'
    readonly_fields = [f.name for f in AsignacionResponsableDocumento._meta.get_fields()
                       if not f.is_relation or f.many_to_one]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
