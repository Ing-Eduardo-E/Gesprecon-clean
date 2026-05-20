"""
Management command: cargar_normativa_contractual

Seed inicial del catálogo NormativaContractual con las normas colombianas
aplicables a entidades PUBLICA (Ley 80/1993) y EICE SPD (Ley 142/1994).

Uso:
    python manage.py cargar_normativa_contractual
    python manage.py cargar_normativa_contractual --actualizar   # sobreescribe existentes
"""
from django.core.management.base import BaseCommand

from apps.contratacion.infrastructure.models import NormativaContractual


NORMATIVAS = [
    # ── ESTATUTO GENERAL DE CONTRATACIÓN ─────────────────────────────────────
    {
        'codigo': 'LEY_80_1993',
        'titulo_corto': 'Ley 80 de 1993',
        'descripcion': 'Estatuto General de Contratación de la Administración Pública',
        'cita_texto': (
            'Ley 80 de 1993, por la cual se expide el Estatuto General de Contratación '
            'de la Administración Pública.'
        ),
        'regimen_contractual': 'ESTATUTO_GENERAL',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 1,
    },
    {
        'codigo': 'LEY_1150_2007',
        'titulo_corto': 'Ley 1150 de 2007',
        'descripcion': 'Eficiencia y transparencia en la contratación con recursos públicos',
        'cita_texto': (
            'Ley 1150 de 2007, por medio de la cual se introducen medidas para la '
            'eficiencia y la transparencia en la Ley 80 de 1993.'
        ),
        'regimen_contractual': 'ESTATUTO_GENERAL',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 2,
    },
    {
        'codigo': 'DECRETO_1082_2015',
        'titulo_corto': 'Decreto 1082 de 2015',
        'descripcion': 'Decreto Único Reglamentario del Sector Administrativo de Planeación Nacional',
        'cita_texto': (
            'Decreto 1082 de 2015, por medio del cual se expide el Decreto Único '
            'Reglamentario del Sector Administrativo de Planeación Nacional.'
        ),
        'regimen_contractual': 'ESTATUTO_GENERAL',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 3,
    },
    {
        'codigo': 'LEY_1508_2012',
        'titulo_corto': 'Ley 1508 de 2012',
        'descripcion': 'Régimen jurídico de las Asociaciones Público Privadas (APP)',
        'cita_texto': (
            'Ley 1508 de 2012, por la cual se establece el régimen jurídico de las '
            'Asociaciones Público Privadas.'
        ),
        'regimen_contractual': 'ESTATUTO_GENERAL',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['ASOCIACION_PUBLICO_PRIVADA'],
        'vigente': True,
        'orden': 4,
    },
    {
        'codigo': 'LEY_1682_2013',
        'titulo_corto': 'Ley 1682 de 2013',
        'descripcion': 'Ley de Infraestructura de Transporte',
        'cita_texto': (
            'Ley 1682 de 2013, por la cual se adoptan medidas y disposiciones para '
            'los proyectos de infraestructura de transporte.'
        ),
        'regimen_contractual': 'ESTATUTO_GENERAL',
        'tipo_contratacion_aplicable': ['OBRA_PUBLICA'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 5,
    },
    {
        'codigo': 'CONSTITUCION_ART_355',
        'titulo_corto': 'Constitución Política Art. 355',
        'descripcion': 'Contratos con entidades privadas sin ánimo de lucro (ESAL)',
        'cita_texto': (
            'Artículo 355 de la Constitución Política de Colombia: '
            '"Ninguna de las ramas u órganos del poder público podrá decretar auxilios '
            'o donaciones en favor de personas naturales o jurídicas de derecho privado. '
            'El Gobierno, en los niveles nacional, departamental, distrital y municipal '
            'podrá, con recursos de los respectivos presupuestos, celebrar contratos con '
            'entidades privadas sin ánimo de lucro y de reconocida idoneidad con el fin '
            'de impulsar programas y actividades de interés público acordes con el Plan '
            'Nacional y los planes seccionales de Desarrollo."'
        ),
        'regimen_contractual': 'ESTATUTO_GENERAL',
        'tipo_contratacion_aplicable': ['CONTRATO_INTERADMINISTRATIVO'],
        'modalidad_aplicable': ['CONTRATACION_DIRECTA'],
        'vigente': True,
        'orden': 6,
    },
    # ── DERECHO PRIVADO SPD (EICE) ────────────────────────────────────────────
    {
        'codigo': 'LEY_142_1994_ART_31',
        'titulo_corto': 'Ley 142 de 1994 Art. 31',
        'descripcion': 'Régimen contractual de las empresas prestadoras de servicios públicos domiciliarios',
        'cita_texto': (
            'Artículo 31 de la Ley 142 de 1994: "Los contratos que celebren las entidades '
            'estatales que prestan los servicios públicos a los que se refiere esta Ley '
            'no estarán sujetos a las disposiciones del Estatuto General de Contratación '
            'de la Administración Pública, salvo en lo que corresponde a los principios '
            'de la función administrativa y la gestión fiscal de que tratan los artículos '
            '209 y 267 de la Constitución Política."'
        ),
        'regimen_contractual': 'DERECHO_PRIVADO_SPD',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 1,
        'personalizable': False,
    },
    {
        'codigo': 'LEY_689_2001',
        'titulo_corto': 'Ley 689 de 2001',
        'descripcion': 'Modifica parcialmente la Ley 142/1994 en materia de servicios públicos domiciliarios',
        'cita_texto': (
            'Ley 689 de 2001, por la cual se modifica parcialmente la Ley 142 de 1994.'
        ),
        'regimen_contractual': 'DERECHO_PRIVADO_SPD',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 2,
    },
    {
        'codigo': 'MANUAL_CONTRATACION_EICE',
        'titulo_corto': 'Manual de Contratación de la Empresa',
        'descripcion': 'Manual interno de contratación adoptado por la EICE mediante acto administrativo',
        'cita_texto': (
            'Manual de Contratación adoptado por la empresa prestadora de servicios '
            'públicos domiciliarios, en ejercicio de la autonomía contractual conferida '
            'por el artículo 31 de la Ley 142 de 1994.'
        ),
        'regimen_contractual': 'DERECHO_PRIVADO_SPD',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 3,
        'personalizable': True,
    },
    # ── AMBOS REGÍMENES ───────────────────────────────────────────────────────
    {
        'codigo': 'LEY_80_1993_PRINCIPIOS',
        'titulo_corto': 'Principios de la función administrativa (Ley 80)',
        'descripcion': 'Principios de transparencia, economía y responsabilidad aplicables a todos los regímenes',
        'cita_texto': (
            'Principios de la función administrativa (Art. 209 C.P.) y gestión fiscal '
            '(Art. 267 C.P.) aplicables en todos los contratos estatales, incluyendo '
            'las empresas de servicios públicos domiciliarios conforme al artículo 31 '
            'de la Ley 142 de 1994.'
        ),
        'regimen_contractual': 'AMBOS',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 10,
    },
    {
        'codigo': 'LEY_594_2000_GESTION_DOC',
        'titulo_corto': 'Ley 594 de 2000 (Gestión Documental)',
        'descripcion': 'Ley General de Archivos — conservación de expedientes contractuales',
        'cita_texto': (
            'Ley 594 de 2000, Ley General de Archivos, por medio de la cual se dicta '
            'la Ley General de Archivos y se dictan otras disposiciones.'
        ),
        'regimen_contractual': 'AMBOS',
        'tipo_contratacion_aplicable': ['*'],
        'modalidad_aplicable': ['*'],
        'vigente': True,
        'orden': 11,
    },
]


class Command(BaseCommand):
    help = 'Carga el catálogo inicial de normativas contractuales (Ley 80, Ley 142, etc.)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--actualizar',
            action='store_true',
            help='Sobreescribe los campos de registros existentes (no elimina)',
        )

    def handle(self, *args, **options):
        actualizar = options['actualizar']
        creados = 0
        actualizados = 0

        for datos in NORMATIVAS:
            codigo = datos.pop('codigo')
            obj, created = NormativaContractual.objects.get_or_create(
                codigo=codigo,
                defaults=datos,
            )
            if created:
                creados += 1
            elif actualizar:
                for campo, valor in datos.items():
                    setattr(obj, campo, valor)
                obj.save()
                actualizados += 1
            datos['codigo'] = codigo  # restaurar para idempotencia

        self.stdout.write(
            self.style.SUCCESS(
                f'Normativas cargadas: {creados} nuevas, {actualizados} actualizadas.'
            )
        )
