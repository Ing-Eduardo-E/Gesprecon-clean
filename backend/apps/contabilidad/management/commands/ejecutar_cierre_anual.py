"""
Comando de gestión para ejecutar el cierre anual contable
"""

from django.core.management.base import BaseCommand, CommandError
from apps.comun.models import Empresa
from apps.contabilidad.domain.services.cierre_anual_service import CierreAnualService
from datetime import datetime


class Command(BaseCommand):
    help = 'Ejecuta el cierre contable anual según Decreto 1693/2023'

    def add_arguments(self, parser):
        parser.add_argument(
            '--vigencia',
            type=int,
            help='Año de la vigencia a cerrar (ej: 2024)'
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
        parser.add_argument(
            '--validar-solo',
            action='store_true',
            help='Solo validar sin ejecutar el cierre'
        )

    def handle(self, *args, **options):
        vigencia = options.get('vigencia')
        empresa_id = options.get('empresa')
        todas = options.get('todas')
        validar_solo = options.get('validar_solo')

        # Validar vigencia
        if not vigencia:
            vigencia = datetime.now().year - 1
            self.stdout.write(
                self.style.WARNING(f"Usando vigencia por defecto: {vigencia} (año anterior)")
            )

        # Validar que no se cierre el año actual
        if vigencia >= datetime.now().year:
            raise CommandError(
                f'No se puede cerrar la vigencia {vigencia}. '
                f'Solo se pueden cerrar vigencias anteriores.'
            )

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
            self.stdout.write(f"\n{'='*70}")
            self.stdout.write(f"CIERRE ANUAL - {empresa.nombre}")
            self.stdout.write(f"Vigencia: {vigencia}")
            self.stdout.write(f"{'='*70}")
            
            try:
                # Validar pre-cierre
                self.stdout.write("\n1. VALIDACIONES PRE-CIERRE")
                self.stdout.write("-" * 70)
                validaciones = CierreAnualService.validar_pre_cierre_anual(empresa, vigencia)
                
                for nombre, resultado in validaciones.items():
                    estado = '✓' if resultado else '✗'
                    estilo = self.style.SUCCESS if resultado else self.style.ERROR
                    self.stdout.write(estilo(f"   {estado} {nombre}"))
                
                if not all(validaciones.values()):
                    self.stdout.write(
                        self.style.ERROR(
                            '\n✗ VALIDACIONES FALLARON\n'
                            'Corrija los errores antes de ejecutar el cierre.'
                        )
                    )
                    total_fallidos += 1
                    continue
                
                self.stdout.write(self.style.SUCCESS('\n✓ Todas las validaciones pasaron'))
                
                # Si es solo validación, continuar
                if validar_solo:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'\n✓ Empresa {empresa.nombre} está lista para cierre'
                        )
                    )
                    total_exitosos += 1
                    continue
                
                # Confirmar antes de ejecutar
                self.stdout.write(
                    self.style.WARNING(
                        f'\n⚠️  ADVERTENCIA: Se ejecutará el cierre anual de {vigencia}'
                    )
                )
                self.stdout.write('   Este proceso:')
                self.stdout.write('   • Cerrará todas las cuentas de ingresos y gastos')
                self.stdout.write('   • Determinará el resultado del ejercicio')
                self.stdout.write('   • Trasladará el resultado al patrimonio')
                self.stdout.write(f'   • Generará el asiento de apertura de {vigencia + 1}')
                
                # Ejecutar cierre
                self.stdout.write("\n2. EJECUTANDO CIERRE ANUAL")
                self.stdout.write("-" * 70)
                
                resultado = CierreAnualService.ejecutar_cierre_anual_completo(empresa, vigencia)
                
                if resultado['success']:
                    self.stdout.write(self.style.SUCCESS('\n✓ CIERRE EJECUTADO EXITOSAMENTE\n'))
                    
                    # Mostrar resumen
                    self.stdout.write("3. RESUMEN DEL CIERRE")
                    self.stdout.write("-" * 70)
                    
                    res = resultado['resultado']
                    totales = resultado['totales']
                    comps = resultado['comprobantes']
                    
                    self.stdout.write(f"   • Total Ingresos Cerrados: ${totales['ingresos']:,.2f}")
                    self.stdout.write(f"   • Total Gastos Cerrados: ${totales['gastos']:,.2f}")
                    self.stdout.write(f"   • Resultado del Ejercicio: {res['tipo']}")
                    
                    if res['tipo'] == 'UTILIDAD':
                        self.stdout.write(
                            self.style.SUCCESS(f"   • Monto: ${res['valor']:,.2f}")
                        )
                    else:
                        self.stdout.write(
                            self.style.ERROR(f"   • Monto: ${res['valor']:,.2f}")
                        )
                    
                    self.stdout.write(f"\n   Comprobantes Generados:")
                    self.stdout.write(f"   • Cierre Ingresos: {comps['cierre_ingresos']}")
                    self.stdout.write(f"   • Cierre Gastos: {comps['cierre_gastos']}")
                    self.stdout.write(f"   • Traslado Resultado: {comps['traslado_resultado']}")
                    self.stdout.write(f"   • Apertura {vigencia + 1}: {comps['apertura']}")
                    
                    total_exitosos += 1
                else:
                    self.stdout.write(
                        self.style.ERROR(f'\n✗ Error: {resultado.get("message", "Error desconocido")}')
                    )
                    total_fallidos += 1
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'\n✗ Error inesperado: {str(e)}')
                )
                import traceback
                self.stdout.write(traceback.format_exc())
                total_fallidos += 1

        # Resumen final
        self.stdout.write(f"\n{'='*70}")
        if validar_solo:
            self.stdout.write(
                self.style.SUCCESS(f'✓ Empresas validadas exitosamente: {total_exitosos}')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(f'✓ Cierres ejecutados exitosamente: {total_exitosos}')
            )
        
        if total_fallidos > 0:
            self.stdout.write(self.style.ERROR(f'✗ Empresas con errores: {total_fallidos}'))
        self.stdout.write(f"{'='*70}\n")
