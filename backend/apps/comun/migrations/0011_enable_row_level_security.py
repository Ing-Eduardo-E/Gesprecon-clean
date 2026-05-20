"""
Migración: Habilitar Row Level Security (RLS) en PostgreSQL.

Crea un rol de aplicación no-superusuario (gesprecon_app) y habilita
políticas RLS en todas las tablas que tienen empresa_id para garantizar
aislamiento de datos a nivel de base de datos.

Complementa el filtrado por empresa en los ViewSets de Django con una
capa de seguridad directamente en PostgreSQL.
"""
from django.db import migrations


def enable_rls(apps, schema_editor):
    """Habilitar RLS en todas las tablas con empresa_id."""
    if schema_editor.connection.vendor != 'postgresql':
        return

    cursor = schema_editor.connection.cursor()

    # ──────────────────────────────────────────────
    # 1. Crear rol de aplicación (si no existe)
    # ──────────────────────────────────────────────
    cursor.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gesprecon_app') THEN
                CREATE ROLE gesprecon_app NOLOGIN;
            END IF;
        END $$;
    """)

    # 2. Otorgar permisos al rol de aplicación
    cursor.execute("GRANT USAGE ON SCHEMA public TO gesprecon_app;")
    cursor.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE "
        "ON ALL TABLES IN SCHEMA public TO gesprecon_app;"
    )
    cursor.execute(
        "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO gesprecon_app;"
    )
    # Permisos por defecto para tablas futuras
    cursor.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO gesprecon_app;"
    )
    cursor.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        "GRANT USAGE, SELECT ON SEQUENCES TO gesprecon_app;"
    )

    # 3. Permitir que el usuario de conexión asuma el rol
    cursor.execute("SELECT current_user;")
    db_user = cursor.fetchone()[0]
    cursor.execute(f'GRANT gesprecon_app TO "{db_user}";')

    # ──────────────────────────────────────────────
    # 4. Descubrir tablas con columna empresa_id
    # ──────────────────────────────────────────────
    cursor.execute("""
        SELECT table_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND column_name = 'empresa_id'
          AND table_name NOT IN ('comun_empresa')
        ORDER BY table_name;
    """)
    tables = [row[0] for row in cursor.fetchall()]

    # ──────────────────────────────────────────────
    # 5. Habilitar RLS + crear política en cada tabla
    # ──────────────────────────────────────────────
    for table in tables:
        # Habilitar RLS
        cursor.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY;')

        # Forzar RLS incluso para el dueño de la tabla
        cursor.execute(
            f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY;'
        )

        # Política de aislamiento por tenant
        # current_setting('app.current_tenant', true) retorna '' si no está seteado
        # En ese caso, NULLIF convierte '' a NULL, y la comparación falla → 0 filas
        policy_name = f"tenant_isolation_{table}"
        cursor.execute(f"""
            DO $$
            BEGIN
                -- Eliminar política existente si existe
                IF EXISTS (
                    SELECT 1 FROM pg_policies
                    WHERE tablename = '{table}'
                      AND policyname = '{policy_name}'
                ) THEN
                    DROP POLICY "{policy_name}" ON "{table}";
                END IF;
            END $$;
        """)

        cursor.execute(f"""
            CREATE POLICY "{policy_name}" ON "{table}"
                USING (
                    empresa_id = NULLIF(
                        current_setting('app.current_tenant', true), ''
                    )::integer
                )
                WITH CHECK (
                    empresa_id = NULLIF(
                        current_setting('app.current_tenant', true), ''
                    )::integer
                );
        """)

    print(f"  ✅ RLS habilitado en {len(tables)} tablas")


def disable_rls(apps, schema_editor):
    """Deshabilitar RLS en todas las tablas (reverse migration)."""
    if schema_editor.connection.vendor != 'postgresql':
        return

    cursor = schema_editor.connection.cursor()

    # Descubrir tablas con RLS habilitado
    cursor.execute("""
        SELECT tablename FROM pg_tables
        WHERE schemaname = 'public'
          AND tablename IN (
              SELECT table_name
              FROM information_schema.columns
              WHERE table_schema = 'public'
                AND column_name = 'empresa_id'
                AND table_name NOT IN ('comun_empresa')
          );
    """)
    tables = [row[0] for row in cursor.fetchall()]

    for table in tables:
        # Eliminar todas las políticas de la tabla
        cursor.execute(f"""
            DO $$
            DECLARE
                pol RECORD;
            BEGIN
                FOR pol IN
                    SELECT policyname FROM pg_policies
                    WHERE tablename = '{table}'
                LOOP
                    EXECUTE format('DROP POLICY IF EXISTS %I ON "{table}"', pol.policyname);
                END LOOP;
            END $$;
        """)
        # Deshabilitar RLS
        cursor.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY;')
        cursor.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY;')

    # Revocar el rol y eliminarlo
    cursor.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gesprecon_app') THEN
                REVOKE ALL ON ALL TABLES IN SCHEMA public FROM gesprecon_app;
                REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM gesprecon_app;
                REVOKE USAGE ON SCHEMA public FROM gesprecon_app;
                DROP ROLE gesprecon_app;
            END IF;
        END $$;
    """)

    print(f"  ❌ RLS deshabilitado en {len(tables)} tablas")


class Migration(migrations.Migration):

    dependencies = [
        ('comun', '0010_add_subtipo_entidad'),
    ]

    operations = [
        migrations.RunPython(enable_rls, disable_rls),
    ]
