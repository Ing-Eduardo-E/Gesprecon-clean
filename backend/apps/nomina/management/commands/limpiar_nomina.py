"""
Comando de Django management para limpiar períodos de nómina y cálculos relacionados.
Uso: python manage.py limpiar_nomina
"""

from apps.nomina.infrastructure.models import (
    NominaEmpleado,
    PeriodoNomina,
)
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = 'Limpia todos los períodos de nómina y cálculos relacionados'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirmar la eliminación sin preguntar',
        )

    def handle(self, *args, **options):
        confirm = options.get('confirm', False)

        # Contar registros antes de eliminar
        periodos_count = PeriodoNomina.objects.count()
        nominas_count = NominaEmpleado.objects.count()

        self.stdout.write(self.style.WARNING('=== REGISTROS A ELIMINAR ==='))
        self.stdout.write(f'Períodos de nómina: {periodos_count}')
        self.stdout.write(f'Nóminas de empleados: {nominas_count}')

        if periodos_count == 0 and nominas_count == 0:
            self.stdout.write(self.style.SUCCESS('\nNo hay períodos de nómina ni cálculos para eliminar.'))
            return

        if not confirm:
            respuesta = input('\n¿Estás seguro de eliminar todos estos registros? (si/no): ')
            if respuesta.lower() not in ['si', 's', 'yes', 'y']:
                self.stdout.write(self.style.WARNING('Operación cancelada.'))
                return

        # Eliminar en orden correcto (respetando claves foráneas)
        with transaction.atomic():
            self.stdout.write('\nEliminando registros...')

            # Eliminar nóminas de empleados primero (FK a PeriodoNomina)
            count = NominaEmpleado.objects.count()
            if count > 0:
                self.stdout.write(f'  - Eliminando {count} NominaEmpleado...')
                NominaEmpleado.objects.all().delete()
                self.stdout.write(f'    OK: {count} registros eliminados')

            # Eliminar períodos de nómina
            count = PeriodoNomina.objects.count()
            if count > 0:
                self.stdout.write(f'  - Eliminando {count} PeriodoNomina...')
                PeriodoNomina.objects.all().delete()
                self.stdout.write(f'    OK: {count} registros eliminados')

        self.stdout.write('\n' + self.style.SUCCESS('Limpieza completada exitosamente.'))
