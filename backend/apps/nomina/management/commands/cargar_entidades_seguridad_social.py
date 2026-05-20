"""
Comando: cargar_entidades_seguridad_social
Carga datos oficiales Colombia 2025 para entidades de seguridad social:
EPS, AFP (FondoPension), Fondos de Cesantías, Cajas de Compensación, ARL.

Usa update_or_create para ser idempotente (seguro ejecutar múltiples veces).

Uso:
    python manage.py cargar_entidades_seguridad_social
    python manage.py cargar_entidades_seguridad_social --solo eps
    python manage.py cargar_entidades_seguridad_social --limpiar
"""
from apps.nomina.infrastructure.models.catalogos import (
    ARL,
    EPS,
    CajaCompensacion,
    FondoCesantias,
    FondoPension,
)
from django.core.management.base import BaseCommand
from django.db import transaction

# ──────────────────────────────────────────────────────────────────────────────
# Datos EPS Colombia 2025
# ──────────────────────────────────────────────────────────────────────────────
DATOS_EPS = [
    {
        'codigo': 'EPS001', 'codigo_pila': 'EPS001', 'nit': '800130907-4',
        'nombre': 'Aliansalud EPS S.A.', 'nombre_corto': 'Aliansalud',
        'tipo_regimen': 'CONTRIBUTIVO',
        'departamentos_cobertura': ['05', '08', '11', '13', '76'],
    },
    {
        'codigo': 'EPS002', 'codigo_pila': 'EPS002', 'nit': '800088702-2',
        'nombre': 'Salud Total EPS S.A.', 'nombre_corto': 'Salud Total',
        'tipo_regimen': 'CONTRIBUTIVO', 'departamentos_cobertura': [],
    },
    {
        'codigo': 'EPS005', 'codigo_pila': 'EPS005', 'nit': '800251440-6',
        'nombre': 'EPS Sanitas S.A.', 'nombre_corto': 'Sanitas',
        'tipo_regimen': 'CONTRIBUTIVO', 'departamentos_cobertura': [],
    },
    {
        'codigo': 'EPS008', 'codigo_pila': 'EPS008', 'nit': '800112806-2',
        'nombre': 'Compensar EPS', 'nombre_corto': 'Compensar',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': ['11', '25'],
    },
    {
        'codigo': 'EPS010', 'codigo_pila': 'EPS010', 'nit': '830003564-7',
        'nombre': 'EPS Sura', 'nombre_corto': 'Sura',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': [],
    },
    {
        'codigo': 'EPS012', 'codigo_pila': 'EPS012', 'nit': '900156264-2',
        'nombre': 'Comfenalco Valle EPS', 'nombre_corto': 'Comfenalco Valle',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': ['76', '19'],
    },
    {
        'codigo': 'EPS013', 'codigo_pila': 'EPS013', 'nit': '860066942-7',
        'nombre': 'Famisanar EPS Ltda.', 'nombre_corto': 'Famisanar',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': ['11', '25'],
    },
    {
        'codigo': 'EPS016', 'codigo_pila': 'EPS016', 'nit': '900226715-5',
        'nombre': 'Nueva EPS S.A.', 'nombre_corto': 'Nueva EPS',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': [],
    },
    {
        'codigo': 'EPS017', 'codigo_pila': 'EPS017', 'nit': '900335704-5',
        'nombre': 'Coosalud EPS S.A.', 'nombre_corto': 'Coosalud',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': [],
    },
    {
        'codigo': 'EPS018', 'codigo_pila': 'EPS018', 'nit': '800247954-1',
        'nombre': 'Servicio Occidental de Salud S.A. - SOS', 'nombre_corto': 'SOS',
        'tipo_regimen': 'CONTRIBUTIVO', 'departamentos_cobertura': ['52', '19', '76', '86'],
    },
    # * Emssanar - EPS predominante en Nariño (código DANE 52)
    {
        'codigo': 'EPSS41', 'codigo_pila': 'EPSS41', 'nit': '900298372-9',
        'nombre': 'Emssanar E.S.S.', 'nombre_corto': 'Emssanar',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': ['52', '19', '86'],
    },
    {
        'codigo': 'EPS023', 'codigo_pila': 'EPS023', 'nit': '901097473-5',
        'nombre': 'Mutual Ser EPS S.A.S.', 'nombre_corto': 'Mutual Ser',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': [],
    },
    {
        'codigo': 'EPS044', 'codigo_pila': 'EPS044', 'nit': '901543761-6',
        'nombre': 'Savia Salud EPS', 'nombre_corto': 'Savia Salud',
        'tipo_regimen': 'AMBOS', 'departamentos_cobertura': ['05'],
    },
    {
        'codigo': 'EPS045', 'codigo_pila': 'EPS045', 'nit': '901595295-8',
        'nombre': 'Capital Salud EPS-S S.A.S.', 'nombre_corto': 'Capital Salud',
        'tipo_regimen': 'SUBSIDIADO', 'departamentos_cobertura': ['11', '25'],
    },
]

# ──────────────────────────────────────────────────────────────────────────────
# Datos AFP Colombia 2025
# ──────────────────────────────────────────────────────────────────────────────
DATOS_AFP = [
    {
        'codigo': '230301', 'codigo_pila': '230301', 'nit': '800224808-8',
        'nombre': 'Soc. Administradora de Fondos de Pensiones y Cesantías Porvenir S.A.',
        'nombre_corto': 'Porvenir', 'tipo': 'PRIVADO',
    },
    {
        'codigo': '230401', 'codigo_pila': '230401', 'nit': '800229739-0',
        'nombre': 'Protección S.A. Pensiones y Cesantías',
        'nombre_corto': 'Protección', 'tipo': 'PRIVADO',
    },
    {
        'codigo': '230501', 'codigo_pila': '230501', 'nit': '800198644-5',
        'nombre': 'Colfondos Pensiones y Cesantías S.A.',
        'nombre_corto': 'Colfondos', 'tipo': 'PRIVADO',
    },
    {
        'codigo': '231001', 'codigo_pila': '231001', 'nit': '800253055-9',
        'nombre': 'Skandia Pensiones y Cesantías S.A.',
        'nombre_corto': 'Skandia', 'tipo': 'PRIVADO',
    },
    {
        'codigo': '231301', 'codigo_pila': '231301', 'nit': '900336004-7',
        'nombre': 'Administradora Colombiana de Pensiones - Colpensiones',
        'nombre_corto': 'Colpensiones', 'tipo': 'PUBLICO',
    },
]

# ──────────────────────────────────────────────────────────────────────────────
# Datos Fondos de Cesantías Colombia 2025
# ──────────────────────────────────────────────────────────────────────────────
DATOS_FONDOS_CESANTIAS = [
    {
        'codigo': 'FNA001', 'codigo_pila': 'FNA001', 'nit': '899999284-0',
        'nombre': 'Fondo Nacional del Ahorro', 'nombre_corto': 'FNA', 'es_fna': True,
    },
    {
        'codigo': 'CES-POR', 'codigo_pila': '230301', 'nit': '800224808-8',
        'nombre': 'Porvenir Cesantías', 'nombre_corto': 'Porvenir', 'es_fna': False,
    },
    {
        'codigo': 'CES-PRO', 'codigo_pila': '230401', 'nit': '800229739-0',
        'nombre': 'Protección Cesantías', 'nombre_corto': 'Protección', 'es_fna': False,
    },
    {
        'codigo': 'CES-COL', 'codigo_pila': '230501', 'nit': '800198644-5',
        'nombre': 'Colfondos Cesantías', 'nombre_corto': 'Colfondos', 'es_fna': False,
    },
    {
        'codigo': 'CES-SKA', 'codigo_pila': '231001', 'nit': '800253055-9',
        'nombre': 'Skandia Cesantías', 'nombre_corto': 'Skandia', 'es_fna': False,
    },
]

# ──────────────────────────────────────────────────────────────────────────────
# Datos Cajas de Compensación (énfasis Nariño y SW Colombia)
# ──────────────────────────────────────────────────────────────────────────────
DATOS_CAJAS_COMPENSACION = [
    # * Nariño (código DANE: 52)
    {
        'codigo': 'CCF52', 'codigo_pila': 'CCF52', 'nit': '891200032-1',
        'nombre': 'Caja de Compensación Familiar de Nariño - Comfamiliar Nariño',
        'nombre_corto': 'Comfamiliar Nariño', 'departamento': 'Nariño', 'codigo_departamento': '52',
    },
    {
        'codigo': 'CCF19', 'codigo_pila': 'CCF19', 'nit': '891500319-3',
        'nombre': 'Caja de Compensación Familiar del Cauca - Comfacauca',
        'nombre_corto': 'Comfacauca', 'departamento': 'Cauca', 'codigo_departamento': '19',
    },
    {
        'codigo': 'CCF86', 'codigo_pila': 'CCF86', 'nit': '891200578-1',
        'nombre': 'Caja de Compensación Familiar del Putumayo - Comfamiliar Putumayo',
        'nombre_corto': 'Comfamiliar Putumayo', 'departamento': 'Putumayo', 'codigo_departamento': '86',
    },
    {
        'codigo': 'CCF76A', 'codigo_pila': 'CCF76', 'nit': '890303093-5',
        'nombre': 'Caja de Compensación Familiar del Valle del Cauca - Comfandi',
        'nombre_corto': 'Comfandi', 'departamento': 'Valle del Cauca', 'codigo_departamento': '76',
    },
    {
        'codigo': 'CCF76B', 'codigo_pila': 'CCF76B', 'nit': '890300466-2',
        'nombre': 'Caja de Compensación Familiar Comfenalco Valle Delagente',
        'nombre_corto': 'Comfenalco Valle', 'departamento': 'Valle del Cauca', 'codigo_departamento': '76',
    },
    {
        'codigo': 'CCF05', 'codigo_pila': 'CCF11', 'nit': '890900840-5',
        'nombre': 'Caja de Compensación Familiar de Antioquia - Comfama',
        'nombre_corto': 'Comfama', 'departamento': 'Antioquia', 'codigo_departamento': '05',
    },
    {
        'codigo': 'CCF25A', 'codigo_pila': 'CCF25A', 'nit': '860007336-1',
        'nombre': 'Caja de Compensación Familiar Compensar',
        'nombre_corto': 'Compensar CCF', 'departamento': 'Bogotá D.C.', 'codigo_departamento': '11',
    },
    {
        'codigo': 'CCF25B', 'codigo_pila': 'CCF25B', 'nit': '860066942-7',
        'nombre': 'Caja de Compensación Familiar CAFAM',
        'nombre_corto': 'Cafam', 'departamento': 'Bogotá D.C.', 'codigo_departamento': '11',
    },
    {
        'codigo': 'CCF25C', 'codigo_pila': 'CCF25C', 'nit': '899999063-3',
        'nombre': 'Caja Colombiana de Subsidio Familiar - Colsubsidio',
        'nombre_corto': 'Colsubsidio', 'departamento': 'Bogotá D.C.', 'codigo_departamento': '11',
    },
    {
        'codigo': 'CCF68A', 'codigo_pila': 'CCF68A', 'nit': '890200965-1',
        'nombre': 'Caja de Compensación Familiar de Santander - Comfenalco Santander',
        'nombre_corto': 'Comfenalco Santander', 'departamento': 'Santander', 'codigo_departamento': '68',
    },
    {
        'codigo': 'CCF13', 'codigo_pila': 'CCF13', 'nit': '891800213-6',
        'nombre': 'Caja de Compensación Familiar de Boyacá - Comfaboy',
        'nombre_corto': 'Comfaboy', 'departamento': 'Boyacá', 'codigo_departamento': '15',
    },
]

# ──────────────────────────────────────────────────────────────────────────────
# Datos ARL Colombia 2025
# ──────────────────────────────────────────────────────────────────────────────
DATOS_ARL = [
    {
        'codigo': 'ARL-91', 'codigo_pila': '14-91', 'nit': '860011153-6',
        'nombre': 'Positiva Compañía de Seguros S.A.',
        'nombre_corto': 'Positiva', 'tipo': 'PUBLICA',
    },
    {
        'codigo': 'ARL-29', 'codigo_pila': '14-29', 'nit': '800232311-6',
        'nombre': 'Seguros de Riesgos Laborales Suramericana S.A. - ARL Sura',
        'nombre_corto': 'ARL Sura', 'tipo': 'PRIVADA',
    },
    {
        'codigo': 'ARL-23', 'codigo_pila': '14-23', 'nit': '860002184-6',
        'nombre': 'Colmena Seguros - Administradora de Riesgos Laborales',
        'nombre_corto': 'Colmena ARL', 'tipo': 'PRIVADA',
    },
    {
        'codigo': 'ARL-57', 'codigo_pila': '14-57', 'nit': '800250119-3',
        'nombre': 'Liberty Seguros de Vida S.A. - ARL',
        'nombre_corto': 'Liberty ARL', 'tipo': 'PRIVADA',
    },
    {
        'codigo': 'ARL-72', 'codigo_pila': '14-72', 'nit': '860503617-3',
        'nombre': 'La Equidad Seguros Organismo Cooperativo - ARL',
        'nombre_corto': 'La Equidad ARL', 'tipo': 'PRIVADA',
    },
    {
        'codigo': 'ARL-81', 'codigo_pila': '14-81', 'nit': '800247954-1',
        'nombre': 'AXA Colpatria Seguros - Administradora de Riesgos Laborales',
        'nombre_corto': 'AXA Colpatria ARL', 'tipo': 'PRIVADA',
    },
    {
        'codigo': 'ARL-21', 'codigo_pila': '14-21', 'nit': '860002184-6',
        'nombre': 'Compañía de Seguros Bolívar S.A. - ARL',
        'nombre_corto': 'Seguros Bolívar ARL', 'tipo': 'PRIVADA',
    },
]


class Command(BaseCommand):
    help = 'Carga datos oficiales Colombia 2025 de entidades de seguridad social (idempotente)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--solo',
            choices=['eps', 'afp', 'cesantias', 'cajas', 'arl'],
            help='Cargar solo una categoría específica',
        )
        parser.add_argument(
            '--limpiar',
            action='store_true',
            help='Eliminar registros existentes antes de insertar (¡cuidado en producción!)',
        )

    def handle(self, *args, **options):
        solo = options.get('solo')
        limpiar = options.get('limpiar', False)

        categorias = {
            'eps': (EPS, DATOS_EPS, 'EPS'),
            'afp': (FondoPension, DATOS_AFP, 'AFP (Fondos de Pensión)'),
            'cesantias': (FondoCesantias, DATOS_FONDOS_CESANTIAS, 'Fondos de Cesantías'),
            'cajas': (CajaCompensacion, DATOS_CAJAS_COMPENSACION, 'Cajas de Compensación'),
            'arl': (ARL, DATOS_ARL, 'ARL'),
        }

        categorias_a_cargar = (
            {solo: categorias[solo]}
            if solo and solo in categorias
            else categorias
        )

        total_creados = 0
        total_actualizados = 0

        with transaction.atomic():
            for key, (modelo, datos, label) in categorias_a_cargar.items():
                if limpiar:
                    count_eliminados = modelo.objects.all().count()
                    modelo.objects.all().delete()
                    self.stdout.write(
                        self.style.WARNING(f'  ⚠️  {label}: eliminados {count_eliminados} registros')
                    )

                creados = 0
                actualizados = 0

                for item in datos:
                    lookup = {'codigo': item['codigo']}
                    defaults = {k: v for k, v in item.items() if k != 'codigo'}
                    defaults['is_active'] = True

                    _, created = modelo.objects.update_or_create(
                        **lookup,
                        defaults=defaults,
                    )
                    if created:
                        creados += 1
                    else:
                        actualizados += 1

                total_creados += creados
                total_actualizados += actualizados

                self.stdout.write(
                    self.style.SUCCESS(
                        f'  [OK] {label}: {creados} creados, {actualizados} actualizados'
                        f'  (total: {len(datos)})'
                    )
                )

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'[COMPLETADO] Carga completada: {total_creados} creados, {total_actualizados} actualizados'
            )
        )
        self.stdout.write('')
        self.stdout.write('   Resumen por departamento (Cajas de Compensación):')
        self.stdout.write('   * Nariño (52): Comfamiliar Nariño (CCF52)')
        self.stdout.write('   EPS principal en Nariño: Emssanar (EPSS41)')
