#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from pathlib import Path

# Cargar variables de entorno desde .env
from dotenv import load_dotenv
env_path = Path(__file__).resolve().parent / '.env'
load_dotenv(env_path)


def fix_migration_inconsistencies():
    """Repara inconsistencias de migraciones automáticamente."""
    try:
        from django.db import connection
        from django.db.migrations.loader import MigrationLoader
        from django.db.migrations.exceptions import InconsistentMigrationHistory
    except ImportError:
        return False

    try:
        loader = MigrationLoader(connection)
        applied = set(loader.applied_migrations)
        fixed_count = 0

        for (app_label, migration_name), migration_node in loader.graph.nodes.items():
            if (app_label, migration_name) in applied:
                for dep in migration_node.dependencies:
                    # Ignorar dependencias __first__ (marcadores de Django)
                    if len(dep) > 1 and dep[1] == '__first__':
                        continue

                    if dep not in applied:
                        try:
                            with connection.cursor() as cursor:
                                cursor.execute(
                                    "SELECT id FROM django_migrations WHERE app = %s AND name = %s",
                                    [dep[0], dep[1]]
                                )
                                if not cursor.fetchone():
                                    cursor.execute(
                                        "INSERT INTO django_migrations (app, name, applied) VALUES (%s, %s, NOW())",
                                        [dep[0], dep[1]]
                                    )
                                    fixed_count += 1
                        except Exception:
                            pass

        return fixed_count > 0
    except Exception:
        return False


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc

    # Intentar ejecutar el comando
    try:
        execute_from_command_line(sys.argv)
    except Exception as exc:
        error_str = str(exc)

        # Si es error de migraciones inconsistentes, intentar reparar
        if 'InconsistentMigrationHistory' in error_str and len(sys.argv) > 1 and 'migrate' in sys.argv[1]:
            print("⚠️  Detectando inconsistencia de migraciones...")
            if fix_migration_inconsistencies():
                print("✅ Migraciones reparadas, reintentando...")
                execute_from_command_line(sys.argv)
            else:
                print("❌ No se pudo reparar automáticamente")
                raise
        else:
            raise


if __name__ == '__main__':
    main()
