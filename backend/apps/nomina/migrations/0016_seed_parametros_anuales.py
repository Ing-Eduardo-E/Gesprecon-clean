"""
Migración neutralizada: El auto-seed de ParametrosAnuales fue eliminado.

Los parámetros legales de nómina son responsabilidad de cada empresa y deben
ser ingresados por el Administrador General al iniciar cada vigencia, desde
Configuración → Parámetros de Nómina.

No se crean registros automáticamente. Ver modelo ParametroNomina.
"""
from django.db import migrations


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0015_seed_conceptos_nomina'),
    ]

    operations = [
        migrations.RunPython(noop, noop),
    ]
