"""
Migración de datos para poblar automáticamente:
- Bancos de Colombia
- Tipos de Novedad de Nómina
- Días Festivos 2025 y 2026

Esta migración es idempotente (usa get_or_create) y se ejecuta sola
al correr `python manage.py migrate` en cualquier entorno.
"""
from django.db import migrations
from pathlib import Path
import json


# Ruta base de los datos:
# backend/apps/nomina/migrations/ → subir 4 niveles → backend/ → data/nomina/
_DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "nomina"


def _load_json(filename):
    path = _DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Archivo de datos requerido no encontrado: {path}\n"
            "Asegúrese de que el directorio data/nomina/ esté presente."
        )
    return json.loads(path.read_text(encoding="utf-8"))


# ─────────────────────────────────────────────────────────────────────────────
# BANCOS
# ─────────────────────────────────────────────────────────────────────────────
def seed_bancos(apps, schema_editor):
    Banco = apps.get_model("nomina", "Banco")
    data = _load_json("bancos_colombia.json")
    for item in data:
        Banco.objects.get_or_create(
            codigo=item["codigo"],
            defaults={
                "nombre": item["nombre"],
                "is_active": item.get("is_active", True),
            },
        )


def unseed_bancos(apps, schema_editor):
    """Limpia solo los bancos del catálogo oficial (is_active True del seed)."""
    Banco = apps.get_model("nomina", "Banco")
    try:
        data = _load_json("bancos_colombia.json")
        codigos = [item["codigo"] for item in data]
        Banco.objects.filter(codigo__in=codigos).delete()
    except FileNotFoundError:
        pass


# ─────────────────────────────────────────────────────────────────────────────
# TIPOS DE NOVEDAD
# ─────────────────────────────────────────────────────────────────────────────
def seed_tipos_novedad(apps, schema_editor):
    TipoNovedad = apps.get_model("nomina", "TipoNovedad")
    data = _load_json("tipos_novedad.json")

    campos = [
        "nombre", "descripcion", "categoria",
        "afecta_devengado", "afecta_deduccion",
        "requiere_fechas", "requiere_horas", "requiere_valor",
        "activo",
    ]

    for item in data:
        defaults = {k: item[k] for k in campos if k in item}
        TipoNovedad.objects.get_or_create(
            codigo=item["codigo"],
            defaults=defaults,
        )


def unseed_tipos_novedad(apps, schema_editor):
    TipoNovedad = apps.get_model("nomina", "TipoNovedad")
    try:
        data = _load_json("tipos_novedad.json")
        codigos = [item["codigo"] for item in data]
        TipoNovedad.objects.filter(codigo__in=codigos).delete()
    except FileNotFoundError:
        pass


# ─────────────────────────────────────────────────────────────────────────────
# FESTIVOS
# ─────────────────────────────────────────────────────────────────────────────
def seed_festivos(apps, schema_editor):
    Festivo = apps.get_model("nomina", "Festivo")
    for filename in ["festivos_colombia_2025.json", "festivos_colombia_2026.json"]:
        data = _load_json(filename)
        for item in data:
            Festivo.objects.get_or_create(
                fecha=item["fecha"],
                defaults={
                    "descripcion": item.get("descripcion", ""),
                    "anio": item["anio"],
                },
            )


def unseed_festivos(apps, schema_editor):
    Festivo = apps.get_model("nomina", "Festivo")
    Festivo.objects.filter(anio__in=[2025, 2026]).delete()


# ─────────────────────────────────────────────────────────────────────────────
# MIGRACIÓN
# ─────────────────────────────────────────────────────────────────────────────
class Migration(migrations.Migration):

    dependencies = [
        ("nomina", "0012_alter_configuracionrubronomina_centro_costos_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_bancos,         unseed_bancos,         elidable=True),
        migrations.RunPython(seed_tipos_novedad,  unseed_tipos_novedad,  elidable=True),
        migrations.RunPython(seed_festivos,       unseed_festivos,       elidable=True),
    ]
