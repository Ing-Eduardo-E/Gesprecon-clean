"""
Tests unitarios: cálculo de auxilios en EjecutarSimulacionRetroactivoUseCase.

Ejecutar con:
    pytest backend/apps/nomina/tests/unit/test_retroactivo_auxilios.py -v
"""
from datetime import date
from decimal import Decimal

import pytest
from apps.nomina.application.use_cases.retroactivos_use_cases import (
    EjecutarSimulacionRetroactivoUseCase,
)
from apps.nomina.infrastructure.models.retroactivos import (
    DetalleRetroactivo,
    SimulacionRetroactivo,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_parametro_nomina,
    crear_vigencia_fiscal,
)

# ─── Helpers ────────────────────────────────────────────────────────────────

def _crear_parametro_nomina_2025(empresa):
    """ParametroNomina con valores reales 2025 para la empresa dada."""
    vigencia = crear_vigencia_fiscal(empresa, anio=2025)
    return crear_parametro_nomina(
        empresa=empresa,
        vigencia=vigencia,
        anio=2025,
        smlmv=Decimal('1423500'),
        auxilio_transporte=Decimal('200000'),
        subsidio_alimentacion=Decimal('93332'),
        auxilio_conectividad=Decimal('200000'),
        uvt=Decimal('49799'),
    )


def _crear_simulacion(empresa, porcentaje=Decimal('0.09'), **kwargs) -> SimulacionRetroactivo:
    """Crea una SimulacionRetroactivo en estado BORRADOR."""
    defaults = dict(
        nombre='Prueba retroactivo',
        tipo_aumento='porcentaje_uniforme',
        porcentaje_aumento=porcentaje,
        fecha_desde=date(2025, 1, 1),
        fecha_hasta=date(2025, 3, 31),
        estado='borrador',
    )
    defaults.update(kwargs)
    return SimulacionRetroactivo.objects.create(empresa=empresa, **defaults)


# ─── Tests ──────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestCalcularDiferenciaAuxilios:
    """Prueba el método _calcular_diferencia_auxilios de forma aislada."""

    def _get_use_case(self, simulacion_id: int):
        return EjecutarSimulacionRetroactivoUseCase(simulacion_id=simulacion_id)

    def test_empleado_sin_auxilios_retorna_ceros(self):
        """Empleado sin ningún auxilio activo → todas las diferencias son 0."""
        empresa = crear_empresa()
        params = _crear_parametro_nomina_2025(empresa)
        simulacion = _crear_simulacion(
            empresa,
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
        )
        empleado = crear_empleado(empresa)
        empleado.subsidio_alimentacion = False
        empleado.subsidio_transporte = False
        empleado.auxilio_conectividad = False

        uc = self._get_use_case(simulacion.id)
        resultado = uc._calcular_diferencia_auxilios(simulacion, empleado, meses=3, params_anuales=params)

        assert resultado['diferencia_subsidio_alimentacion'] == Decimal('0')
        assert resultado['diferencia_auxilio_transporte'] == Decimal('0')
        assert resultado['diferencia_auxilio_conectividad'] == Decimal('0')

    def test_empleado_con_subsidio_alimentacion_calcula_diferencia(self):
        """Empleado con subsidio_alimentacion=True y porcentaje 9% → diferencia correcta."""
        empresa = crear_empresa()
        params = _crear_parametro_nomina_2025(empresa)
        simulacion = _crear_simulacion(
            empresa,
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
        )
        empleado = crear_empleado(empresa)
        empleado.subsidio_alimentacion = True
        empleado.subsidio_transporte = False
        empleado.auxilio_conectividad = False

        uc = self._get_use_case(simulacion.id)
        resultado = uc._calcular_diferencia_auxilios(simulacion, empleado, meses=3, params_anuales=params)

        # 93332 * 0.09 = 8399.88 → redondeado = 8400; * 3 meses = 25200
        assert resultado['diferencia_subsidio_alimentacion'] == Decimal('25200')
        assert resultado['diferencia_auxilio_transporte'] == Decimal('0')
        assert resultado['diferencia_auxilio_conectividad'] == Decimal('0')

    def test_componente_sin_porcentaje_en_simulacion_no_calcula(self):
        """Empleado con subsidio activo pero simulación sin % para ese componente → 0."""
        empresa = crear_empresa()
        params = _crear_parametro_nomina_2025(empresa)
        simulacion = _crear_simulacion(empresa, porcentaje_subsidio_alimentacion=None)
        empleado = crear_empleado(empresa)
        empleado.subsidio_alimentacion = True

        uc = self._get_use_case(simulacion.id)
        resultado = uc._calcular_diferencia_auxilios(simulacion, empleado, meses=3, params_anuales=params)

        assert resultado['diferencia_subsidio_alimentacion'] == Decimal('0')

    def test_params_anuales_none_retorna_ceros(self):
        """Si no hay ParametroNomina, todos los auxilios son 0."""
        empresa = crear_empresa()
        simulacion = _crear_simulacion(
            empresa,
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
        )
        empleado = crear_empleado(empresa)
        empleado.subsidio_alimentacion = True

        uc = self._get_use_case(simulacion.id)
        resultado = uc._calcular_diferencia_auxilios(simulacion, empleado, meses=3, params_anuales=None)

        assert resultado['diferencia_subsidio_alimentacion'] == Decimal('0')

    def test_valor_actual_cero_no_genera_diferencia(self):
        """Si el valor del auxilio en ParametroNomina es 0, no genera retroactivo."""
        empresa = crear_empresa()
        vigencia = crear_vigencia_fiscal(empresa, anio=2025)
        params = crear_parametro_nomina(
            empresa=empresa,
            vigencia=vigencia,
            anio=2025,
            smlmv=Decimal('1423500'),
            auxilio_transporte=Decimal('200000'),
            subsidio_alimentacion=Decimal('0'),
            auxilio_conectividad=Decimal('0'),
            uvt=Decimal('49799'),
        )
        simulacion = _crear_simulacion(
            empresa,
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
            fecha_desde=date(2025, 1, 1),
            fecha_hasta=date(2025, 3, 31),
        )
        empleado = crear_empleado(empresa)
        empleado.subsidio_alimentacion = True

        uc = self._get_use_case(simulacion.id)
        resultado = uc._calcular_diferencia_auxilios(simulacion, empleado, meses=3, params_anuales=params)

        assert resultado['diferencia_subsidio_alimentacion'] == Decimal('0')


@pytest.mark.django_db
class TestEjecutarSimulacionConAuxilios:
    """Prueba el flujo completo del use case con auxilios."""

    def test_ejecucion_incluye_diferencia_subsidio_alimentacion(self):
        """El total_retroactivo del detalle incluye la diferencia del subsidio alimentación."""
        empresa = crear_empresa()
        _crear_parametro_nomina_2025(empresa)

        simulacion = _crear_simulacion(
            empresa,
            porcentaje_aumento=Decimal('0.09'),
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
        )

        benef = crear_beneficiario(empresa)
        empleado = crear_empleado(
            empresa,
            beneficiario=benef,
            salario_base=Decimal('1423500'),
            fecha_ingreso=date(2024, 1, 1),
        )
        empleado.subsidio_alimentacion = True
        empleado.subsidio_transporte = False
        empleado.auxilio_conectividad = False
        empleado.save()

        simulacion.empleados_ids = [empleado.id]
        simulacion.save()

        uc = EjecutarSimulacionRetroactivoUseCase(simulacion_id=simulacion.id)
        resultado = uc.ejecutar()

        assert resultado['total_empleados'] == 1

        detalle = DetalleRetroactivo.objects.get(simulacion=simulacion, empleado=empleado)

        # Diferencia salarial: 1423500 * 0.09 = 128115 * 3 meses = 384345
        assert detalle.diferencia_mensual == Decimal('128115')
        # Diferencia subsidio: 93332 * 0.09 = 8399.88 → 8400 * 3 = 25200
        assert detalle.diferencia_subsidio_alimentacion == Decimal('25200')
        # total = 384345 + 25200 = 409545
        assert detalle.total_retroactivo == Decimal('409545')

    def test_ejecucion_empleado_sin_subsidio_no_suma_componente(self):
        """Empleado sin subsidio_alimentacion → diferencia_subsidio_alimentacion = 0."""
        empresa = crear_empresa()
        _crear_parametro_nomina_2025(empresa)

        simulacion = _crear_simulacion(
            empresa,
            porcentaje_aumento=Decimal('0.09'),
            porcentaje_subsidio_alimentacion=Decimal('0.09'),
        )

        benef = crear_beneficiario(empresa)
        empleado = crear_empleado(
            empresa,
            beneficiario=benef,
            salario_base=Decimal('1423500'),
            fecha_ingreso=date(2024, 1, 1),
        )
        empleado.subsidio_alimentacion = False
        empleado.save()

        simulacion.empleados_ids = [empleado.id]
        simulacion.save()

        uc = EjecutarSimulacionRetroactivoUseCase(simulacion_id=simulacion.id)
        uc.ejecutar()

        detalle = DetalleRetroactivo.objects.get(simulacion=simulacion, empleado=empleado)
        assert detalle.diferencia_subsidio_alimentacion == Decimal('0')
        # Solo diferencia salarial: 128115 * 3 = 384345
        assert detalle.total_retroactivo == Decimal('384345')
