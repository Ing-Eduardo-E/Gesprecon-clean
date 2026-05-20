#!/usr/bin/env python
"""
Script para corregir inconsistencias en el historial de migraciones de Django.
Ejecutar ANTES de 'manage.py migrate'.

Problema conocido:
    nomina.0001_initial depende de beneficiarios.0003_beneficiario_celular,
    pero en produccion fue registrada en django_migrations antes. Django lanza
    InconsistentMigrationHistory al intentar migrar.

Solucion:
    Insertar las entradas faltantes en django_migrations (fake-apply)
    para que el historial sea consistente antes de ejecutar migrate.
"""
import os
import sys
from pathlib import Path

print("=== fix_migrations.py: verificando historial de migraciones ===")

sys.path.insert(0, str(Path(__file__).parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

try:
    import django
    django.setup()
    print("  Django inicializado correctamente")
except Exception as e:
    print(f"  ERROR al inicializar Django: {e}")
    sys.exit(1)

from django.db import connection
from django.utils import timezone


def fix_migration_inconsistencies():
    """Detecta y repara inconsistencias conocidas en django_migrations."""
    with connection.cursor() as cursor:
        # Comprobar que la tabla django_migrations existe (PostgreSQL)
        cursor.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_name = 'django_migrations'"
        )
        if cursor.fetchone()[0] == 0:
            print("  Tabla django_migrations no existe aun. Nada que corregir.")
            return

        # Verificar inconsistencia: nomina.0001_initial antes que
        # beneficiarios.0003_beneficiario_celular
        cursor.execute(
            "SELECT COUNT(*) FROM django_migrations WHERE app = %s AND name = %s",
            ["nomina", "0001_initial"],
        )
        nomina_applied = cursor.fetchone()[0] > 0

        cursor.execute(
            "SELECT COUNT(*) FROM django_migrations WHERE app = %s AND name = %s",
            ["beneficiarios", "0003_beneficiario_celular"],
        )
        ben_003_applied = cursor.fetchone()[0] > 0

        print(f"  nomina.0001_initial aplicada            : {nomina_applied}")
        print(f"  beneficiarios.0003_beneficiario_celular : {ben_003_applied}")

        if nomina_applied and not ben_003_applied:
            print("\n  INCONSISTENCIA DETECTADA - aplicando fake a migraciones faltantes...")

            cursor.execute(
                "SELECT name FROM django_migrations WHERE app = %s ORDER BY id",
                ["beneficiarios"],
            )
            applied_ben = {row[0] for row in cursor.fetchall()}
            print(f"  En BD beneficiarios: {sorted(applied_ben)}")

            # Insertar en orden las migraciones faltantes
            pending = [
                ("beneficiarios", "0002_beneficiario_banco_and_more"),
                ("beneficiarios", "0003_beneficiario_celular"),
            ]

            for app, name in pending:
                if name not in applied_ben:
                    print(f"  -> fake-apply: {app}.{name}")
                    cursor.execute(
                        "INSERT INTO django_migrations (app, name, applied) "
                        "VALUES (%s, %s, %s)",
                        [app, name, timezone.now()],
                    )

            print("  Correccion completada.\n")
        else:
            print("  No se encontraron inconsistencias. Continuando...\n")


if __name__ == "__main__":
    fix_migration_inconsistencies()
