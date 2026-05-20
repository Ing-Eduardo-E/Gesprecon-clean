"""
Management command para probar el flujo completo de integración nómina → presupuestal.

Usa datos REALES de la BD:  toma un período en estado 'calculado' y ejecuta:
  1. generar_cdp_y_rp()  →  verifica CDPs y RPs creados
  2. generar_op_y_pp()   →  verifica OPs y PPs creados
  3. anular_documentos() →  verifica que todo quede anulado/limpio

Al final, el período vuelve a su estado original (calculado, sin documentos).

Uso:
  python manage.py probar_integracion_presupuestal --periodo-id 14
  python manage.py probar_integracion_presupuestal  # busca automáticamente uno válido
"""
from apps.nomina.application.services.integracion_presupuestal_service import (
    IntegracionPresupuestalNominaService,
)
from apps.nomina.infrastructure.models.configuracion_rubros import ConfiguracionRubroNomina
from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from apps.presupuestal.infrastructure.models import (
    RegistroPresupuestal as RP,
)
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Prueba el flujo completo de integración nómina → presupuestal con datos reales'

    def add_arguments(self, parser):
        parser.add_argument(
            '--periodo-id', type=int, default=None,
            help='ID del período a usar. Si no se indica, busca uno en estado calculado.',
        )

    def handle(self, *args, **options):
        periodo = self._obtener_periodo(options['periodo_id'])
        usuario = self._obtener_usuario(periodo)

        self.stdout.write(self.style.HTTP_INFO(
            f'\n{"=" * 70}\n'
            f'  PRUEBA DE INTEGRACIÓN NÓMINA → PRESUPUESTAL\n'
            f'{"=" * 70}\n'
            f'  Período:  {periodo.codigo} (ID={periodo.id})\n'
            f'  Empresa:  {periodo.empresa.nombre}\n'
            f'  Tipo:     {periodo.empresa.tipo}\n'
            f'  Vigencia: {periodo.anio}\n'
            f'  Estado:   {periodo.estado}\n'
            f'  Empleados en nómina: {NominaEmpleado.objects.filter(periodo=periodo).count()}\n'
            f'  Config rubros: {ConfiguracionRubroNomina.objects.filter(empresa=periodo.empresa, vigencia=periodo.anio).count()}\n'
            f'{"=" * 70}\n'
        ))

        servicio = IntegracionPresupuestalNominaService()
        ok = True

        # ─── PASO 1: generar_cdp_y_rp ───────────────────────────────────
        ok = self._paso_generar_cdp_rp(servicio, periodo, usuario) and ok

        # ─── PASO 2: generar_op_y_pp ────────────────────────────────────
        if ok:
            ok = self._paso_generar_op_pp(servicio, periodo, usuario) and ok

        # ─── PASO 3: anular_documentos ──────────────────────────────────
        if ok:
            ok = self._paso_anular_documentos(servicio, periodo, usuario) and ok

        # ─── RESULTADO FINAL ────────────────────────────────────────────
        self.stdout.write('')
        if ok:
            self.stdout.write(self.style.SUCCESS(
                '✅  PRUEBA COMPLETA: Los 3 pasos del flujo funcionaron correctamente.\n'
                '    El período quedó limpio (sin documentos presupuestales).'
            ))
        else:
            self.stdout.write(self.style.ERROR(
                '❌  PRUEBA FALLIDA: Revisa los errores arriba.'
            ))

    # ──────────────────────────────────────────────────────────────────────────
    #  PASOS
    # ──────────────────────────────────────────────────────────────────────────

    def _paso_generar_cdp_rp(self, servicio, periodo, usuario) -> bool:
        self.stdout.write(self.style.MIGRATE_HEADING('\n── PASO 1: generar_cdp_y_rp() ──'))
        try:
            resultado = servicio.generar_cdp_y_rp(periodo, usuario)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ✗ ERROR: {e}'))
            return False

        cdps = resultado.cdps
        rps = resultado.rps

        self.stdout.write(f'  CDPs creados: {len(cdps)}')
        for cdp in cdps:
            cdp.refresh_from_db()
            self.stdout.write(
                f'    • CDP #{cdp.numero_cdp}  estado={cdp.estado}  '
                f'valor={cdp.valor_total:,.0f}  detalles={cdp.detalles.count()}'
            )

        self.stdout.write(f'  RPs creados: {len(rps)}')
        for rp in rps:
            rp.refresh_from_db()
            self.stdout.write(
                f'    • RP #{rp.numero_rp}  estado={rp.estado}  '
                f'valor={rp.valor_cdp_total:,.0f}  cdps_vinculados={rp.cdps.count()}'
            )

        if resultado.advertencias:
            self.stdout.write(self.style.WARNING(f'  Advertencias: {resultado.advertencias}'))

        # Validaciones
        errores = []
        if not cdps:
            errores.append('No se crearon CDPs')
        if not rps:
            errores.append('No se crearon RPs')
        for cdp in cdps:
            if cdp.estado != 'CERTIFICADO':
                errores.append(f'CDP #{cdp.numero_cdp} no quedó CERTIFICADO (estado={cdp.estado})')
        for rp in rps:
            if rp.estado != 'EXPEDIDO':
                errores.append(f'RP #{rp.numero_rp} no quedó EXPEDIDO (estado={rp.estado})')

        if errores:
            for e in errores:
                self.stdout.write(self.style.ERROR(f'  ✗ {e}'))
            return False

        self.stdout.write(self.style.SUCCESS('  ✓ PASO 1 OK'))
        return True

    def _paso_generar_op_pp(self, servicio, periodo, usuario) -> bool:
        self.stdout.write(self.style.MIGRATE_HEADING('\n── PASO 2: generar_op_y_pp() ──'))
        try:
            resultado = servicio.generar_op_y_pp(periodo, usuario)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ✗ ERROR: {e}'))
            return False

        ops = resultado.ops
        pps = resultado.pps

        self.stdout.write(f'  OPs creadas: {len(ops)}')
        for op in ops:
            op.refresh_from_db()
            self.stdout.write(
                f'    • OP #{op.numero_op}  estado={op.estado}  '
                f'valor={op.valor_total:,.0f}  rubros={op.detalles_rubro.count()}'
            )

        self.stdout.write(f'  PPs creados: {len(pps)}')
        for pp in pps:
            pp.refresh_from_db()
            self.stdout.write(
                f'    • PP #{pp.numero_pp}  estado={pp.estado}  '
                f'valor={pp.valor_pago:,.0f}'
            )

        if resultado.advertencias:
            self.stdout.write(self.style.WARNING(f'  Advertencias: {resultado.advertencias}'))

        errores = []
        if not ops:
            errores.append('No se crearon OPs')
        if not pps:
            errores.append('No se crearon PPs')

        if errores:
            for e in errores:
                self.stdout.write(self.style.ERROR(f'  ✗ {e}'))
            return False

        self.stdout.write(self.style.SUCCESS('  ✓ PASO 2 OK'))
        return True

    def _paso_anular_documentos(self, servicio, periodo, usuario) -> bool:
        self.stdout.write(self.style.MIGRATE_HEADING('\n── PASO 3: anular_documentos() ──'))
        try:
            mensajes = servicio.anular_documentos(periodo, usuario)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ✗ ERROR: {e}'))
            return False

        for msg in mensajes:
            self.stdout.write(f'    {msg}')

        # Verificar que no queden documentos activos
        rps_activos = RP.objects.filter(
            periodo_nomina=periodo,
        ).exclude(estado='ANULADO').count()

        periodo.refresh_from_db()
        errores = []
        if rps_activos > 0:
            errores.append(f'Quedan {rps_activos} RPs no anulados')
        if periodo.cdp_nomina_id is not None:
            errores.append(f'El período aún tiene cdp_nomina={periodo.cdp_nomina_id}')

        if errores:
            for e in errores:
                self.stdout.write(self.style.ERROR(f'  ✗ {e}'))
            return False

        self.stdout.write(self.style.SUCCESS('  ✓ PASO 3 OK'))
        return True

    # ──────────────────────────────────────────────────────────────────────────
    #  HELPERS
    # ──────────────────────────────────────────────────────────────────────────

    def _obtener_periodo(self, periodo_id):
        if periodo_id:
            try:
                p = PeriodoNomina.objects.select_related('empresa').get(id=periodo_id)
            except PeriodoNomina.DoesNotExist:
                raise CommandError(f'No existe el período con ID={periodo_id}')
            if p.estado != 'calculado':
                raise CommandError(
                    f'El período {p.codigo} está en estado "{p.estado}". '
                    f'Se necesita un período en estado "calculado".'
                )
            return p

        # Buscar automáticamente
        p = (
            PeriodoNomina.objects
            .select_related('empresa')
            .filter(estado='calculado')
            .order_by('-id')
            .first()
        )
        if not p:
            raise CommandError(
                'No hay períodos en estado "calculado". '
                'Primero calcula una nómina desde el frontend o usa seed_nomina_2025.'
            )
        return p

    def _obtener_usuario(self, periodo):
        from apps.autenticacion.models import Usuario
        usuario = (
            Usuario.objects
            .filter(empresa=periodo.empresa, is_active=True)
            .first()
        )
        if not usuario:
            raise CommandError(
                f'No hay usuarios activos en la empresa {periodo.empresa.nombre}'
            )
        return usuario
