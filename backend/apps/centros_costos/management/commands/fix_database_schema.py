from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Manually fix database schema for centros_costos migration'

    def handle(self, *args, **options):
        cursor = connection.cursor()

        print("=== Fixing centros_costos database schema ===")

        # 1. Drop any orphaned FK columns that might exist
        try:
            cursor.execute("ALTER TABLE nomina_empleados DROP COLUMN IF EXISTS centro_costo_id")
            print("Dropped centro_costo_id from nomina_empleados")
        except Exception as e:
            print(f"Error dropping centro_costo_id: {e}")

        try:
            cursor.execute("ALTER TABLE nomina_configuracion_rubros DROP COLUMN IF EXISTS centro_costos_id")
            print("Dropped centro_costos_id from nomina_configuracion_rubros")
        except Exception as e:
            print(f"Error dropping centro_costos_id: {e}")

        try:
            cursor.execute("ALTER TABLE contabilidad_asiento DROP COLUMN IF EXISTS centro_costo_id")
            print("Dropped centro_costo_id from contabilidad_asiento")
        except Exception as e:
            print(f"Error dropping centro_costo_id: {e}")

        try:
            cursor.execute("ALTER TABLE presupuestal_rubropresupuestal DROP COLUMN IF EXISTS centro_costos_id")
            print("Dropped centro_costos_id from presupuestal_rubropresupuestal")
        except Exception as e:
            print(f"Error dropping centro_costos_id: {e}")

        # 2. Drop any orphaned constraint tables
        orphaned_tables = [
            'distribuciones_centros_costos',
            'historico_distribuciones_centros',
        ]
        for table in orphaned_tables:
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
                print(f"Dropped {table}")
            except Exception as e:
                print(f"Error dropping {table}: {e}")

        connection.commit()
        print("=== Database fix complete ===")
        print("Now run: python manage.py migrate")
