"""
Management command: seed_parametros_anuales — DEPRECADO

Este comando fue eliminado. Los parámetros de nómina son responsabilidad
de cada empresa y deben ser ingresados por el Administrador General al
iniciar cada vigencia, desde:

    Configuración → Parámetros de Nómina → Nueva Vigencia

Modelo: ParametroNomina (por empresa + vigencia)
Endpoint: POST /api/nomina/configuracion/parametros/
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'DEPRECADO. Los parámetros de nómina deben configurarse por empresa en la aplicación.'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.ERROR(
                'Este comando fue eliminado.\n\n'
                'Los parámetros de nómina NO se pre-cargan automáticamente.\n'
                'Cada empresa debe configurarlos al iniciar su vigencia desde:\n'
                '  Configuración → Parámetros de Nómina → Nueva Vigencia\n'
            )
        )
