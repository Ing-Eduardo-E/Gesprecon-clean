"""
Migration 0029: Set default values on legacy NOT-NULL columns in nomina_empleados.

After migration 0028, the table still has columns from the OLD schema that
are NOT NULL without a DB default. When Django INSERTs a new Empleado row, it
only includes the columns defined in the current model, causing PostgreSQL to
raise a NOT NULL violation on these legacy columns.

Fix: Add DB-level DEFAULT values to each legacy column so new INSERTs work,
while keeping existing data intact.

All operations are conditional (IF column EXISTS) so they are safe to run
on a fresh test DB where these legacy columns were never created.
"""
from django.db import migrations

_SQL_UP = """
DO $$
DECLARE
    cols TEXT[] := ARRAY[
        'aplica_retencion', 'colombiano_exterior',
        'exento_aporte_salud', 'exento_aporte_pension',
        'subsidio_alimentacion'
    ];
    col TEXT;
BEGIN
    FOREACH col IN ARRAY cols LOOP
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'nomina_empleados' AND column_name = col
        ) THEN
            EXECUTE format(
                'ALTER TABLE nomina_empleados ALTER COLUMN %I SET DEFAULT false', col
            );
        END IF;
    END LOOP;
END $$;

-- subsidio_transporte exists in fresh DB (from migration 0001) but legacy DB had it too
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'subsidio_transporte'
    ) THEN
        ALTER TABLE nomina_empleados ALTER COLUMN subsidio_transporte SET DEFAULT false;
    END IF;
END $$;

DO $$
DECLARE
    cols TEXT[] := ARRAY[
        'numero_documento', 'tipo_documento', 'primer_nombre',
        'primer_apellido', 'tipo_trabajador', 'subtipo_cotizante', 'tipo_pensionado'
    ];
    col TEXT;
BEGIN
    FOREACH col IN ARRAY cols LOOP
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'nomina_empleados' AND column_name = col
        ) THEN
            EXECUTE format(
                'ALTER TABLE nomina_empleados ALTER COLUMN %I SET DEFAULT ''''', col
            );
        END IF;
    END LOOP;
END $$;

DO $$
DECLARE
    cols TEXT[] := ARRAY[
        'procedimiento_retencion', 'dias_vacaciones_pendientes', 'dias_vacaciones_disfrutados'
    ];
    col TEXT;
BEGIN
    FOREACH col IN ARRAY cols LOOP
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'nomina_empleados' AND column_name = col
        ) THEN
            EXECUTE format(
                'ALTER TABLE nomina_empleados ALTER COLUMN %I SET DEFAULT 0', col
            );
        END IF;
    END LOOP;
END $$;
"""

_SQL_DOWN = """
DO $$
DECLARE
    cols TEXT[] := ARRAY[
        'aplica_retencion', 'colombiano_exterior', 'exento_aporte_salud',
        'exento_aporte_pension', 'subsidio_alimentacion', 'subsidio_transporte'
    ];
    col TEXT;
BEGIN
    FOREACH col IN ARRAY cols LOOP
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'nomina_empleados' AND column_name = col
        ) THEN
            EXECUTE format(
                'ALTER TABLE nomina_empleados ALTER COLUMN %I DROP DEFAULT', col
            );
        END IF;
    END LOOP;
END $$;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0028_fix_empleado_schema'),
    ]

    operations = [
        migrations.RunSQL(sql=_SQL_UP, reverse_sql=_SQL_DOWN),
    ]
