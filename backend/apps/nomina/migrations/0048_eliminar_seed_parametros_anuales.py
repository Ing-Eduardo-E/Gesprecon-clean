"""
Migración de limpieza: Elimina el registro ParametrosAnuales 2025 que pudo
haber sido creado automáticamente por la migración 0016 (ahora neutralizada).

Los parámetros de nómina son responsabilidad de cada empresa y deben ser
creados por el Administrador General en ParametroNomina (por empresa+vigencia).
"""
from django.db import migrations


def eliminar_seed_automatico(apps, schema_editor):
    """Elimina registros de ParametrosAnuales creados automáticamente."""
    try:
        ParametrosAnuales = apps.get_model('nomina', 'ParametrosAnuales')
        eliminados, _ = ParametrosAnuales.objects.all().delete()
        if eliminados:
            print(
                f'  Eliminados {eliminados} registro(s) de ParametrosAnuales '
                '(datos auto-generados). Los parámetros deben ser configurados '
                'por cada empresa en Configuración → Parámetros de Nómina.'
            )
    except Exception:
        pass


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0047_enriquecer_parametro_nomina'),
    ]

    operations = [
        migrations.RunPython(eliminar_seed_automatico, noop),
    ]
