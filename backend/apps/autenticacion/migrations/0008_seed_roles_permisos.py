"""
Migración de datos para poblar automáticamente:
- Roles del sistema (SUPERADMIN, ADMIN_GENERAL, USUARIO)
- Permisos del sistema (20 permisos en 5 módulos)

Esta migración complementa los management commands existentes.
Es idempotente y se ejecuta automáticamente con `migrate`.
"""
from django.db import migrations
from pathlib import Path
import json


_DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "autenticacion"


def _load_json(filename):
    path = _DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Archivo de datos requerido no encontrado: {path}\n"
            "Asegúrese de que el directorio data/autenticacion/ esté presente."
        )
    return json.loads(path.read_text(encoding="utf-8"))


# ─────────────────────────────────────────────────────────────────────────────
# ROLES
# ─────────────────────────────────────────────────────────────────────────────
def seed_roles(apps, schema_editor):
    Rol = apps.get_model("autenticacion", "Rol")
    data = _load_json("roles_sistema.json")

    # Paso 1: crear sin padre (evita problemas de orden)
    for item in data:
        Rol.objects.get_or_create(
            codigo=item["codigo"],
            defaults={
                "nombre": item["nombre"],
                "descripcion": item.get("descripcion", ""),
                "nivel_jerarquico": item["nivel_jerarquico"],
                "es_sistema": item.get("es_sistema", True),
                "activo": item.get("activo", True),
                "rol_padre": None,
            },
        )

    # Paso 2: asignar padres (ahora todos los roles existen)
    for item in data:
        padre_codigo = item.get("rol_padre_codigo")
        if padre_codigo:
            try:
                rol = Rol.objects.get(codigo=item["codigo"])
                padre = Rol.objects.get(codigo=padre_codigo)
                if rol.rol_padre_id != padre.pk:
                    rol.rol_padre = padre
                    rol.save(update_fields=["rol_padre"])
            except Rol.DoesNotExist:
                pass


def unseed_roles(apps, schema_editor):
    Rol = apps.get_model("autenticacion", "Rol")
    try:
        data = _load_json("roles_sistema.json")
        # Eliminar en orden inverso de jerarquía para respetar FK
        codigos_ordenados = sorted(
            data, key=lambda r: -r["nivel_jerarquico"]
        )
        for item in codigos_ordenados:
            Rol.objects.filter(codigo=item["codigo"], es_sistema=True).delete()
    except FileNotFoundError:
        pass


# ─────────────────────────────────────────────────────────────────────────────
# PERMISOS
# ─────────────────────────────────────────────────────────────────────────────
def seed_permisos(apps, schema_editor):
    Permiso = apps.get_model("autenticacion", "Permiso")
    data = _load_json("permisos_sistema.json")

    for item in data:
        Permiso.objects.get_or_create(
            codigo=item["codigo"],
            defaults={
                "nombre": item["nombre"],
                "descripcion": item.get("descripcion", ""),
                "modulo": item["modulo"],
                "es_sistema": item.get("es_sistema", True),
                "activo": item.get("activo", True),
            },
        )


def unseed_permisos(apps, schema_editor):
    Permiso = apps.get_model("autenticacion", "Permiso")
    try:
        data = _load_json("permisos_sistema.json")
        codigos = [item["codigo"] for item in data]
        Permiso.objects.filter(codigo__in=codigos, es_sistema=True).delete()
    except FileNotFoundError:
        pass


# ─────────────────────────────────────────────────────────────────────────────
# MIGRACIÓN
# ─────────────────────────────────────────────────────────────────────────────
class Migration(migrations.Migration):

    dependencies = [
        ("autenticacion", "0007_rename_auth_int_login_email_idx_auth_intent_email_863aa7_idx_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_roles,    unseed_roles,    elidable=True),
        migrations.RunPython(seed_permisos, unseed_permisos, elidable=True),
    ]
