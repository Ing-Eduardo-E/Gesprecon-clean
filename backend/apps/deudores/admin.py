from django.contrib import admin
from .models import Deudor


@admin.register(Deudor)
class DeudorAdmin(admin.ModelAdmin):
    list_display = ['numero_identificacion', 'nombre_completo', 'tipo_deudor', 'tipo_persona', 'estado', 'empresa']
    list_filter = ['tipo_deudor', 'tipo_persona', 'estado', 'empresa']
    search_fields = ['numero_identificacion', 'razon_social', 'primer_nombre', 'primer_apellido', 'codigo_cliente']
    ordering = ['razon_social', 'primer_apellido', 'primer_nombre']
    
    fieldsets = (
        ('Información Principal', {
            'fields': ('empresa', 'tipo_deudor', 'tipo_persona', 'estado')
        }),
        ('Identificación', {
            'fields': ('tipo_identificacion', 'numero_identificacion', 'digito_verificacion')
        }),
        ('Persona Natural', {
            'fields': ('primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido'),
            'classes': ('collapse',)
        }),
        ('Persona Jurídica', {
            'fields': ('razon_social',),
            'classes': ('collapse',)
        }),
        ('Dirección', {
            'fields': ('direccion', 'ciudad', 'departamento')
        }),
        ('Contacto', {
            'fields': ('telefono', 'celular', 'email')
        }),
        ('EICE - Servicios', {
            'fields': ('codigo_cliente', 'numero_cuenta_servicio', 'estrato', 'zona', 'ruta'),
            'classes': ('collapse',)
        }),
        ('Observaciones', {
            'fields': ('observaciones',),
            'classes': ('collapse',)
        }),
    )
