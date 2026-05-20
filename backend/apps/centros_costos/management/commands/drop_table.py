from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Drop centros_costos tables manually'

    def handle(self, *args, **options):
        cursor = connection.cursor()
        # Drop all tables related to centros_costos that might have orphaned
        tables_to_drop = [
            'centros_costos',
            'distribuciones_centros_costos',
            'historico_distribuciones_centros',
        ]
        for table in tables_to_drop:
            try:
                cursor.execute(f'DROP TABLE IF EXISTS {table} CASCADE')
                print(f'Table {table} dropped')
            except Exception as e:
                print(f'Error dropping {table}: {e}')
        connection.commit()
        print('All tables dropped successfully')
