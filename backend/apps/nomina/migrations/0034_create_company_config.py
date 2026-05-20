"""
Migration 0034: Create nomina_company_config table.

The Django migrations 0001-0033 were applied via --fake-initial on an existing
database that had the old schema (nomina_configuracion_empresa without empresa_id).
As a result, the nomina_company_config table (new schema with empresa_id as PK)
was never physically created.

This migration creates the table IF NOT EXISTS following the idempotent SQL pattern
used throughout this project's migrations.
"""
from django.db import migrations


_SQL_UP = """
CREATE TABLE IF NOT EXISTS nomina_company_config (
    empresa_id      bigint       PRIMARY KEY REFERENCES empresas(id) ON DELETE CASCADE,
    razon_social    varchar(255) NOT NULL,
    nit             varchar(20)  NOT NULL,
    digito_verificacion varchar(1) NOT NULL,
    tipo_persona    varchar(10)  NOT NULL DEFAULT 'juridica',
    direccion       text,
    municipio       varchar(100),
    departamento    varchar(100),
    telefono        varchar(20),
    email           varchar(320),
    representante_legal          varchar(255),
    representante_legal_documento varchar(20),
    clase_riesgo_arl varchar(5)  NOT NULL DEFAULT 'I',
    arl_id          bigint       REFERENCES nomina_arl(id) ON DELETE SET NULL,
    periodicidad_pago varchar(15) NOT NULL DEFAULT 'mensual',
    metodo_pago     varchar(15)  NOT NULL DEFAULT 'transferencia',
    fecha_inicio_calculo date,
    nomina_electronica_activa boolean NOT NULL DEFAULT false,
    logo_url        text,
    logo_file_key   text,
    created_at      timestamptz  NOT NULL DEFAULT NOW(),
    updated_at      timestamptz  NOT NULL DEFAULT NOW()
);

-- Unique constraint on nit (new config may initially share nit with old table)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'nomina_company_config_nit_key'
          AND conrelid = 'nomina_company_config'::regclass
    ) THEN
        ALTER TABLE nomina_company_config ADD CONSTRAINT nomina_company_config_nit_key UNIQUE (nit);
    END IF;
END $$;
"""

_SQL_DOWN = """
DROP TABLE IF EXISTS nomina_company_config;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0033_create_empleados_documentos'),
    ]

    operations = [
        migrations.RunSQL(sql=_SQL_UP, reverse_sql=_SQL_DOWN),
    ]
