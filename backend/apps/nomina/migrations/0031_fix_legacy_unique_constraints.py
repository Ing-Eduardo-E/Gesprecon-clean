"""
Migration 0031: Fix legacy UNIQUE constraints in nomina_empleados.

Problems:
1. nomina_empleados_numero_documento_key → UNIQUE (numero_documento) with DEFAULT ''
   When inserting new employees, all get numero_documento='' which violates the unique
   constraint. Fix: drop the constraint and make the column nullable (NULL is excluded
   from UNIQUE in PostgreSQL).

2. nomina_empleados_codigo_empleado_key → UNIQUE (codigo) — this was the old global unique
   on the codigo_empleado column (now renamed to codigo). The current model defines
   unique_together = [['empresa', 'codigo']], which means unique PER empresa, not globally.
   Fix: drop the global unique and add the composite (empresa_id, codigo) unique index.

All operations are conditional so they are safe on a fresh test DB.
"""
from django.db import migrations

_SQL_UP = """
-- 1 & 2: Drop legacy UNIQUE on numero_documento and make it nullable
--         (only if the column exists − it's a legacy column absent in fresh DBs)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'numero_documento'
    ) THEN
        ALTER TABLE nomina_empleados
            DROP CONSTRAINT IF EXISTS nomina_empleados_numero_documento_key;

        ALTER TABLE nomina_empleados
            ALTER COLUMN numero_documento DROP DEFAULT;

        ALTER TABLE nomina_empleados
            ALTER COLUMN numero_documento DROP NOT NULL;
    END IF;
END $$;

-- 3. Drop old global UNIQUE on codigo (safe: IF EXISTS is already there)
ALTER TABLE nomina_empleados
    DROP CONSTRAINT IF EXISTS nomina_empleados_codigo_empleado_key;

-- 4. Add correct composite unique_together (empresa_id, codigo)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE tablename = 'nomina_empleados'
          AND indexname = 'nomina_empleados_empresa_id_codigo_idx'
    ) THEN
        CREATE UNIQUE INDEX nomina_empleados_empresa_id_codigo_idx
        ON nomina_empleados (empresa_id, codigo);
    END IF;
END $$;
"""

_SQL_DOWN = """
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'numero_documento'
    ) THEN
        ALTER TABLE nomina_empleados
            ALTER COLUMN numero_documento SET NOT NULL;
        ALTER TABLE nomina_empleados
            ALTER COLUMN numero_documento SET DEFAULT '';
        ALTER TABLE nomina_empleados
            ADD CONSTRAINT nomina_empleados_numero_documento_key UNIQUE (numero_documento);
    END IF;
END $$;

ALTER TABLE nomina_empleados
    ADD CONSTRAINT nomina_empleados_codigo_empleado_key UNIQUE (codigo);

DROP INDEX IF EXISTS nomina_empleados_empresa_id_codigo_idx;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0030_fix_varchar_column_sizes'),
    ]

    operations = [
        migrations.RunSQL(sql=_SQL_UP, reverse_sql=_SQL_DOWN),
    ]
