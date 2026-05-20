"""
Configuración del admin de Django para Beneficiarios
"""

from django.contrib import admin

from apps.beneficiarios.models import Beneficiario


@admin.register(Beneficiario)
class BeneficiarioAdmin(admin.ModelAdmin):
    """
    Administración de Beneficiarios en Django Admin
    """

    list_display = [
        "numero_identificacion",
        "nombre_completo",
        "tipo_beneficiario",
        "tipo_persona",
        "direccion",
        "estado",
        "empresa",
    ]
    list_filter = ["tipo_beneficiario", "tipo_persona", "estado", "empresa"]
    search_fields = [
        "numero_identificacion",
        "primer_nombre",
        "primer_apellido",
        "razon_social",
        "email",
        "direccion",
    ]
    readonly_fields = ["created_at", "updated_at", "created_by", "updated_by"]

    fieldsets = (
        (
            "Información General",
            {"fields": ("empresa", "tipo_beneficiario", "tipo_persona", "estado")},
        ),
        ("Identificación", {"fields": ("tipo_identificacion", "numero_identificacion")}),
        (
            "Datos Personales",
            {
                "fields": (
                    "primer_nombre",
                    "segundo_nombre",
                    "primer_apellido",
                    "segundo_apellido",
                    "razon_social",
                )
            },
        ),
        ("Ubicación", {"fields": ("direccion", "ciudad", "departamento")}),
        ("Contacto", {"fields": ("telefono", "email")}),
        ("Información Adicional", {"fields": ("cargo",)}),
        (
            "Auditoría",
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )
