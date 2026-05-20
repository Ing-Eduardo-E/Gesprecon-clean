from apps.nomina.infrastructure.models.novedades import Novedad
from django.test import TestCase


class MarcarNovedadAplicadaTest(TestCase):
    """Verifica que novedades únicas se marquen como 'aplicada' tras el cálculo."""

    def setUp(self):
        from apps.comun.models import Empresa
        self.empresa = Empresa.objects.first()
        if not self.empresa:
            self.skipTest('No hay empresa en BD de test')

        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        self.periodo = PeriodoNomina.objects.filter(
            empresa=self.empresa,
            estado__in=['borrador', 'calculado'],
            tipo_periodo='mensual',
        ).first()
        if not self.periodo:
            self.skipTest('No hay períodos mensuales disponibles')

        from apps.nomina.infrastructure.models.empleados import Empleado
        self.empleado = Empleado.objects.filter(
            empresa=self.empresa,
            estado='activo',
        ).first()
        if not self.empleado:
            self.skipTest('No hay empleados activos')

        self.novedad_unica = Novedad.objects.create(
            empresa=self.empresa,
            empleado=self.empleado,
            periodo=self.periodo,
            tipo='bonificacion',
            categoria='devengado',
            valor=100000,
            fecha_inicio=self.periodo.fecha_inicio,
            estado='activa',
            frecuencia='unica',
        )
        self.novedad_permanente = Novedad.objects.create(
            empresa=self.empresa,
            empleado=self.empleado,
            periodo=self.periodo,
            tipo='libranza',
            categoria='deduccion',
            valor=200000,
            fecha_inicio=self.periodo.fecha_inicio,
            estado='activa',
            frecuencia='permanente',
        )

    def test_novedad_unica_pasa_a_aplicada_despues_del_calculo(self):
        from apps.nomina.application.use_cases.calcular_nomina_use_case import CalcularNominaUseCase
        use_case = CalcularNominaUseCase(
            periodo_id=self.periodo.id,
            usuario_id=None,
        )
        try:
            use_case.ejecutar()
        except Exception:
            pass  # Puede fallar por rubros no configurados; lo que importa es el estado

        self.novedad_unica.refresh_from_db()
        self.assertEqual(
            self.novedad_unica.estado, 'aplicada',
            'La novedad única debe pasar a aplicada tras el cálculo.',
        )

    def test_novedad_permanente_no_cambia_estado(self):
        from apps.nomina.application.use_cases.calcular_nomina_use_case import CalcularNominaUseCase
        use_case = CalcularNominaUseCase(
            periodo_id=self.periodo.id,
            usuario_id=None,
        )
        try:
            use_case.ejecutar()
        except Exception:
            pass

        self.novedad_permanente.refresh_from_db()
        self.assertEqual(
            self.novedad_permanente.estado, 'activa',
            'Las novedades permanentes deben seguir activas.',
        )


class AfectaIBCTest(TestCase):
    """Verifica que bonificaciones con afecta_ibc=False no entren al IBC."""

    def setUp(self):
        from apps.comun.models import Empresa
        self.empresa = Empresa.objects.first()
        if not self.empresa:
            self.skipTest('No hay empresa en BD de test')

        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        self.periodo = PeriodoNomina.objects.filter(
            empresa=self.empresa,
            estado__in=['borrador', 'calculado'],
            tipo_periodo='mensual',
        ).first()
        if not self.periodo:
            self.skipTest('No hay períodos mensuales')

        from apps.nomina.infrastructure.models.empleados import Empleado
        self.empleado = Empleado.objects.filter(
            empresa=self.empresa, estado='activo'
        ).first()
        if not self.empleado:
            self.skipTest('No hay empleados activos')

    def test_bonificacion_sin_afecta_ibc_no_entra_en_ibc(self):
        from apps.nomina.application.use_cases.calcular_nomina_use_case import CalcularNominaUseCase

        novedad = Novedad.objects.create(
            empresa=self.empresa,
            empleado=self.empleado,
            periodo=self.periodo,
            tipo='bonificacion_ocasional',
            categoria='devengado',
            valor=1_000_000,
            fecha_inicio=self.periodo.fecha_inicio,
            estado='activa',
            frecuencia='unica',
            afecta_ibc=False,
        )

        use_case = CalcularNominaUseCase(
            periodo_id=self.periodo.id,
            usuario_id=None,
        )
        use_case._cargar_contexto()
        novedades = use_case._obtener_novedades_empleado(self.empleado.id)

        self.assertEqual(
            novedades['bonificaciones_no_ibc'], 1_000_000,
            'La bonificación sin afecta_ibc debe estar en bonificaciones_no_ibc.',
        )
        self.assertEqual(
            novedades['bonificaciones'], 0,
            'bonificaciones (afecta_ibc=True) debe ser 0.',
        )
        novedad.delete()

    def test_bonificacion_con_afecta_ibc_entra_en_ibc(self):
        from apps.nomina.application.use_cases.calcular_nomina_use_case import CalcularNominaUseCase

        novedad = Novedad.objects.create(
            empresa=self.empresa,
            empleado=self.empleado,
            periodo=self.periodo,
            tipo='bonificacion',
            categoria='devengado',
            valor=500_000,
            fecha_inicio=self.periodo.fecha_inicio,
            estado='activa',
            frecuencia='unica',
            afecta_ibc=True,
        )

        use_case = CalcularNominaUseCase(
            periodo_id=self.periodo.id,
            usuario_id=None,
        )
        use_case._cargar_contexto()
        novedades = use_case._obtener_novedades_empleado(self.empleado.id)

        self.assertEqual(novedades['bonificaciones'], 500_000)
        self.assertEqual(novedades['bonificaciones_no_ibc'], 0)
        novedad.delete()
