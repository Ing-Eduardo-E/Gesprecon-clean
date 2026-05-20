"""
Migración de datos: Carga conceptos predefinidos de nómina colombiana.
Pobla: ConceptoNomina (~60 conceptos estándar Colombia).
"""
from django.db import migrations


def seed_conceptos_nomina(apps, schema_editor):
    # ConceptoNomina model was removed in migration 0059; seed is a no-op.
    pass


def reverse_conceptos(apps, schema_editor):
    """Eliminar conceptos de nómina (rollback)."""
    ConceptoNomina = apps.get_model('nomina', 'ConceptoNomina')
    ConceptoNomina.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0014_seed_entidades_seguridad_social'),
    ]

    operations = [
        migrations.RunPython(
            seed_conceptos_nomina,
            reverse_conceptos,
        ),
    ]
