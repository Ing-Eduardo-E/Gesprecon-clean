"""
Management command: backfill_historico_salario

Crea el registro inicial de HistoricoSalario e HistoricoCargo para empleados
que fueron vinculados antes de que el serializador creara estos registros automáticamente.
Solo afecta empleados SIN ningún registro en el historial.

Uso:
    python manage.py backfill_historico_salario
    python manage.py backfill_historico_salario --dry-run
"""
from apps.nomina.infrastructure.models.empleados import (
    Empleado,
    HistoricoCargo,
    HistoricoSalario,
)
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = (
        'Crea el registro inicial de HistoricoSalario e HistoricoCargo '
        'para empleados que no tienen ningún registro de historial.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simula la operación sin modificar la base de datos.',
        )
        parser.add_argument(
            '--empresa-id',
            type=int,
            default=None,
            help='Limitar a una empresa específica (opcional).',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        empresa_id = options.get('empresa_id')

        qs = Empleado.objects.all()
        if empresa_id:
            qs = qs.filter(empresa_id=empresa_id)

        total_empleados = qs.count()
        creados_salario = 0
        creados_cargo = 0

        self.stdout.write(
            self.style.NOTICE(
                f'Verificando {total_empleados} empleado(s)...'
                + (' [DRY RUN]' if dry_run else '')
            )
        )

        for empleado in qs.iterator():
            # Backfill HistoricoSalario si no tiene ningún registro
            if not HistoricoSalario.objects.filter(empleado=empleado).exists():
                if not dry_run:
                    with transaction.atomic():
                        HistoricoSalario.objects.create(
                            empleado=empleado,
                            salario_anterior=0,
                            salario_nuevo=empleado.salario_base,
                            fecha_cambio=empleado.fecha_ingreso,
                            motivo='Ingreso (backfill)',
                        )
                creados_salario += 1
                self.stdout.write(
                    f'  Salario backfill: {empleado.codigo} - {empleado.salario_base}'
                )

            # Backfill HistoricoCargo si no tiene ningún registro
            if not HistoricoCargo.objects.filter(empleado=empleado).exists():
                if not dry_run:
                    with transaction.atomic():
                        HistoricoCargo.objects.create(
                            empleado=empleado,
                            cargo_anterior='',
                            cargo_nuevo=empleado.cargo or '',
                            fecha_cambio=empleado.fecha_ingreso,
                            motivo='Ingreso (backfill)',
                        )
                creados_cargo += 1
                self.stdout.write(
                    f'  Cargo backfill:  {empleado.codigo} - {empleado.cargo}'
                )

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'\n[DRY RUN] Se crearían {creados_salario} registros de salario '
                    f'y {creados_cargo} registros de cargo.'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nBackfill completado: {creados_salario} salario(s) '
                    f'y {creados_cargo} cargo(s) creados.'
                )
            )
