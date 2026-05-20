from django.db import migrations


class Migration(migrations.Migration):
    """
    Instala la extensión unaccent de PostgreSQL necesaria para búsquedas
    sin distinción de acentos en beneficiarios.
    """

    dependencies = [
        ('comun', '0006_eice_centro_costos_prorrateo'),
    ]

    operations = [
        migrations.RunSQL(
            sql="CREATE EXTENSION IF NOT EXISTS unaccent;",
            reverse_sql="DROP EXTENSION IF EXISTS unaccent;",
        ),
    ]
