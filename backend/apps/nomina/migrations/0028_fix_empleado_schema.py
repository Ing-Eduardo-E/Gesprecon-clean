"""
Migration 0028: Fix nomina_empleados table schema mismatch.

The nomina_empleados table was created with an old schema (personal data fields
embedded, different column names) before migrations 0001-0005 were applied.
Django's migration state (from 0001_initial.py) already knows the final schema,
but the actual DB doesn't have those columns/renames.

This migration uses RunSQL to sync the DB to match what Django's state expects.

DB fixes:
- Rename: codigo_empleado → codigo
- Rename: auxilio_transporte → subsidio_transporte
- Rename: clase_riesgo → clase_riesgo_arl
- Add: empresa_id FK (nullable — existing rows have no empresa link)
- Add: beneficiario_id FK, UNIQUE (nullable — existing rows have no beneficiario)
- Add: auxilio_conectividad (BooleanField, default=False)
- Add: es_salario_integral (BooleanField, default=False)
- Add: alto_riesgo_pension (BooleanField, default=False)
- Add: tiene_horas_extras (BooleanField, default=True)
- Add: notas (TextField, nullable)

All RENAME operations are conditional (no-op when the target column name already
exists, which is the case in a fresh test DB created via Django migrations).
"""
from django.db import migrations

_SQL_UP = """
-- Renombrar codigo_empleado → codigo (solo si aún tiene el nombre viejo)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'codigo_empleado'
    ) THEN
        ALTER TABLE nomina_empleados RENAME COLUMN codigo_empleado TO codigo;
    END IF;
END $$;

-- Renombrar auxilio_transporte → subsidio_transporte
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'auxilio_transporte'
    ) THEN
        ALTER TABLE nomina_empleados RENAME COLUMN auxilio_transporte TO subsidio_transporte;
    END IF;
END $$;

-- Renombrar clase_riesgo → clase_riesgo_arl
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'clase_riesgo'
    ) THEN
        ALTER TABLE nomina_empleados RENAME COLUMN clase_riesgo TO clase_riesgo_arl;
    END IF;
END $$;

-- Agregar empresa_id FK (nullable)
ALTER TABLE nomina_empleados
    ADD COLUMN IF NOT EXISTS empresa_id bigint
    REFERENCES empresas(id) ON DELETE CASCADE;

-- Agregar beneficiario_id FK, UNIQUE (nullable)
ALTER TABLE nomina_empleados
    ADD COLUMN IF NOT EXISTS beneficiario_id bigint
    REFERENCES beneficiarios_beneficiario(id) ON DELETE CASCADE;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'nomina_empleados_beneficiario_id_key'
          AND conrelid = 'nomina_empleados'::regclass
    ) THEN
        ALTER TABLE nomina_empleados
        ADD CONSTRAINT nomina_empleados_beneficiario_id_key
        UNIQUE (beneficiario_id);
    END IF;
END $$;

-- Campos booleanos
ALTER TABLE nomina_empleados ADD COLUMN IF NOT EXISTS auxilio_conectividad boolean NOT NULL DEFAULT false;
ALTER TABLE nomina_empleados ADD COLUMN IF NOT EXISTS es_salario_integral boolean NOT NULL DEFAULT false;
ALTER TABLE nomina_empleados ADD COLUMN IF NOT EXISTS alto_riesgo_pension boolean NOT NULL DEFAULT false;
ALTER TABLE nomina_empleados ADD COLUMN IF NOT EXISTS tiene_horas_extras boolean NOT NULL DEFAULT true;

-- Campo texto
ALTER TABLE nomina_empleados ADD COLUMN IF NOT EXISTS notas text;
"""

_SQL_DOWN = """
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'codigo'
    ) THEN
        ALTER TABLE nomina_empleados RENAME COLUMN codigo TO codigo_empleado;
    END IF;
END $$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'subsidio_transporte'
    ) THEN
        ALTER TABLE nomina_empleados RENAME COLUMN subsidio_transporte TO auxilio_transporte;
    END IF;
END $$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_empleados' AND column_name = 'clase_riesgo_arl'
    ) THEN
        ALTER TABLE nomina_empleados RENAME COLUMN clase_riesgo_arl TO clase_riesgo;
    END IF;
END $$;

ALTER TABLE nomina_empleados DROP CONSTRAINT IF EXISTS nomina_empleados_beneficiario_id_key;
ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS beneficiario_id;
ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS empresa_id;
ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS auxilio_conectividad;
ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS es_salario_integral;
ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS alto_riesgo_pension;
ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS tiene_horas_extras;
ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS notas;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0027_fix_missing_catalog_columns'),
        ('comun', '0010_add_subtipo_entidad'),
        ('beneficiarios', '0008_alter_beneficiario_tipo_beneficiario'),
    ]

    operations = [
        migrations.RunSQL(sql=_SQL_UP, reverse_sql=_SQL_DOWN),
    ]

