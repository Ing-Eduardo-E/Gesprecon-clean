"""
Migration 0035: Fix nomina_periodos table missing columns.

The table was created by a legacy schema (fake-applied migrations) so many
columns required by the current PeriodoNomina model are absent.

Strategy: idempotent ALTER TABLE … ADD COLUMN IF NOT EXISTS for every
missing column plus the required unique constraint and indexes.

Old schema columns (preserved, not dropped):
  id, codigo, nombre, tipo_nomina, periodicidad, anio, mes, quincena,
  fecha_inicio, fecha_fin, fecha_pago, estado, fecha_calculo,
  fecha_aprobacion, fecha_cierre, total_devengados, total_deducciones,
  total_neto, total_empleados, cune, numero_documento_dian

FK table names (from model db_table definitions):
  RegistroPresupuestal        → presupuestal_rp
  ObligacionPresupuestal      → presupuestal_obligacion_presupuestal
  PagoPresupuestal            → presupuestal_pago_presupuestal
"""
from django.db import migrations

_SQL_UP = """
-- ================================================================
-- 1. empresa_id  (required FK for multi-tenant filtering)
-- ================================================================
ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS empresa_id bigint;

-- Assign all existing rows to the first empresa in the table
UPDATE nomina_periodos
SET empresa_id = (SELECT MIN(id) FROM empresas)
WHERE empresa_id IS NULL;

ALTER TABLE nomina_periodos ALTER COLUMN empresa_id SET NOT NULL;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'nomina_periodos_empresa_id_fk'
          AND conrelid = 'nomina_periodos'::regclass
    ) THEN
        ALTER TABLE nomina_periodos
            ADD CONSTRAINT nomina_periodos_empresa_id_fk
            FOREIGN KEY (empresa_id) REFERENCES empresas(id)
            ON DELETE CASCADE;
    END IF;
END $$;

-- ================================================================
-- 2. tipo_periodo  (mapped from legacy tipo_nomina column)
-- ================================================================
ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS tipo_periodo varchar(25);

-- Only map from tipo_nomina if the legacy column exists (fresh DBs won't have it)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_periodos' AND column_name = 'tipo_nomina'
    ) THEN
        UPDATE nomina_periodos
        SET tipo_periodo = CASE
            WHEN tipo_nomina ILIKE 'mensual'              THEN 'mensual'
            WHEN tipo_nomina ILIKE 'primera%quincena'
              OR tipo_nomina ILIKE '1ra%quincena'
              OR tipo_nomina ILIKE 'primera_quincena'     THEN 'primera_quincena'
            WHEN tipo_nomina ILIKE 'segunda%quincena'
              OR tipo_nomina ILIKE '2da%quincena'
              OR tipo_nomina ILIKE 'segunda_quincena'     THEN 'segunda_quincena'
            WHEN tipo_nomina ILIKE 'prima%servicio%'      THEN 'prima_servicios'
            WHEN tipo_nomina ILIKE 'prima%navidad'        THEN 'prima_navidad'
            WHEN tipo_nomina ILIKE 'interes%cesantia%'    THEN 'intereses_cesantias'
            WHEN tipo_nomina ILIKE 'cesantia%'            THEN 'cesantias'
            WHEN tipo_nomina ILIKE 'liquidacion'          THEN 'liquidacion'
            WHEN tipo_nomina ILIKE 'vacacion%'            THEN 'vacaciones'
            ELSE LOWER(REPLACE(COALESCE(tipo_nomina, 'mensual'), ' ', '_'))
        END
        WHERE tipo_periodo IS NULL;
    END IF;
END $$;

-- Fallback for any NULL remaining
UPDATE nomina_periodos SET tipo_periodo = 'mensual' WHERE tipo_periodo IS NULL;

ALTER TABLE nomina_periodos ALTER COLUMN tipo_periodo SET NOT NULL;

-- ================================================================
-- 3. total_neto_pagar  (mapped from legacy total_neto column)
-- ================================================================
ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS total_neto_pagar numeric(18, 2) NOT NULL DEFAULT 0;

-- Only map from total_neto if the legacy column exists
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'nomina_periodos' AND column_name = 'total_neto'
    ) THEN
        UPDATE nomina_periodos
        SET total_neto_pagar = COALESCE(total_neto, 0)
        WHERE total_neto_pagar = 0 AND total_neto IS NOT NULL AND total_neto != 0;
    END IF;
END $$;

-- ================================================================
-- 4. Remaining model columns (all nullable or have defaults)
-- ================================================================
ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS dias_laborados    integer NOT NULL DEFAULT 30;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS dias_habiles      integer;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS total_aportes_patronales numeric(18, 2) NOT NULL DEFAULT 0;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS total_provisiones numeric(18, 2) NOT NULL DEFAULT 0;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS fecha_pago_real   timestamptz;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS fecha_op          date;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS fecha_pp          date;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS fecha_expedicion_documentos date;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS numero_rp_nomina  varchar(30);

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS numero_op_nomina  varchar(30);

-- ================================================================
-- 5. FK columns to presupuestal documents (all nullable SET NULL)
-- ================================================================
ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS rp_global_id bigint;
ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS op_nomina_id bigint;
ALTER TABLE nomina_periodos ADD COLUMN IF NOT EXISTS pp_nomina_id bigint;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'nomina_periodos_rp_global_id_fk'
          AND conrelid = 'nomina_periodos'::regclass
    ) THEN
        IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'presupuestal_rp') THEN
            ALTER TABLE nomina_periodos
                ADD CONSTRAINT nomina_periodos_rp_global_id_fk
                FOREIGN KEY (rp_global_id) REFERENCES presupuestal_rp(id)
                ON DELETE SET NULL;
        END IF;
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'nomina_periodos_op_nomina_id_fk'
          AND conrelid = 'nomina_periodos'::regclass
    ) THEN
        IF EXISTS (SELECT 1 FROM information_schema.tables
                   WHERE table_name = 'presupuestal_obligacion_presupuestal') THEN
            ALTER TABLE nomina_periodos
                ADD CONSTRAINT nomina_periodos_op_nomina_id_fk
                FOREIGN KEY (op_nomina_id)
                REFERENCES presupuestal_obligacion_presupuestal(id)
                ON DELETE SET NULL;
        END IF;
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'nomina_periodos_pp_nomina_id_fk'
          AND conrelid = 'nomina_periodos'::regclass
    ) THEN
        IF EXISTS (SELECT 1 FROM information_schema.tables
                   WHERE table_name = 'presupuestal_pago_presupuestal') THEN
            ALTER TABLE nomina_periodos
                ADD CONSTRAINT nomina_periodos_pp_nomina_id_fk
                FOREIGN KEY (pp_nomina_id)
                REFERENCES presupuestal_pago_presupuestal(id)
                ON DELETE SET NULL;
        END IF;
    END IF;
END $$;

-- ================================================================
-- 6. Audit fields
-- ================================================================
ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS notas       text;

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS created_at  timestamptz NOT NULL DEFAULT NOW();

ALTER TABLE nomina_periodos
    ADD COLUMN IF NOT EXISTS updated_at  timestamptz NOT NULL DEFAULT NOW();

-- ================================================================
-- 7. Unique constraint + indexes
-- ================================================================
DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'nomina_periodos_empresa_id_codigo_key'
          AND conrelid = 'nomina_periodos'::regclass
    ) THEN
        ALTER TABLE nomina_periodos
            ADD CONSTRAINT nomina_periodos_empresa_id_codigo_key
            UNIQUE (empresa_id, codigo);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS nomina_periodos_empresa_anio_mes_idx
    ON nomina_periodos (empresa_id, anio, mes);

CREATE INDEX IF NOT EXISTS nomina_periodos_empresa_estado_idx
    ON nomina_periodos (empresa_id, estado);
"""

_SQL_DOWN = """
-- No destructive rollback; just note the migration was reversed
-- (columns are left in place to avoid data loss)
SELECT 1;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0034_create_company_config'),
    ]

    operations = [
        migrations.RunSQL(sql=_SQL_UP, reverse_sql=_SQL_DOWN),
    ]
