from django.core.management.base import BaseCommand
from apps.configuracion.models import CentroCostoCatalogo


CENTROS_COSTO_INICIALES = [
    {
        'codigo': 'ADM',
        'nombre': 'Administrativo',
        'descripcion': 'Centro de costo administrativo. Aplica para todas las entidades.',
        'es_servicio_publico': False,
        'orden': 1,
    },
    {
        'codigo': 'ACU',
        'nombre': 'Acueducto',
        'descripcion': 'Servicio publico de acueducto. Solo para EICE.',
        'es_servicio_publico': True,
        'orden': 2,
    },
    {
        'codigo': 'ALC',
        'nombre': 'Alcantarillado',
        'descripcion': 'Servicio publico de alcantarillado. Solo para EICE.',
        'es_servicio_publico': True,
        'orden': 3,
    },
    {
        'codigo': 'ASE',
        'nombre': 'Aseo',
        'descripcion': 'Servicio publico de aseo. Solo para EICE.',
        'es_servicio_publico': True,
        'orden': 4,
    },
]


class Command(BaseCommand):
    help = 'Carga los datos iniciales del catalogo de centros de costos.'

    def handle(self, *args, **options):
        creados = 0
        existentes = 0
        for data in CENTROS_COSTO_INICIALES:
            obj, created = CentroCostoCatalogo.objects.update_or_create(
                codigo=data['codigo'],
                defaults=data,
            )
            if created:
                creados += 1
                self.stdout.write(self.style.SUCCESS(f'  Creado: {obj}'))
            else:
                existentes += 1
                self.stdout.write(f'  Ya existe: {obj}')
        self.stdout.write(
            self.style.SUCCESS(
                f'Catalogo de centros de costo: {creados} creados, {existentes} ya existian.'
            )
        )
