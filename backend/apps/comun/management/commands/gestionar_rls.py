"""
Management command para gestionar Row Level Security (RLS) en PostgreSQL.

Uso:
    python manage.py gestionar_rls              # Mostrar estado actual
    python manage.py gestionar_rls --sync       # Sincronizar: habilitar RLS en tablas nuevas
    python manage.py gestionar_rls --disable    # Deshabilitar RLS en todas las tablas
    python manage.py gestionar_rls --verify     # Verificar que RLS funciona correctamente
"""
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Gestionar Row Level Security (RLS) en PostgreSQL'

    def add_arguments(self, parser):
        parser.add_argument(
            '--sync',
            action='store_true',
            help='Sincronizar: habilitar RLS en tablas nuevas que tengan empresa_id',
        )
        parser.add_argument(
            '--disable',
            action='store_true',
            help='Deshabilitar RLS en todas las tablas',
        )
        parser.add_argument(
            '--verify',
            action='store_true',
            help='Verificar que RLS funciona correctamente',
        )

    def handle(self, *args, **options):
        if connection.vendor != 'postgresql':
            self.stderr.write(self.style.ERROR(
                'RLS solo está disponible en PostgreSQL. '
                f'BD actual: {connection.vendor}'
            ))
            return

        if options['sync']:
            self._sync_rls()
        elif options['disable']:
            self._disable_rls()
        elif options['verify']:
            self._verify_rls()
        else:
            self._show_status()

    def _get_tables_with_empresa(self):
        """Obtener todas las tablas que tienen columna empresa_id."""
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT table_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND column_name = 'empresa_id'
                  AND table_name NOT IN ('comun_empresa')
                ORDER BY table_name;
            """)
            return [row[0] for row in cursor.fetchall()]

    def _get_tables_with_rls(self):
        """Obtener tablas que ya tienen RLS habilitado."""
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT relname
                FROM pg_class
                WHERE relrowsecurity = true
                  AND relnamespace = (
                      SELECT oid FROM pg_namespace WHERE nspname = 'public'
                  )
                ORDER BY relname;
            """)
            return [row[0] for row in cursor.fetchall()]

    def _show_status(self):
        """Mostrar estado actual de RLS."""
        tables_with_empresa = set(self._get_tables_with_empresa())
        tables_with_rls = set(self._get_tables_with_rls())

        protected = tables_with_empresa & tables_with_rls
        missing_rls = tables_with_empresa - tables_with_rls

        self.stdout.write(self.style.SUCCESS(
            f'\n📊 Estado de Row Level Security'
        ))
        self.stdout.write(f'  Tablas con empresa_id: {len(tables_with_empresa)}')
        self.stdout.write(self.style.SUCCESS(
            f'  Tablas con RLS activo: {len(protected)}'
        ))

        if missing_rls:
            self.stdout.write(self.style.WARNING(
                f'  Tablas SIN RLS:        {len(missing_rls)}'
            ))
            for t in sorted(missing_rls):
                self.stdout.write(f'    ⚠️  {t}')
            self.stdout.write(self.style.WARNING(
                '\n  Ejecutar: python manage.py gestionar_rls --sync'
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                '  ✅ Todas las tablas con empresa_id tienen RLS activo'
            ))

        # Verificar rol
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = 'gesprecon_app';"
            )
            role_exists = cursor.fetchone() is not None

        self.stdout.write(
            f'\n  Rol gesprecon_app: '
            f'{"✅ existe" if role_exists else "❌ no existe"}'
        )

        # Mostrar políticas
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT tablename, policyname, permissive, cmd
                FROM pg_policies
                WHERE schemaname = 'public'
                  AND policyname LIKE 'tenant_isolation_%'
                ORDER BY tablename;
            """)
            policies = cursor.fetchall()

        self.stdout.write(f'  Políticas RLS activas: {len(policies)}')

    def _sync_rls(self):
        """Sincronizar RLS: habilitar en tablas nuevas."""
        tables_with_empresa = set(self._get_tables_with_empresa())
        tables_with_rls = set(self._get_tables_with_rls())
        missing = tables_with_empresa - tables_with_rls

        if not missing:
            self.stdout.write(self.style.SUCCESS(
                '✅ Todas las tablas ya tienen RLS habilitado.'
            ))
            return

        with connection.cursor() as cursor:
            # Asegurar que el rol existe
            cursor.execute("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_roles WHERE rolname = 'gesprecon_app'
                    ) THEN
                        CREATE ROLE gesprecon_app NOLOGIN;
                    END IF;
                END $$;
            """)
            cursor.execute("GRANT USAGE ON SCHEMA public TO gesprecon_app;")
            cursor.execute(
                "GRANT SELECT, INSERT, UPDATE, DELETE "
                "ON ALL TABLES IN SCHEMA public TO gesprecon_app;"
            )
            cursor.execute(
                "GRANT USAGE, SELECT "
                "ON ALL SEQUENCES IN SCHEMA public TO gesprecon_app;"
            )

            # Permitir al usuario de conexión asumir el rol
            cursor.execute("SELECT current_user;")
            db_user = cursor.fetchone()[0]
            cursor.execute(f'GRANT gesprecon_app TO "{db_user}";')

            for table in sorted(missing):
                cursor.execute(
                    f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY;'
                )
                cursor.execute(
                    f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY;'
                )

                policy_name = f"tenant_isolation_{table}"
                cursor.execute(f"""
                    DO $$
                    BEGIN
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
                self.stdout.write(f'  ✅ {table}')

        self.stdout.write(self.style.SUCCESS(
            f'\n✅ RLS habilitado en {len(missing)} tablas nuevas.'
        ))

    def _disable_rls(self):
        """Deshabilitar RLS en todas las tablas."""
        tables = self._get_tables_with_rls()

        if not tables:
            self.stdout.write('No hay tablas con RLS activo.')
            return

        with connection.cursor() as cursor:
            for table in tables:
                # Eliminar políticas
                cursor.execute(f"""
                    DO $$
                    DECLARE
                        pol RECORD;
                    BEGIN
                        FOR pol IN
                            SELECT policyname FROM pg_policies
                            WHERE tablename = '{table}'
                        LOOP
                            EXECUTE format(
                                'DROP POLICY IF EXISTS %I ON "{table}"',
                                pol.policyname
                            );
                        END LOOP;
                    END $$;
                """)
                cursor.execute(
                    f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY;'
                )
                cursor.execute(
                    f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY;'
                )
                self.stdout.write(f'  ❌ {table}')

        self.stdout.write(self.style.WARNING(
            f'\n❌ RLS deshabilitado en {len(tables)} tablas.'
        ))

    def _verify_rls(self):
        """Verificar que RLS funciona correctamente."""
        self.stdout.write('\n🔍 Verificando RLS...\n')
        errors = []

        with connection.cursor() as cursor:
            # 1. Verificar rol
            cursor.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = 'gesprecon_app';"
            )
            if not cursor.fetchone():
                errors.append('Rol gesprecon_app no existe')
                self.stdout.write(self.style.ERROR(
                    '  ❌ Rol gesprecon_app no encontrado'
                ))
            else:
                self.stdout.write('  ✅ Rol gesprecon_app existe')

            # 2. Verificar que el usuario puede asumir el rol
            try:
                cursor.execute("SET ROLE gesprecon_app")
                cursor.execute("RESET ROLE")
                self.stdout.write('  ✅ SET ROLE gesprecon_app funciona')
            except Exception as e:
                errors.append(f'SET ROLE falla: {e}')
                self.stdout.write(self.style.ERROR(
                    f'  ❌ SET ROLE gesprecon_app falla: {e}'
                ))

            # 3. Verificar variable de sesión
            try:
                cursor.execute("SET app.current_tenant = '999999'")
                cursor.execute(
                    "SELECT current_setting('app.current_tenant', true);"
                )
                val = cursor.fetchone()[0]
                if val == '999999':
                    self.stdout.write(
                        '  ✅ Variable app.current_tenant funciona'
                    )
                else:
                    errors.append(f'Variable retorna {val} en vez de 999999')
                cursor.execute("SET app.current_tenant = ''")
            except Exception as e:
                errors.append(f'Variable de sesión falla: {e}')
                self.stdout.write(self.style.ERROR(
                    f'  ❌ Variable de sesión falla: {e}'
                ))

            # 4. Verificar tablas con RLS
            tables_with_empresa = set(self._get_tables_with_empresa())
            tables_with_rls = set(self._get_tables_with_rls())
            missing = tables_with_empresa - tables_with_rls

            if missing:
                errors.append(
                    f'{len(missing)} tablas sin RLS: {", ".join(sorted(missing)[:5])}...'
                )
                self.stdout.write(self.style.WARNING(
                    f'  ⚠️ {len(missing)} tablas con empresa_id sin RLS'
                ))
            else:
                self.stdout.write(self.style.SUCCESS(
                    f'  ✅ {len(tables_with_empresa)} tablas protegidas con RLS'
                ))

            # 5. Verificar que RLS bloquea sin tenant
            if tables_with_rls:
                test_table = sorted(tables_with_rls)[0]
                try:
                    cursor.execute("SET ROLE gesprecon_app")
                    cursor.execute("SET app.current_tenant = ''")
                    cursor.execute(f'SELECT count(*) FROM "{test_table}"')
                    count = cursor.fetchone()[0]
                    cursor.execute("RESET ROLE")
                    if count == 0:
                        self.stdout.write(
                            f'  ✅ RLS bloquea acceso sin tenant '
                            f'({test_table}: 0 filas)'
                        )
                    else:
                        self.stdout.write(self.style.WARNING(
                            f'  ⚠️ {test_table} retorna {count} filas sin '
                            f'tenant (puede ser tabla vacía o RLS no activo)'
                        ))
                except Exception as e:
                    cursor.execute("RESET ROLE")
                    errors.append(f'Test de bloqueo falla: {e}')

        if errors:
            self.stdout.write(self.style.ERROR(
                f'\n❌ Verificación fallida ({len(errors)} errores)'
            ))
            for err in errors:
                self.stdout.write(self.style.ERROR(f'  → {err}'))
        else:
            self.stdout.write(self.style.SUCCESS(
                '\n✅ Verificación completa: RLS funciona correctamente'
            ))
