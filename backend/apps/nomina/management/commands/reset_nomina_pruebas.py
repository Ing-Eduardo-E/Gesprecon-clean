"""
Management command: reset_nomina_pruebas
========================================
Elimina TODOS los registros de periodos de nomina, documentos
presupuestales asociados y comprobantes de egreso generados durante
las pruebas, luego recalcula los saldos de rubros.

USO (solo en desarrollo):
    python manage.py reset_nomina_pruebas
    python manage.py reset_nomina_pruebas --confirmar   # sin prompt interactivo
"""
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = 'Elimina periodos de nomina de prueba y revierte saldos presupuestales'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirmar',
            action='store_true',
            help='Ejecutar sin pedir confirmacion interactiva',
        )

    def handle(self, *args, **options):
        from apps.contabilidad.infrastructure.models.comprobante_egreso_nomina_model import (
            ComprobanteEgresoNomina,
        )
        from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
        from apps.nomina.infrastructure.models.novedades import Novedad
        from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
            CertificadoDisponibilidadPresupuestal as CDP,
        )
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal as OP
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal as PP
        from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal as RP
        from django.apps import apps
        DetalleEgresoNomina = apps.get_model('contabilidad', 'DetalleEgresoNomina')
        DetalleEmpleadoPILA = apps.get_model('contabilidad', 'DetalleEmpleadoPILA')
        ComprobantePagoPILA = apps.get_model('contabilidad', 'ComprobantePagoPILA')

        # ── 1. Identificar registros ligados a nomina ───────────────────
        periodo_ids = list(PeriodoNomina.objects.values_list('id', flat=True))
        if not periodo_ids:
            self.stdout.write(self.style.WARNING('No hay periodos de nomina. Nada que eliminar.'))
            return

        # RPs ligados a periodos de nomina
        rps_nomina = RP.objects.filter(periodo_nomina_id__in=periodo_ids)
        rp_ids = list(rps_nomina.values_list('id', flat=True))

        # CDPs: union de los M2M (periodos_nomina_cdp) y los cdps de los RPs
        cdp_ids = set()
        cdp_ids.update(CDP.objects.filter(periodos_nomina_cdp__id__in=periodo_ids).values_list('id', flat=True))
        for rp in rps_nomina.prefetch_related('cdps'):
            cdp_ids.update(rp.cdps.values_list('id', flat=True))
        cdps_nomina = CDP.objects.filter(id__in=list(cdp_ids))

        # OPs y PPs
        ops_nomina = OP.objects.filter(rp_id__in=rp_ids)
        op_ids = list(ops_nomina.values_list('id', flat=True))
        pps_nomina = PP.objects.filter(op_id__in=op_ids)

        # Comprobantes de egreso
        ces = ComprobanteEgresoNomina.objects.filter(periodo_nomina_id__in=periodo_ids)

        # Novedades de esos periodos (para resetear estado a activa si es unica)
        novedades = Novedad.objects.filter(periodo_id__in=periodo_ids)

        # ── 2. Mostrar resumen ──────────────────────────────────────────
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('== RESUMEN DE LO QUE SE VA A ELIMINAR =='))
        self.stdout.write(f'  Periodos de nomina        : {len(periodo_ids)}')
        self.stdout.write(f'  NominaEmpleado            : {NominaEmpleado.objects.filter(periodo_id__in=periodo_ids).count()}')
        self.stdout.write(f'  Novedades del periodo     : {novedades.count()} (se resetearan a activa)')
        self.stdout.write(f'  CDPs                      : {cdps_nomina.count()}')
        self.stdout.write(f'  RPs                       : {rps_nomina.count()}')
        self.stdout.write(f'  OPs                       : {ops_nomina.count()}')
        self.stdout.write(f'  PPs                       : {pps_nomina.count()}')
        self.stdout.write(f'  ComprobanteEgresoNomina   : {ces.count()}')
        ne_ids = list(NominaEmpleado.objects.filter(periodo_id__in=periodo_ids).values_list('id', flat=True))
        self.stdout.write(f'  DetalleEgresoNomina       : {DetalleEgresoNomina.objects.filter(nomina_empleado_id__in=ne_ids).count()}')
        self.stdout.write(f'  DetalleEmpleadoPILA       : {DetalleEmpleadoPILA.objects.filter(nomina_empleado_id__in=ne_ids).count()}')
        self.stdout.write(f'  ComprobantePagoPILA       : {ComprobantePagoPILA.objects.filter(periodo_nomina_id__in=periodo_ids).count()}')
        self.stdout.write('')

        if not options['confirmar']:
            respuesta = input('Confirmar eliminacion? (s/N): ').strip().lower()
            if respuesta != 's':
                self.stdout.write(self.style.WARNING('Operacion cancelada.'))
                return

        # ── 3. Ejecutar en transaccion ──────────────────────────────────
        with transaction.atomic():
            # Resetear novedades unicas aplicadas → activa (para poder reutilizarlas)
            n_novedades = novedades.filter(frecuencia='unica', estado='aplicada').update(estado='activa')
            self.stdout.write(f'  Novedades unica reseteadas a activa: {n_novedades}')

            # Orden de borrado: PP → CE → OP → RP → CDP → NominaEmpleado → PeriodoNomina
            n_pp = pps_nomina.count()
            pps_nomina.delete()
            self.stdout.write(f'  Eliminados {n_pp} PagoPresupuestal')

            n_ce = ces.count()
            ces.delete()
            self.stdout.write(f'  Eliminados {n_ce} ComprobanteEgresoNomina')

            n_op = ops_nomina.count()
            ops_nomina.delete()
            self.stdout.write(f'  Eliminados {n_op} ObligacionPresupuestal')

            n_rp = rps_nomina.count()
            rps_nomina.delete()
            self.stdout.write(f'  Eliminados {n_rp} RegistroPresupuestal')

            n_cdp = cdps_nomina.count()
            cdps_nomina.delete()
            self.stdout.write(f'  Eliminados {n_cdp} CertificadoDisponibilidadPresupuestal')

            # Detalles con PROTECT deben borrarse antes de NominaEmpleado
            ne_ids = list(NominaEmpleado.objects.filter(periodo_id__in=periodo_ids).values_list('id', flat=True))
            n_det_egreso = DetalleEgresoNomina.objects.filter(nomina_empleado_id__in=ne_ids).count()
            DetalleEgresoNomina.objects.filter(nomina_empleado_id__in=ne_ids).delete()
            self.stdout.write(f'  Eliminados {n_det_egreso} DetalleEgresoNomina')

            n_det_pila = DetalleEmpleadoPILA.objects.filter(nomina_empleado_id__in=ne_ids).count()
            DetalleEmpleadoPILA.objects.filter(nomina_empleado_id__in=ne_ids).delete()
            self.stdout.write(f'  Eliminados {n_det_pila} DetalleEmpleadoPILA')

            n_ne = NominaEmpleado.objects.filter(periodo_id__in=periodo_ids).count()
            NominaEmpleado.objects.filter(periodo_id__in=periodo_ids).delete()
            self.stdout.write(f'  Eliminados {n_ne} NominaEmpleado')

            n_pila = ComprobantePagoPILA.objects.filter(periodo_nomina_id__in=periodo_ids).count()
            ComprobantePagoPILA.objects.filter(periodo_nomina_id__in=periodo_ids).delete()
            self.stdout.write(f'  Eliminados {n_pila} ComprobantePagoPILA')

            n_p = PeriodoNomina.objects.filter(id__in=periodo_ids).count()
            PeriodoNomina.objects.filter(id__in=periodo_ids).delete()
            self.stdout.write(f'  Eliminados {n_p} PeriodoNomina')

        self.stdout.write(self.style.SUCCESS('Eliminacion completada.'))

        # ── 4. Recalcular saldos de rubros ──────────────────────────────
        self.stdout.write('')
        self.stdout.write('Recalculando saldos de rubros presupuestales...')
        from django.core.management import call_command
        call_command('recalcular_presupuesto_actual')
        self.stdout.write(self.style.SUCCESS('Saldos de rubros recalculados y restaurados.'))
