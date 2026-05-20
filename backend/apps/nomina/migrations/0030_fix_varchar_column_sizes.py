"""
Migration 0030: Extend varchar column sizes in nomina_empleados to match the
current model's max_length definitions.

After the initial DB schema was created with shorter varchar limits, some model
fields were extended in max_length without the corresponding DB ALTER. The most
critical one blocking INSERTs is tipo_contrato (DB: 15 chars, model: 25 chars).
Values like 'termino_indefinido' (18), 'prestacion_servicios' (20),
'carrera_administrativa' (22) all exceed the old DB limit.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0029_fix_legacy_not_null_defaults'),
    ]

    operations = [
        # tipo_contrato: DB=15 → model=25
        migrations.RunSQL(
            sql="ALTER TABLE nomina_empleados ALTER COLUMN tipo_contrato TYPE character varying(25);",
            reverse_sql="ALTER TABLE nomina_empleados ALTER COLUMN tipo_contrato TYPE character varying(15);",
        ),
        # tipo_cuenta: DB=10 → model=20
        migrations.RunSQL(
            sql="ALTER TABLE nomina_empleados ALTER COLUMN tipo_cuenta TYPE character varying(20);",
            reverse_sql="ALTER TABLE nomina_empleados ALTER COLUMN tipo_cuenta TYPE character varying(10);",
        ),
    ]
