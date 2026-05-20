#!/usr/bin/env python
"""
Script para corregir inconsistencias en el historial de migraciones de Django.
Ejecutar ANTES de 'manage.py migrate'.

Problem conocido:
    nomina.0001_initial depende de beneficiarios.0003_beneficiario_celular,
    pero en producción fue aplicada antes. Django lanza
    InconsistentMigrationHistory al intentar migrar.

Solución:
    Insertar las entradas faltantes en django_migrations (fake-apply)
    para que el historial sea consistente antes de ejecutar migrate.
"""
import os
import sys

import django


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()

    from django.db import connection, OperationalError
    from django.utils import timezone

    print("=== Verificando historial de migraciones ===")

    try:
        with connection.cursor() as cursor:
            # Comprobar que la tabla django_migrations existe (PostgreSQL)
            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_name = 'django_migrations'"
            )
            if cursor.fetchone()[0] == 0:
                print("  Tabla django_migrations no existe aún. Nada que corregir.")
                return

            # ── Problema 1: nomina.0001_initial aplicada antes que ──
            # ──            beneficiarios.0003_beneficiario_celular  ──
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
                print("\nINCONSISTENCIA DETECTADA – aplicando fake a migraciones faltantes...")

                cursor.execute(
                    "SELECT name FROM django_migrations WHERE app = %s ORDER BY id",
                    ["beneficiarios"],
                )
                applied_ben = {row[0] for row in cursor.fetchall()}
                print(f"  Migraciones beneficiarios en BD: {sorted(applied_ben)}")

                pending = [
                    ("beneficiarios", "0002_beneficiario_banco_and_more"),
                    ("beneficiarios", "0003_beneficiario_celular"),
                ]

                for app, name in pending:
                    if name not in applied_ben:
                        print(f"  → Fake-apply: {app}.{name}")
                        cursor.execute(
                            "INSERT INTO django_migrations (app, name, applied) "
                            "VALUES (%s, %s, %s)",
                            [app, name, timezone.now()],
                        )

                print("  Corrección completada.\n")
            else:
                print("  No se encontraron inconsistencias. Continuando...\n")

    except OperationalError as exc:
        # La BD aún no está disponible (DATABASE_URL no configurada o servicio arrancando).
        # Simplemente advertimos y dejamos que 'manage.py migrate' falle con diagnóstico claro.
        print(f"  ADVERTENCIA: No se pudo conectar a la base de datos: {exc}")
        print("  Verifique que DATABASE_URL esté configurada en Railway.")
        print("  Continuando de todas formas (manage.py migrate dará el diagnóstico final)...")


if __name__ == "__main__":
    main()
