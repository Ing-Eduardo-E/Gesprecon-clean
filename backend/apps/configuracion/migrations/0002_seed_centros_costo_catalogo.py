"""
Migración de datos: Carga catálogo inicial de centros de costo.
Pobla: CentroCostoCatalogo (ADM, ACU, ALC, ASE).
"""
from django.db import migrations


def seed_centros_costo(apps, schema_editor):
    """Carga centros de costo usando el management command idempotente."""
    from django.core.management import call_command
    call_command('crear_catalogo_centros_costo', verbosity=0)


def reverse_centros_costo(apps, schema_editor):
    """Eliminar centros de costo del catálogo (rollback)."""
    CentroCostoCatalogo = apps.get_model('configuracion', 'CentroCostoCatalogo')
    CentroCostoCatalogo.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('configuracion', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(
            seed_centros_costo,
            reverse_centros_costo,
        ),
    ]
