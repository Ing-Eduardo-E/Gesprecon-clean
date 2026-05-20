# Migration 0033: Create nomina_empleados_documentos table
#
# The model EmpleadoDocumento expects table 'nomina_empleados_documentos'
# but the DB has 'nomina_documentos_empleado' (old schema, empty, different columns)
# Create the correct table with the current model schema.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0032_fix_historico_fecha_y_parametros_anuales'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                CREATE TABLE IF NOT EXISTS nomina_empleados_documentos (
                    id          BIGSERIAL PRIMARY KEY,
                    empleado_id BIGINT NOT NULL
                                REFERENCES nomina_empleados(id) ON DELETE CASCADE,
                    tipo        VARCHAR(20) NOT NULL,
                    nombre      VARCHAR(255) NOT NULL,
                    descripcion TEXT,
                    url         TEXT NOT NULL DEFAULT '',
                    file_key    TEXT,
                    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                CREATE INDEX IF NOT EXISTS nomina_empleados_docs_empleado_idx
                    ON nomina_empleados_documentos (empleado_id);
            """,
            reverse_sql="DROP TABLE IF EXISTS nomina_empleados_documentos;",
        ),
    ]
