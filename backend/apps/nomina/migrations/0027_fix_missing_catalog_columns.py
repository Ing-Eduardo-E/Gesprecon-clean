# Migración correctiva: agrega columnas faltantes a tablas de catálogos de nómina
# Las migraciones 0001-0005 no se aplicaron correctamente a la BD, por lo que
# las columnas extendidas (codigo_pila, nit, nombre_corto, etc.) están ausentes.
#
# Usa ADD COLUMN IF NOT EXISTS para ser idempotente:
# - En BD de producción donde faltan las columnas → las agrega.
# - En BD de test creada desde cero donde 0003 ya las creó → no falla.

from django.db import migrations


_SQL_UP = """
-- EPS  (db_table = 'nomina_eps')
ALTER TABLE nomina_eps ADD COLUMN IF NOT EXISTS codigo_pila VARCHAR(20) NULL;
ALTER TABLE nomina_eps ADD COLUMN IF NOT EXISTS nit VARCHAR(15) NULL;
ALTER TABLE nomina_eps ADD COLUMN IF NOT EXISTS nombre_corto VARCHAR(60) NULL;
ALTER TABLE nomina_eps ADD COLUMN IF NOT EXISTS tipo_regimen VARCHAR(15) NOT NULL DEFAULT 'CONTRIBUTIVO';
ALTER TABLE nomina_eps ADD COLUMN IF NOT EXISTS departamentos_cobertura JSONB NOT NULL DEFAULT '[]';
CREATE INDEX IF NOT EXISTS nomina_eps_cpila_idx ON nomina_eps (codigo_pila);

-- FondoPension  (db_table = 'nomina_fondos_pension')
ALTER TABLE nomina_fondos_pension ADD COLUMN IF NOT EXISTS codigo_pila VARCHAR(20) NULL;
ALTER TABLE nomina_fondos_pension ADD COLUMN IF NOT EXISTS nit VARCHAR(15) NULL;
ALTER TABLE nomina_fondos_pension ADD COLUMN IF NOT EXISTS nombre_corto VARCHAR(60) NULL;
ALTER TABLE nomina_fondos_pension ADD COLUMN IF NOT EXISTS tipo VARCHAR(10) NOT NULL DEFAULT 'PRIVADO';
CREATE INDEX IF NOT EXISTS nomina_fondos_pension_cpila_idx ON nomina_fondos_pension (codigo_pila);

-- FondoCesantias  (db_table = 'nomina_fondos_cesantias')
ALTER TABLE nomina_fondos_cesantias ADD COLUMN IF NOT EXISTS codigo_pila VARCHAR(20) NULL;
ALTER TABLE nomina_fondos_cesantias ADD COLUMN IF NOT EXISTS nit VARCHAR(15) NULL;
ALTER TABLE nomina_fondos_cesantias ADD COLUMN IF NOT EXISTS nombre_corto VARCHAR(60) NULL;
ALTER TABLE nomina_fondos_cesantias ADD COLUMN IF NOT EXISTS es_fna BOOLEAN NOT NULL DEFAULT FALSE;
CREATE INDEX IF NOT EXISTS nomina_fondos_cesantias_cpila_idx ON nomina_fondos_cesantias (codigo_pila);

-- CajaCompensacion  (db_table = 'nomina_cajas_compensacion')
ALTER TABLE nomina_cajas_compensacion ADD COLUMN IF NOT EXISTS codigo_pila VARCHAR(20) NULL;
ALTER TABLE nomina_cajas_compensacion ADD COLUMN IF NOT EXISTS nit VARCHAR(15) NULL;
ALTER TABLE nomina_cajas_compensacion ADD COLUMN IF NOT EXISTS nombre_corto VARCHAR(60) NULL;
ALTER TABLE nomina_cajas_compensacion ADD COLUMN IF NOT EXISTS departamento VARCHAR(60) NULL;
ALTER TABLE nomina_cajas_compensacion ADD COLUMN IF NOT EXISTS codigo_departamento VARCHAR(5) NULL;
CREATE INDEX IF NOT EXISTS nomina_cajas_comp_cpila_idx ON nomina_cajas_compensacion (codigo_pila);
CREATE INDEX IF NOT EXISTS nomina_cajas_comp_cdep_idx ON nomina_cajas_compensacion (codigo_departamento);

-- ARL  (db_table = 'nomina_arl')
ALTER TABLE nomina_arl ADD COLUMN IF NOT EXISTS codigo_pila VARCHAR(20) NULL;
ALTER TABLE nomina_arl ADD COLUMN IF NOT EXISTS nit VARCHAR(15) NULL;
ALTER TABLE nomina_arl ADD COLUMN IF NOT EXISTS nombre_corto VARCHAR(60) NULL;
ALTER TABLE nomina_arl ADD COLUMN IF NOT EXISTS tipo VARCHAR(10) NOT NULL DEFAULT 'PRIVADA';
CREATE INDEX IF NOT EXISTS nomina_arl_cpila_idx ON nomina_arl (codigo_pila);

-- Banco  (db_table = 'nomina_bancos')
ALTER TABLE nomina_bancos ADD COLUMN IF NOT EXISTS codigo_pila VARCHAR(20) NULL;
ALTER TABLE nomina_bancos ADD COLUMN IF NOT EXISTS nit VARCHAR(15) NULL;
ALTER TABLE nomina_bancos ADD COLUMN IF NOT EXISTS nombre_corto VARCHAR(60) NULL;
CREATE INDEX IF NOT EXISTS nomina_bancos_cpila_idx ON nomina_bancos (codigo_pila);
"""

_SQL_DOWN = """
DROP INDEX IF EXISTS nomina_eps_cpila_idx;
DROP INDEX IF EXISTS nomina_fondos_pension_cpila_idx;
DROP INDEX IF EXISTS nomina_fondos_cesantias_cpila_idx;
DROP INDEX IF EXISTS nomina_cajas_comp_cpila_idx;
DROP INDEX IF EXISTS nomina_cajas_comp_cdep_idx;
DROP INDEX IF EXISTS nomina_arl_cpila_idx;
DROP INDEX IF EXISTS nomina_bancos_cpila_idx;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0026_add_cdp_detalle_rp_detalle_ajuste_pila'),
    ]

    operations = [
        migrations.RunSQL(sql=_SQL_UP, reverse_sql=_SQL_DOWN),
    ]
