"""
Comando de gestión para actualizar el Libro Mayor
Uso: python manage.py actualizar_libro_mayor --periodo 2025-01 --empresa 1
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from apps.comun.models import Empresa
from apps.contabilidad.domain.services.libros_service import LibrosContablesService


class Command(BaseCommand):
    help = 'Actualiza el Libro Mayor para un período específico'

    def add_arguments(self, parser):
        parser.add_argument(
            '--periodo',
            type=str,
            help='Período en formato YYYY-MM (ej: 2025-01)',
        )
        parser.add_argument(
            '--empresa',
            type=int,
            help='ID de la empresa',
        )
        parser.add_argument(
            '--todas',
            action='store_true',
            help='Procesar todas las empresas activas',
        )

    def handle(self, *args, **options):
        periodo = options.get('periodo')
        empresa_id = options.get('empresa')
        todas = options.get('todas')

        # Validar período
        if not periodo:
            # Usar mes anterior por defecto
            now = timezone.now()
            if now.month == 1:
                periodo = f"{now.year - 1}-12"
            else:
                periodo = f"{now.year}-{now.month - 1:02d}"
            self.stdout.write(f"Usando período por defecto: {periodo}")

        # Validar formato de período
        try:
            year, month = map(int, periodo.split('-'))
            if not (1 <= month <= 12):
                raise ValueError("Mes inválido")
        except (ValueError, AttributeError):
            raise CommandError('Formato de período inválido. Use YYYY-MM')

        # Obtener empresas a procesar
        if todas:
            empresas = Empresa.objects.filter(activa=True)
            self.stdout.write(f"Procesando {empresas.count()} empresas activas...")
        elif empresa_id:
            try:
                empresas = [Empresa.objects.get(id=empresa_id)]
            except Empresa.DoesNotExist:
                raise CommandError(f'Empresa con ID {empresa_id} no existe')
        else:
            raise CommandError('Debe especificar --empresa ID o --todas')

        # Procesar cada empresa
        total_cuentas = 0
        for empresa in empresas:
            self.stdout.write(f"\nProcesando empresa: {empresa.nombre}")
            
            try:
                # Actualizar libro mayor
                LibrosContablesService.actualizar_libro_mayor(empresa, periodo)
                
                # Contar cuentas procesadas
                from apps.contabilidad.infrastructure.models import LibroMayor
                cuentas_procesadas = LibroMayor.objects.filter(
                    empresa=empresa,
                    periodo=periodo
                ).count()
                
                total_cuentas += cuentas_procesadas
                self.stdout.write(
                    self.style.SUCCESS(
                        f'  ✓ {cuentas_procesadas} cuentas actualizadas'
                    )
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'  ✗ Error: {str(e)}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\n✓ Proceso completado. Total de cuentas actualizadas: {total_cuentas}'
            )
        )
