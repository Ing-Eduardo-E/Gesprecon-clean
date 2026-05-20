"""
Management command: cargar_reglas_r414

Carga las reglas de mapeo PUC → Excel en la tabla ReglaMapeoPUC
a partir del módulo estático mapeos_r414.py.

Uso:
    python manage.py cargar_reglas_r414
    python manage.py cargar_reglas_r414 --dry-run
    python manage.py cargar_reglas_r414 --reset
"""
from django.core.management.base import BaseCommand

from apps.contabilidad.infrastructure.models.taxonomia_model import ReglaMapeoPUC
from apps.contabilidad.domain.services.xbrl.mapeos_r414 import MAPEOS_R414


class Command(BaseCommand):
    help = "Carga reglas de mapeo PUC→R414 desde mapeos_r414.py"

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Elimina todas las reglas R414 antes de cargar'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Muestra cuántas reglas se cargarían sin persistir'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        reset = options['reset']

        if dry_run:
            self.stdout.write(self.style.WARNING('[DRY RUN] Sin cambios en BD.'))

        if reset and not dry_run:
            eliminadas, _ = ReglaMapeoPUC.objects.filter(taxonomia='R414').delete()
            self.stdout.write(f'  Eliminadas {eliminadas} reglas previas R414.')

        total_creadas = 0
        total_actualizadas = 0

        for hoja, reglas in MAPEOS_R414.items():
            for orden, regla in enumerate(reglas):
                defaults = {
                    'label':        regla['label'],
                    'puc_prefijos': regla['puc_prefijos'],
                    'puc_excluir':  regla.get('puc_excluir', []),
                    'usar_abs':     regla.get('usar_abs', False),
                    'periodo_tipo': regla.get('periodo_tipo', 'instant'),
                    'es_ife':       regla.get('es_ife', False),
                    'es_activo':    True,
                    'orden':        orden,
                }

                if dry_run:
                    total_creadas += 1
                    continue

                _, creada = ReglaMapeoPUC.objects.update_or_create(
                    taxonomia='R414',
                    hoja=hoja,
                    fila=regla['fila'],
                    defaults=defaults,
                )
                if creada:
                    total_creadas += 1
                else:
                    total_actualizadas += 1

        prefijo = '[DRY RUN] ' if dry_run else ''

        if dry_run:
            self.stdout.write(self.style.SUCCESS(
                f"{prefijo}Se cargarían {total_creadas} reglas R414 "
                f"({len(MAPEOS_R414)} hojas)."
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"R414 completado: {total_creadas} creadas, "
                f"{total_actualizadas} actualizadas."
            ))
            for hoja in MAPEOS_R414:
                count = ReglaMapeoPUC.objects.filter(taxonomia='R414', hoja=hoja).count()
                self.stdout.write(f"  {hoja}: {count} reglas")
