"""
Management command: cargar_reglas_ife

Carga reglas de mapeo PUC→Excel IFE en ReglaMapeoPUC.

Uso:
    python manage.py cargar_reglas_ife
    python manage.py cargar_reglas_ife --dry-run
    python manage.py cargar_reglas_ife --reset
"""
from django.core.management.base import BaseCommand

from apps.contabilidad.infrastructure.models.taxonomia_model import ReglaMapeoPUC
from apps.contabilidad.domain.services.xbrl.mapeos_ife import MAPEOS_IFE


class Command(BaseCommand):
    help = "Carga reglas de mapeo PUC→IFE desde mapeos_ife.py"

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true')
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        reset = options['reset']

        if dry_run:
            self.stdout.write(self.style.WARNING('[DRY RUN] Sin cambios en BD.'))

        if reset and not dry_run:
            eliminadas, _ = ReglaMapeoPUC.objects.filter(taxonomia='IFE').delete()
            self.stdout.write(f'  Eliminadas {eliminadas} reglas previas IFE.')

        total_creadas = 0
        total_actualizadas = 0

        for hoja, reglas in MAPEOS_IFE.items():
            for orden, regla in enumerate(reglas):
                defaults = {
                    'label':        regla['label'],
                    'puc_prefijos': regla['puc_prefijos'],
                    'puc_excluir':  regla.get('puc_excluir', []),
                    'usar_abs':     regla.get('usar_abs', False),
                    'periodo_tipo': regla.get('periodo_tipo', 'instant'),
                    'es_ife':       regla.get('es_ife', True),
                    'es_activo':    True,
                    'orden':        orden,
                }

                if dry_run:
                    total_creadas += 1
                    continue

                _, creada = ReglaMapeoPUC.objects.update_or_create(
                    taxonomia='IFE',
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
                f"{prefijo}Se cargarían {total_creadas} reglas IFE ({len(MAPEOS_IFE)} hojas)."
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"IFE completado: {total_creadas} creadas, "
                f"{total_actualizadas} actualizadas."
            ))
            for hoja in MAPEOS_IFE:
                count = ReglaMapeoPUC.objects.filter(taxonomia='IFE', hoja=hoja).count()
                self.stdout.write(f"  {hoja}: {count} reglas")
