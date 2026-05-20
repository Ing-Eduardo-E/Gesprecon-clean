"""
Migración de datos: Carga entidades de seguridad social Colombia 2025.
Pobla: EPS (14), FondoPension (5), ARL (7), FondoCesantias (5), CajaCompensacion (11).
"""
from django.db import migrations


def seed_entidades_seguridad_social(apps, schema_editor):
    """Carga entidades de seg. social usando el management command idempotente."""
    from django.core.management import call_command
    call_command('cargar_entidades_seguridad_social', verbosity=0)


def reverse_entidades(apps, schema_editor):
    """Vaciar entidades de seguridad social (rollback)."""
    EPS = apps.get_model('nomina', 'EPS')
    FondoPension = apps.get_model('nomina', 'FondoPension')
    FondoCesantias = apps.get_model('nomina', 'FondoCesantias')
    CajaCompensacion = apps.get_model('nomina', 'CajaCompensacion')
    ARL = apps.get_model('nomina', 'ARL')
    EPS.objects.all().delete()
    FondoPension.objects.all().delete()
    FondoCesantias.objects.all().delete()
    CajaCompensacion.objects.all().delete()
    ARL.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0013_seed_catalogos_nomina'),
    ]

    operations = [
        migrations.RunPython(
            seed_entidades_seguridad_social,
            reverse_entidades,
        ),
    ]
