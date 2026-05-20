"""
Management Command: Recalcular Presupuesto Actual de Rubros
Corrige los campos presupuesto_actual y disponible basándose en modificaciones ejecutadas
"""
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal


class Command(BaseCommand):
    help = "Recalcula presupuesto_actual y disponible de rubros basándose en modificaciones ejecutadas"

    def add_arguments(self, parser):
        parser.add_argument(
            '--empresa-id',
            type=int,
            help='ID de la empresa a procesar (procesa todas si no se especifica)'
        )
        parser.add_argument(
            '--vigencia',
            type=int,
            help='Vigencia fiscal a procesar (procesa todas si no se especifica)'
        )
        parser.add_argument(
            '--rubro-id',
            type=int,
            help='ID del rubro específico a procesar'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simula la ejecución sin guardar cambios'
        )

    def handle(self, *args, **options):
        empresa_id = options.get('empresa_id')
        vigencia = options.get('vigencia')
        rubro_id = options.get('rubro_id')
        dry_run = options.get('dry_run')

        self.stdout.write('=' * 80)
        self.stdout.write(self.style.SUCCESS('RECÁLCULO DE PRESUPUESTO ACTUAL DE RUBROS'))
        self.stdout.write('=' * 80)

        if dry_run:
            self.stdout.write(self.style.WARNING('\n⚠️  MODO DRY-RUN: No se guardarán cambios\n'))

        # Construir queryset
        queryset = RubroPresupuestal.objects.all()

        if rubro_id:
            queryset = queryset.filter(id=rubro_id)
        if empresa_id:
            queryset = queryset.filter(empresa_id=empresa_id)
        if vigencia:
            queryset = queryset.filter(vigencia=vigencia)

        total_rubros = queryset.count()
        self.stdout.write(f'\nRubros a procesar: {total_rubros}\n')

        rubros_corregidos = 0
        total_diferencia_actual = Decimal('0')
        total_diferencia_disponible = Decimal('0')
        errores = []

        with transaction.atomic():
            for i, rubro in enumerate(queryset, 1):
                try:
                    # Calcular presupuesto modificado basado en detalles EJECUTADOS
                    detalles = DetalleModificacionPresupuestal.objects.filter(
                        rubro=rubro,
                        solicitud__estado='EJECUTADO'
                    )

                    aumentos = Decimal('0')
                    disminuciones = Decimal('0')
                    creditos = Decimal('0')
                    contracreditos = Decimal('0')

                    for detalle in detalles:
                        if detalle.tipo_movimiento == 'AUMENTO':
                            aumentos += detalle.monto
                        elif detalle.tipo_movimiento == 'DISMINUCION':
                            disminuciones += detalle.monto
                        elif detalle.tipo_movimiento == 'CREDITO':
                            creditos += detalle.monto
                        elif detalle.tipo_movimiento == 'CONTRACREDITO':
                            contracreditos += detalle.monto

                    # Calcular presupuesto modificado correcto
                    presupuesto_modificado = (
                        (rubro.presupuesto_inicial or Decimal('0')) +
                        aumentos -
                        disminuciones +
                        creditos -
                        contracreditos
                    )

                    disponible_correcto = presupuesto_modificado - rubro.ejecutado

                    # Calcular diferencias
                    diff_actual = rubro.presupuesto_actual - presupuesto_modificado
                    diff_disponible = rubro.disponible - disponible_correcto

                    # Si hay diferencias, corregir
                    if abs(diff_actual) > Decimal('0.01') or abs(diff_disponible) > Decimal('0.01'):
                        self.stdout.write(
                            f'\n[{i}/{total_rubros}] {self.style.WARNING("⚠️  Corrigiendo")} '
                            f'{rubro.codigo_completo}'
                        )
                        self.stdout.write(f'  Nombre: {rubro.nombre_cuenta[:50]}')
                        self.stdout.write(
                            f'  Presupuesto actual: '
                            f'{self.style.ERROR(f"${rubro.presupuesto_actual:,.2f}")} → '
                            f'{self.style.SUCCESS(f"${presupuesto_modificado:,.2f}")} '
                            f'(Diff: ${diff_actual:,.2f})'
                        )
                        self.stdout.write(
                            f'  Disponible: '
                            f'{self.style.ERROR(f"${rubro.disponible:,.2f}")} → '
                            f'{self.style.SUCCESS(f"${disponible_correcto:,.2f}")} '
                            f'(Diff: ${diff_disponible:,.2f})'
                        )

                        if not dry_run:
                            rubro.presupuesto_actual = presupuesto_modificado
                            rubro.disponible = disponible_correcto
                            rubro.save(update_fields=['presupuesto_actual', 'disponible', 'updated_at'])

                        rubros_corregidos += 1
                        total_diferencia_actual += diff_actual
                        total_diferencia_disponible += diff_disponible

                except Exception as e:
                    error_msg = f'Error en rubro {rubro.id} ({rubro.codigo_completo}): {str(e)}'
                    self.stdout.write(self.style.ERROR(f'\n❌ {error_msg}'))
                    errores.append(error_msg)

            # Si es dry-run, hacer rollback
            if dry_run:
                transaction.set_rollback(True)

        # Resumen
        self.stdout.write('\n' + '=' * 80)
        self.stdout.write(self.style.SUCCESS('RESUMEN'))
        self.stdout.write('=' * 80)
        self.stdout.write(f'Rubros procesados:    {total_rubros}')
        self.stdout.write(f'Rubros corregidos:    {rubros_corregidos}')
        self.stdout.write(f'Rubros sin cambios:   {total_rubros - rubros_corregidos}')
        self.stdout.write(f'Errores:              {len(errores)}')
        
        if rubros_corregidos > 0:
            self.stdout.write(f'\nDiferencia total presupuesto_actual:  ${total_diferencia_actual:,.2f}')
            self.stdout.write(f'Diferencia total disponible:          ${total_diferencia_disponible:,.2f}')

        if errores:
            self.stdout.write(f'\n{self.style.ERROR("ERRORES ENCONTRADOS:")}')
            for error in errores:
                self.stdout.write(f'  - {error}')

        if dry_run:
            self.stdout.write(f'\n{self.style.WARNING("⚠️  DRY-RUN: No se guardaron cambios")}')
        else:
            self.stdout.write(f'\n{self.style.SUCCESS("✅ RECÁLCULO COMPLETADO")}')

        self.stdout.write('=' * 80)
