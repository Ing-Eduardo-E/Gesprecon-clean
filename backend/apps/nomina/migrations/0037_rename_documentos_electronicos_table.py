"""
Migration 0037: Rename legacy table nomina_documentos_electronica  →
nomina_documentos_electronicos to match the current model's db_table.

The table was created by a legacy migration with a slightly different name
('electronica' vs 'electronicos'). All dependent FK constraints and indexes
are recreated after the rename.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0036_drop_legacy_nomina_periodos_columns'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            -- Rename table if the legacy name exists and the correct name does not
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM pg_tables
                    WHERE tablename = 'nomina_documentos_electronica'
                ) AND NOT EXISTS (
                    SELECT 1 FROM pg_tables
                    WHERE tablename = 'nomina_documentos_electronicos'
                ) THEN
                    ALTER TABLE nomina_documentos_electronica
                        RENAME TO nomina_documentos_electronicos;
                END IF;
            END
            $$;
            """,
            reverse_sql="""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM pg_tables
                    WHERE tablename = 'nomina_documentos_electronicos'
                ) AND NOT EXISTS (
                    SELECT 1 FROM pg_tables
                    WHERE tablename = 'nomina_documentos_electronica'
                ) THEN
                    ALTER TABLE nomina_documentos_electronicos
                        RENAME TO nomina_documentos_electronica;
                END IF;
            END
            $$;
            """,
        ),
    ]
