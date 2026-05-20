"""
Comando de gestión para generar informes trimestrales
"""

from django.core.management.base import BaseCommand, CommandError
from apps.comun.models import Empresa
from apps.contabilidad.domain.services.informes_trimestrales_service import InformesTrimestralesService
from datetime import datetime


class Command(BaseCommand):
    help = 'Genera informes financieros trimestrales según Resolución 356/2022'

    def add_arguments(self, parser):
        parser.add_argument(
            '--trimestre',
            type=int,
            choices=[1, 2, 3],
            help='Trimestre a procesar (1=Marzo, 2=Junio, 3=Septiembre)'
        )
        parser.add_argument(
            '--vigencia',
            type=int,
            help='Año de la vigencia (ej: 2024)'
        )
        parser.add_argument(
            '--empresa',
            type=int,
            help='ID de la empresa'
        )
        parser.add_argument(
            '--todas',
            action='store_true',
            help='Procesar todas las empresas activas'
        )

    def handle(self, *args, **options):
        trimestre = options.get('trimestre')
        vigencia = options.get('vigencia')
        empresa_id = options.get('empresa')
        todas = options.get('todas')

        # Validar trimestre
        if not trimestre:
            # Calcular trimestre actual
            mes_actual = datetime.now().month
            if mes_actual <= 3:
                trimestre = 1
            elif mes_actual <= 6:
                trimestre = 2
            elif mes_actual <= 9:
                trimestre = 3
            else:
                raise CommandError('No se pueden generar informes del trimestre 4. Use el comando de cierre anual.')
            
            self.stdout.write(f"Usando trimestre por defecto: {trimestre}")

        # Validar vigencia
        if not vigencia:
            vigencia = datetime.now().year
            self.stdout.write(f"Usando vigencia por defecto: {vigencia}")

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
        total_exitosos = 0
        total_fallidos = 0

        for empresa in empresas:
            self.stdout.write(f"\n{'='*60}")
            self.stdout.write(f"Procesando: {empresa.nombre}")
            self.stdout.write(f"Trimestre: {trimestre} | Vigencia: {vigencia}")
            self.stdout.write(f"{'='*60}")
            
            try:
                # Validar período
                self.stdout.write("1. Validando período...")
                validaciones = InformesTrimestralesService.validar_periodo_trimestral(
                    empresa, trimestre, vigencia
                )
                
                for nombre, resultado in validaciones.items():
                    estado = '✓' if resultado else '✗'
                    self.stdout.write(f"   {estado} {nombre}")
                
                if not all(validaciones.values()):
                    self.stdout.write(
                        self.style.ERROR('  ✗ Validaciones fallaron. Corrija los errores antes de continuar.')
                    )
                    total_fallidos += 1
                    continue
                
                # Generar informes
                self.stdout.write("\n2. Generando informes...")
                resultado = InformesTrimestralesService.generar_paquete_informes_trimestrales(
                    empresa, trimestre, vigencia
                )
                
                if resultado['success']:
                    self.stdout.write(self.style.SUCCESS('\n✓ Informes generados exitosamente'))
                    
                    # Mostrar resumen
                    self.stdout.write("\n3. Resumen:")
                    balance = resultado['estado_situacion_financiera']
                    resultados = resultado['estado_resultados']
                    
                    self.stdout.write(f"   • Total Activos: ${balance['activos']['total']:,.2f}")
                    self.stdout.write(f"   • Total Pasivos: ${balance['pasivos']['total']:,.2f}")
                    self.stdout.write(f"   • Total Patrimonio: ${balance['patrimonio']['total']:,.2f}")
                    self.stdout.write(f"   • Total Ingresos: ${resultados['ingresos']['total']:,.2f}")
                    self.stdout.write(f"   • Total Gastos: ${resultados['gastos']['total']:,.2f}")
                    self.stdout.write(f"   • Resultado Neto: ${resultados['resultado_neto']:,.2f}")
                    
                    total_exitosos += 1
                else:
                    self.stdout.write(
                        self.style.ERROR(f'  ✗ Error: {resultado.get("message", "Error desconocido")}')
                    )
                    total_fallidos += 1
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'  ✗ Error inesperado: {str(e)}')
                )
                total_fallidos += 1

        # Resumen final
        self.stdout.write(f"\n{'='*60}")
        self.stdout.write(self.style.SUCCESS(f'✓ Empresas procesadas exitosamente: {total_exitosos}'))
        if total_fallidos > 0:
            self.stdout.write(self.style.ERROR(f'✗ Empresas con errores: {total_fallidos}'))
        self.stdout.write(f"{'='*60}\n")
