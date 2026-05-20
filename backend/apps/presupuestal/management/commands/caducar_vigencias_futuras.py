"""
Management command: caducar_vigencias_futuras

Busca todas las autorizaciones de vigencias futuras en estado APROBADA
cuya vigencia de solicitud ya venció (31 dic pasado) y las transiciona
a estado CADUCADA.

Uso: python manage.py caducar_vigencias_futuras
Recomendación: ejecutar como cron job diario a las 00:05 del 1 de enero,
o diariamente para capturar caducidades.
"""
import logging
from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.presupuestal.infrastructure.models.vigencias_futuras import (
    AutorizacionVigenciaFutura,
)
from apps.presupuestal.domain.value_objects.estados_vigencia_futura import (
    EstadoVigenciaFutura,
)

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = (
        'Caduca automáticamente las vigencias futuras aprobadas cuya vigencia '
        'de solicitud ya venció (31 dic pasado) sin tener RP expedido.'
    )

    def handle(self, *args, **options):
        hoy = date.today()

        # Buscar autorizaciones APROBADAS con fecha de caducidad vencida
        vigencias_a_caducar = AutorizacionVigenciaFutura.objects.filter(
            estado=EstadoVigenciaFutura.APROBADA,
            fecha_caducidad__lt=hoy,
            rp_vinculado__isnull=True,
        )

        total = vigencias_a_caducar.count()
        if total == 0:
            self.stdout.write(
                self.style.SUCCESS('No hay vigencias futuras por caducar.')
            )
            return

        self.stdout.write(f'Caducando {total} vigencias futuras...')

        caducadas = 0
        errores = 0

        for vf in vigencias_a_caducar:
            try:
                with transaction.atomic():
                    vf.caducar()
                    caducadas += 1
            except Exception as e:
                errores += 1
                logger.error(
                    f'Error al caducar {vf.numero_autorizacion}: {e}'
                )
                self.stderr.write(
                    self.style.ERROR(
                        f'Error caducando {vf.numero_autorizacion}: {e}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Proceso completado: {caducadas} caducadas, {errores} errores.'
            )
        )
