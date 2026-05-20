"""
Migration 0036: Drop legacy NOT NULL columns from nomina_periodos that are
not mapped in the current PeriodoNomina Django model.

Background:
  The table was originally created by a legacy (non-Django) schema and then
  adopted with fake-applied migrations. Migration 0035 preserved older
  columns to avoid data loss. Since 0 records exist and those columns are
  no longer in the model, they now cause IntegrityError (NOT NULL violation)
  on every INSERT.

Columns being removed:
  - nombre       (varchar NOT NULL) – replaced by `codigo`
  - tipo_nomina  (varchar NOT NULL) – replaced by `tipo_periodo`
  - periodicidad (varchar NOT NULL) – subsumed by  `tipo_periodo`
  - total_neto   (numeric NOT NULL) – replaced by `total_neto_pagar` (with DEFAULT 0)
  - quincena     (integer  NULL)    – not in model, orphaned
  - cune         (varchar  NULL)    – not in model, orphaned
  - numero_documento_dian (varchar NULL) – not in model, orphaned
  - observaciones (text    NULL)    – not in model (model has `notas`)
  - aprobado_by_id (bigint NULL)    – not in model
  - created_by_id  (bigint NULL)    – not in model
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0035_fix_nomina_periodos_columns'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            -- Drop NOT NULL legacy columns that are not in the Django model
            -- and that prevent INSERT statements from succeeding.

            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS nombre;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS tipo_nomina;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS periodicidad;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS total_neto;

            -- Drop optional legacy columns also absent from the model
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS quincena;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS cune;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS numero_documento_dian;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS observaciones;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS aprobado_by_id;
            ALTER TABLE nomina_periodos DROP COLUMN IF EXISTS created_by_id;
            """,
            reverse_sql="""
            -- NOTE: reverse migration re-adds columns as nullable so existing
            -- data is not lost if this migration is rolled back.
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS nombre varchar(200);
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS tipo_nomina varchar(50);
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS periodicidad varchar(50);
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS total_neto numeric(18,2);
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS quincena integer;
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS cune varchar(96);
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS numero_documento_dian varchar(50);
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS observaciones text;
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS aprobado_by_id bigint;
            ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS created_by_id bigint;
            """,
        ),
    ]
