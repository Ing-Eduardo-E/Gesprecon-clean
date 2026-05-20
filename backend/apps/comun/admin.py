from django import forms
from django.contrib import admin
from django.utils.html import format_html
from django.contrib import messages
from .models.empresa import Empresa
from .models.vigencia_fiscal import VigenciaFiscal, EstadoVigencia


# ============================================================================
# WIDGET: Checkboxes para campo 'servicios' (JSONField)
# ============================================================================

SERVICIOS_PUBLICOS_CHOICES = [
    ('ACUEDUCTO', 'Acueducto'),
    ('ALCANTARILLADO', 'Alcantarillado'),
    ('ASEO', 'Aseo'),
    ('GAS', 'Gas'),
    ('ENERGIA', 'Energía'),
    ('TELECOMUNICACIONES', 'Telecomunicaciones'),
]


class ServiciosCheckboxWidget(forms.CheckboxSelectMultiple):
    """Widget de checkboxes para seleccionar servicios públicos"""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('choices', SERVICIOS_PUBLICOS_CHOICES)
        super().__init__(*args, **kwargs)

    def format_value(self, value):
        """Acepta lista Python directamente (desde JSONField)"""
        if isinstance(value, list):
            return value
        return super().format_value(value)


class ServiciosMultipleChoiceField(forms.MultipleChoiceField):
    """Campo múltiple que guarda/carga desde JSONField (lista Python)"""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('choices', SERVICIOS_PUBLICOS_CHOICES)
        kwargs.setdefault('required', False)
        kwargs.setdefault('widget', ServiciosCheckboxWidget())
        super().__init__(*args, **kwargs)

    def prepare_value(self, value):
        """Convierte valor del JSONField (lista) para el widget"""
        if isinstance(value, list):
            return value
        return []

    def to_python(self, value):
        """Devuelve lista Python para guardar en JSONField"""
        result = super().to_python(value)
        return list(result)


class EmpresaAdminForm(forms.ModelForm):
    """Formulario personalizado para Empresa con checkboxes en servicios"""

    servicios = ServiciosMultipleChoiceField(
        label='Servicios Públicos',
        help_text='Selecciona los servicios públicos que presta la empresa (solo para EICE)',
    )

    class Meta:
        model = Empresa
        fields = '__all__'


# ============================================================================
# INLINE: Vigencias de Empresa
# ============================================================================

class VigenciaFiscalInline(admin.TabularInline):
    """
    Inline para mostrar vigencias de una empresa en el admin de Empresa

    Caracteristicas:
    - Solo lectura (no permite crear/editar desde aqui)
    - Muestra informacion clave con formato
    - Link para ir al detalle de la vigencia
    """
    model = VigenciaFiscal
    extra = 0
    can_delete = False

    fields = ['anio_display', 'estado_display', 'tipo_periodo', 'fecha_apertura', 'fecha_cierre', 'rezago_display']
    readonly_fields = ['anio_display', 'estado_display', 'tipo_periodo', 'fecha_apertura', 'fecha_cierre', 'rezago_display']

    def has_add_permission(self, request, obj=None):
        """No permitir crear vigencias desde aqui (usar el modulo de vigencias)"""
        return False

    def has_change_permission(self, request, obj=None):
        """No permitir editar vigencias desde aqui (usar el modulo de vigencias)"""
        return False

    @admin.display(description='Anio')
    def anio_display(self, obj):
        """Anio con badge de color"""
        color_map = {
            EstadoVigencia.ABIERTA: '#10b981',
            EstadoVigencia.FUTURA: '#3b82f6',
            EstadoVigencia.CERRADA: '#6b7280',
        }
        color = color_map.get(obj.estado, '#6b7280')

        return format_html(
            '<strong style="color: {};">{}</strong>',
            color,
            obj.anio
        )

    @admin.display(description='Estado')
    def estado_display(self, obj):
        """Estado con badge"""
        badge_map = {
            EstadoVigencia.ABIERTA: '✓ ABIERTA',
            EstadoVigencia.FUTURA: '⏳ FUTURA',
            EstadoVigencia.CERRADA: '🔒 CERRADA',
        }
        return badge_map.get(obj.estado, obj.estado)

    @admin.display(description='Rezago')
    def rezago_display(self, obj):
        """Indica si tiene rezago"""
        if not obj.tiene_rezago:
            return '—'

        rezago_parts = []
        if obj.tiene_reservas:
            rezago_parts.append('RP')
        if obj.tiene_cuentas_pagar:
            rezago_parts.append('CPP')

        return format_html(
            '<span style="color: #f59e0b;">⚠️ {}</span>',
            ', '.join(rezago_parts)
        )

    def get_queryset(self, request):
        """Optimizar queryset"""
        qs = super().get_queryset(request)
        return qs.order_by('-anio')


# ============================================================================
# ADMIN: Empresa
# ============================================================================

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    """Administrador para el modelo Empresa"""

    form = EmpresaAdminForm

    list_display = ('nombre', 'nit', 'tipo', 'email', 'ciudad', 'departamento', 'activa', 'created_at')
    list_filter = ('tipo', 'departamento', 'activa', 'created_at')
    search_fields = ('nombre', 'nit', 'email', 'razon_social')
    ordering = ('nombre',)
    readonly_fields = ('created_at', 'updated_at')

    # Agregar inline de vigencias
    inlines = [VigenciaFiscalInline]

    fieldsets = (
        ('Informacion Basica', {
            'fields': ('nombre', 'razon_social', 'nit', 'tipo')
        }),
        ('Ubicacion', {
            'fields': ('departamento', 'ciudad', 'direccion', 'codigo_dane_municipio')
        }),
        ('Contacto', {
            'fields': ('email', 'telefono')
        }),
        ('Representacion Legal', {
            'fields': ('representante_legal', 'cargo_representante'),
            'classes': ('collapse',)
        }),
        ('Servicios Publicos (Solo EICE)', {
            'fields': ('servicios', 'nuid', 'nups'),
            'classes': ('collapse',),
            'description': 'Campos especificos para Empresas Industriales y Comerciales del Estado'
        }),
        ('Imagen Corporativa', {
            'fields': ('logotipo',),
            'classes': ('collapse',)
        }),
        ('Configuracion', {
            'fields': ('activa', 'vigencia_actual')
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_form(self, request, obj=None, **kwargs):
        """Personalizar el formulario segun el tipo de empresa"""
        form = super().get_form(request, obj, **kwargs)

        # Ayuda contextual para campos especificos de EICE
        if 'nuid' in form.base_fields:
            form.base_fields['nuid'].help_text = "Solo para EICE - Numero ante la Superintendencia de Servicios Publicos"

        if 'nups' in form.base_fields:
            form.base_fields['nups'].help_text = "Solo para EICE con servicio de aseo"

        return form

    def save_model(self, request, obj, form, change):
        """Validaciones adicionales al guardar y auto-crear vigencia"""
        # Si no es EICE, limpiar campos especificos
        if obj.tipo != 'EICE':
            obj.nuid = None
            obj.nups = None
            obj.servicios = []

        # Guardar primero la empresa
        super().save_model(request, obj, form, change)

        # Si es una empresa nueva, crear vigencia del anio actual automaticamente
        if not change:
            # Usar la funcion de timezone de Colombia
            from apps.comun.utils.timezone_utils import get_colombia_date_today
            anio_actual = get_colombia_date_today().year

            try:
                # Usar Date para fecha_apertura (es un date, no datetime)
                from datetime import date
                vigencia = VigenciaFiscal.objects.create(
                    empresa=obj,
                    anio=anio_actual,
                    estado=EstadoVigencia.ABIERTA,
                    fecha_apertura=date(anio_actual, 1, 1),
                    tipo_periodo='ANUAL'
                )

                # Asignar como vigencia actual
                obj.vigencia_actual = vigencia
                obj.save(update_fields=['vigencia_actual'])

                messages.success(
                    request,
                    f'✓ Empresa creada exitosamente. Se creo automaticamente la vigencia fiscal {anio_actual}'
                )
            except Exception as e:
                messages.warning(
                    request,
                    f'Empresa creada, pero hubo un error al crear la vigencia: {str(e)}'
                )


# ============================================================================
# ADMIN: Vigencia Fiscal
# ============================================================================

@admin.register(VigenciaFiscal)
class VigenciaFiscalAdmin(admin.ModelAdmin):
    """Administrador para el modelo VigenciaFiscal"""

    list_display = ('empresa', 'anio', 'estado_display', 'tipo_periodo', 'fecha_apertura', 'fecha_cierre', 'tiene_rezago_display')
    list_filter = ('estado', 'tipo_periodo', 'empresa')
    search_fields = ('empresa__nombre', 'anio')
    ordering = ('empresa', '-anio')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Empresa y Anio', {
            'fields': ('empresa', 'anio', 'estado')
        }),
        ('Configuracion', {
            'fields': ('tipo_periodo', 'fecha_apertura', 'fecha_cierre')
        }),
        ('Rezago Presupuestal', {
            'fields': ('tiene_reservas', 'tiene_cuentas_pagar'),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    @admin.display(description='Estado')
    def estado_display(self, obj):
        """Estado con badge y color"""
        badge_map = {
            EstadoVigencia.ABIERTA: ('✓ ABIERTA', 'green'),
            EstadoVigencia.FUTURA: ('⏳ FUTURA', 'blue'),
            EstadoVigencia.CERRADA: ('🔒 CERRADA', 'gray'),
        }
        texto, color_class = badge_map.get(obj.estado, (obj.estado, 'gray'))

        color_map = {
            'green': '#10b981',
            'blue': '#3b82f6',
            'gray': '#6b7280'
        }

        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color_map[color_class],
            texto
        )

    @admin.display(description='Tiene Rezago', boolean=True)
    def tiene_rezago_display(self, obj):
        """Indica si tiene rezago"""
        return obj.tiene_rezago
