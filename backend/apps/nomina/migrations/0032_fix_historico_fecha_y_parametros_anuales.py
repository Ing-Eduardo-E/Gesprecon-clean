# Migration 0032: Fix schema gaps between DB and Django models
#
# Fixes:
# 1. nomina_historico_salarios: rename fecha_efectiva → fecha_cambio
# 2. nomina_historico_cargos: rename fecha_efectiva → fecha_cambio
# 3. nomina_historico_centros_costo: rename fecha_efectiva → fecha_cambio
# 4. nomina_historico_centros_costo: rename table → nomina_historico_centros_costos
# 5. nomina_parametros_anuales: add auxilio_conectividad_digital column

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0031_fix_legacy_unique_constraints'),
    ]

    operations = [
        # Fix 1: nomina_historico_salarios.fecha_efectiva → fecha_cambio
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'nomina_historico_salarios'
                          AND column_name = 'fecha_efectiva'
                    ) THEN
                        ALTER TABLE nomina_historico_salarios
                            RENAME COLUMN fecha_efectiva TO fecha_cambio;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'nomina_historico_salarios'
                          AND column_name = 'fecha_cambio'
                    ) THEN
                        ALTER TABLE nomina_historico_salarios
                            RENAME COLUMN fecha_cambio TO fecha_efectiva;
                    END IF;
                END $$;
            """,
        ),

        # Fix 2: nomina_historico_cargos.fecha_efectiva → fecha_cambio
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'nomina_historico_cargos'
                          AND column_name = 'fecha_efectiva'
                    ) THEN
                        ALTER TABLE nomina_historico_cargos
                            RENAME COLUMN fecha_efectiva TO fecha_cambio;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'nomina_historico_cargos'
                          AND column_name = 'fecha_cambio'
                    ) THEN
                        ALTER TABLE nomina_historico_cargos
                            RENAME COLUMN fecha_cambio TO fecha_efectiva;
                    END IF;
                END $$;
            """,
        ),

        # Fix 3: nomina_historico_centros_costo.fecha_efectiva → fecha_cambio
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_name = 'nomina_historico_centros_costo'
                    ) AND EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'nomina_historico_centros_costo'
                          AND column_name = 'fecha_efectiva'
                    ) THEN
                        ALTER TABLE nomina_historico_centros_costo
                            RENAME COLUMN fecha_efectiva TO fecha_cambio;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_name = 'nomina_historico_centros_costo'
                    ) AND EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'nomina_historico_centros_costo'
                          AND column_name = 'fecha_cambio'
                    ) THEN
                        ALTER TABLE nomina_historico_centros_costo
                            RENAME COLUMN fecha_cambio TO fecha_efectiva;
                    END IF;
                END $$;
            """,
        ),

        # Fix 4: rename table nomina_historico_centros_costo → nomina_historico_centros_costos
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_name = 'nomina_historico_centros_costo'
                    ) AND NOT EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_name = 'nomina_historico_centros_costos'
                    ) THEN
                        ALTER TABLE nomina_historico_centros_costo
                            RENAME TO nomina_historico_centros_costos;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_name = 'nomina_historico_centros_costos'
                    ) AND NOT EXISTS (
                        SELECT 1 FROM information_schema.tables
                        WHERE table_name = 'nomina_historico_centros_costo'
                    ) THEN
                        ALTER TABLE nomina_historico_centros_costos
                            RENAME TO nomina_historico_centros_costo;
                    END IF;
                END $$;
            """,
        ),

        # Fix 5: nomina_parametros_anuales - agregar auxilio_conectividad_digital
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'nomina_parametros_anuales'
                          AND column_name = 'auxilio_conectividad_digital'
                    ) THEN
                        ALTER TABLE nomina_parametros_anuales
                            ADD COLUMN auxilio_conectividad_digital
                            NUMERIC(15, 2) NOT NULL DEFAULT 0;
                    END IF;
                END $$;
            """,
            reverse_sql="""
                ALTER TABLE nomina_parametros_anuales
                    DROP COLUMN IF EXISTS auxilio_conectividad_digital;
            """,
        ),
    ]
