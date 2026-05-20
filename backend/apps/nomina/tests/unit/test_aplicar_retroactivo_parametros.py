"""
Tests de integración: AplicarRetroactivoUseCase actualiza ParametroNomina.

Ejecutar con:
    pytest backend/apps/nomina/tests/unit/test_aplicar_retroactivo_parametros.py -v
"""
from datetime import date
from decimal import Decimal

import pytest
from apps.nomina.application.use_cases.retroactivos_use_cases import (
    AplicarRetroactivoUseCase,
)
from apps.nomina.infrastructure.models.empleados import HistoricoSalario
from apps.nomina.infrastructure.models.nomina import PeriodoNomina
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from apps.nomina.infrastructure.models.retroactivos import (
    DetalleRetroactivo,
    SimulacionRetroactivo,
)
from apps.nomina.tests.factories import (
    crear_empleado,
    crear_empresa,
    crear_parametro_nomina,
    crear_vigencia_fiscal,
)

# ─── Helpers ────────────────────────────────────────────────────────────────

def _crear_parametros(empresa, anio: int = 2025) -> ParametroNomina:
    """ParametroNomina con valores reales para la empresa y año dados."""
    vigencia = crear_vigencia_fiscal(empresa, anio=anio)
    return crear_parametro_nomina(
        empresa=empresa,
        vigencia=vigencia,
        anio=anio,
        smlmv=Decimal('1423500'),
        auxilio_transporte=Decimal('200000'),
        subsidio_alimentacion=Decimal('93332'),
        auxilio_conectividad=Decimal('200000'),
        uvt=Decimal('49799'),
    )


def _crear_periodo(empresa, anio: int = 2025) -> PeriodoNomina:
    """Crea un PeriodoNomina en estado borrador para el año dado."""
    return PeriodoNomina.objects.create(
        empresa=empresa,
        tipo_periodo='mensual',
        anio=anio,
        mes=4,
        codigo=f'{anio}-04-M',
        fecha_inicio=date(anio, 4, 1),
        fecha_fin=date(anio, 4, 30),
        estado='borrador',
    )


def _crear_simulacion_aprobada(empresa, **kwargs) -> SimulacionRetroactivo:
    """Crea una SimulacionRetroactivo en estado APROBADO con un detalle de empleado."""
    defaults = dict(
        nombre='Retroactivo Decreto 2025',
        tipo_aumento='porcentaje_uniforme',
        porcentaje_aumento=Decimal('0.09'),
        fecha_desde=date(2025, 1, 1),
        fecha_hasta=date(2025, 3, 31),
        fecha_vigencia=date(2025, 4, 1),
        estado='aprobado',
        total_retroactivo=Decimal('500000'),
    )
    defaults.update(kwargs)
    return SimulacionRetroactivo.objects.create(empresa=empresa, **defaults)


def _agregar_detalle(simulacion, empleado) -> DetalleRetroactivo:
    """Agrega un DetalleRetroactivo a la simulación."""
    return DetalleRetroactivo.objects.create(
        simulacion=simulacion,
        empleado=empleado,
        salario_anterior=Decimal('1423500'),
        salario_nuevo=Decimal('1551915'),
        diferencia_mensual=Decimal('128415'),
        meses_retroactivo=3,
        total_retroactivo=Decimal('500000'),
    )


# ─── Tests ──────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestAplicarRetroactivoActualizaParametros:

    def test_liquidar_actualiza_subsidio_alimentacion(self):
        """
        Simulación con porcentaje_subsidio_alimentacion=0.09 →
        ParametroNomina.subsidio_alimentacion_valor pasa de 93332 a 101732.
        """
        empresa = crear_empresa()
        params = _crear_parametros(empresa, anio=2025)
        assert params.subsidio_alimentacion_valor == Decimal('93332')

        empleado = crear_empleado(empresa)
        simulacion = _crear_simulacion_aprobada(
            empresa,
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
        )
        _agregar_detalle(simulacion, empleado)
        periodo = _crear_periodo(empresa)

        uc = AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo.id,
        )
        resultado = uc.ejecutar()

        params.refresh_from_db()
        assert params.subsidio_alimentacion_valor == 101732  # round(93332 * 1.09)
        assert 'subsidio_alimentacion_valor' in resultado['parametros_actualizados']
        assert resultado['parametros_actualizados']['subsidio_alimentacion_valor']['anterior'] == 93332.0
        assert resultado['parametros_actualizados']['subsidio_alimentacion_valor']['nuevo'] == 101732

    def test_liquidar_aumento_smlmv_actualiza_auxilio_transporte(self):
        """
        Simulación tipo='aumento_smlmv' con nuevo_auxilio_transporte=218000 →
        ParametroNomina.auxilio_transporte_valor = 218000.
        """
        empresa = crear_empresa()
        params = _crear_parametros(empresa, anio=2025)
        assert params.auxilio_transporte_valor == Decimal('200000')

        empleado = crear_empleado(empresa)
        simulacion = _crear_simulacion_aprobada(
            empresa,
            tipo_aumento='aumento_smlmv',
            nuevo_smlmv=1551915,
            nuevo_auxilio_transporte=218000,
        )
        _agregar_detalle(simulacion, empleado)
        periodo = _crear_periodo(empresa)

        uc = AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo.id,
        )
        resultado = uc.ejecutar()

        params.refresh_from_db()
        assert params.auxilio_transporte_valor == Decimal('218000')
        assert params.salario_minimo_mensual == Decimal('1551915')
        pa = resultado['parametros_actualizados']
        assert pa['auxilio_transporte_valor']['nuevo'] == 218000.0
        assert pa['salario_minimo_mensual']['nuevo'] == 1551915.0

    def test_liquidar_sin_porcentajes_no_modifica_parametros(self):
        """
        Simulación sin ningún porcentaje de auxilio ni valores smlmv →
        ParametroNomina no cambia.
        """
        empresa = crear_empresa()
        params = _crear_parametros(empresa, anio=2025)
        auxilio_original = params.auxilio_transporte_valor
        subsidio_original = params.subsidio_alimentacion_valor

        empleado = crear_empleado(empresa)
        simulacion = _crear_simulacion_aprobada(empresa)
        _agregar_detalle(simulacion, empleado)
        periodo = _crear_periodo(empresa)

        uc = AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo.id,
        )
        resultado = uc.ejecutar()

        params.refresh_from_db()
        assert params.auxilio_transporte_valor == auxilio_original
        assert params.subsidio_alimentacion_valor == subsidio_original
        assert resultado['parametros_actualizados'] == {}

    def test_liquidar_sin_parametros_no_falla(self):
        """
        Si no existe ParametroNomina para la vigencia de la simulación,
        AplicarRetroactivoUseCase completa sin excepción y retorna
        parametros_actualizados: {}.
        """
        empresa = crear_empresa()
        # NO crear ParametroNomina para 2025 (ni VigenciaFiscal)

        empleado = crear_empleado(empresa)
        simulacion = _crear_simulacion_aprobada(
            empresa,
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
        )
        _agregar_detalle(simulacion, empleado)
        periodo = _crear_periodo(empresa)

        uc = AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo.id,
        )
        # No debe lanzar excepción
        resultado = uc.ejecutar()

        assert resultado['parametros_actualizados'] == {}
        assert resultado['estado'] == 'aplicado'


@pytest.mark.django_db
class TestAplicarRetroactivoHistorialSalarial:
    """Verifica que AplicarRetroactivoUseCase crea entradas en HistoricoSalario
    correctamente, con fecha de fallback, motivo enriquecido, y sin crear entrada
    cuando el salario no cambia.
    """

    def test_crea_historico_salario_cuando_salario_cambia(self):
        """Al aplicar, si salario_anterior != salario_nuevo, se crea HistoricoSalario
        con fecha, motivo enriquecido y observaciones.
        """
        empresa = crear_empresa()
        _crear_parametros(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        simulacion = _crear_simulacion_aprobada(
            empresa,
            nombre='Resolución 082-2025',
            numero_decreto='2025-082',
            fecha_vigencia=date(2025, 4, 1),
            fecha_desde=date(2025, 1, 1),
            fecha_hasta=date(2025, 3, 31),
        )
        _agregar_detalle(simulacion, empleado)
        periodo = _crear_periodo(empresa)

        AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo.id,
        ).ejecutar()

        registros = HistoricoSalario.objects.filter(empleado=empleado)
        assert registros.count() == 1
        h = registros.first()
        assert h.fecha_cambio == date(2025, 4, 1)
        assert 'Resolución 082-2025' in h.motivo
        assert '2025-082' in h.motivo
        assert h.salario_anterior == 1423500
        assert h.salario_nuevo == 1551915

    def test_no_crea_historico_cuando_salario_no_cambia(self):
        """Si salario_anterior == salario_nuevo en el detalle, NO se crea HistoricoSalario."""
        empresa = crear_empresa()
        _crear_parametros(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        simulacion = _crear_simulacion_aprobada(empresa)
        DetalleRetroactivo.objects.create(
            simulacion=simulacion,
            empleado=empleado,
            salario_anterior=Decimal('1551915'),
            salario_nuevo=Decimal('1551915'),
            diferencia_mensual=Decimal('0'),
            meses_retroactivo=3,
            total_retroactivo=Decimal('0'),
        )
        periodo = _crear_periodo(empresa)

        AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo.id,
        ).ejecutar()

        assert HistoricoSalario.objects.filter(empleado=empleado).count() == 0

    def test_usa_fecha_desde_cuando_fecha_vigencia_es_none(self):
        """Si fecha_vigencia es None, la fecha_cambio del HistoricoSalario
        debe ser igual a fecha_desde (fallback).
        """
        empresa = crear_empresa()
        _crear_parametros(empresa, anio=2025)
        empleado = crear_empleado(empresa)
        simulacion = _crear_simulacion_aprobada(
            empresa,
            fecha_vigencia=None,
            fecha_desde=date(2025, 1, 1),
            fecha_hasta=date(2025, 3, 31),
        )
        _agregar_detalle(simulacion, empleado)
        periodo = _crear_periodo(empresa)

        AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo.id,
        ).ejecutar()

        h = HistoricoSalario.objects.get(empleado=empleado)
        assert h.fecha_cambio == date(2025, 1, 1)
