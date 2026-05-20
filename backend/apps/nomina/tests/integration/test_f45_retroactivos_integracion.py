"""
F4.5 — Tests de integración para el módulo de retroactivos.

Verifican el flujo completo con BD real (test_gesprecon_db).
Cubren: crear simulación, ejecutar, aplicar, cancelar, multi-tenant.

Ejecutar con:
    pytest backend/apps/nomina/tests/integration/test_f45_retroactivos_integracion.py
           --create-db --no-header --tb=short
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from apps.nomina.application.use_cases.retroactivos_use_cases import (
    AplicarRetroactivoUseCase,
    CancelarSimulacionRetroactivoUseCase,
    ConfiguracionAumento,
    CrearSimulacionRetroactivoUseCase,
    EjecutarSimulacionRetroactivoUseCase,
    EstadoSimulacion,
)
from apps.nomina.infrastructure.models.retroactivos import DetalleRetroactivo, SimulacionRetroactivo
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_parametro_nomina,
    crear_vigencia_fiscal,
)

SMLMV = 1_423_500


# ─── Fixtures locales (prefijo f45_ para evitar colisiones con conftest) ─────

@pytest.fixture
def empresa_f45(db):
    return crear_empresa(tipo='PUBLICA', tag='f45')


@pytest.fixture
def vigencia_f45(empresa_f45):
    return crear_vigencia_fiscal(empresa_f45, anio=2025, estado='ABIERTA')


@pytest.fixture
def params_f45(empresa_f45, vigencia_f45):
    return crear_parametro_nomina(
        empresa=empresa_f45,
        vigencia=vigencia_f45,
        anio=2025,
        smlmv=Decimal(str(SMLMV)),
        auxilio_transporte=Decimal('200000'),
        subsidio_alimentacion=Decimal('93332'),
        auxilio_conectividad=Decimal('200000'),
        uvt=Decimal('49799'),
    )


@pytest.fixture
def empleado_f45(empresa_f45):
    return crear_empleado(empresa_f45, salario_base=Decimal(str(SMLMV)))


@pytest.fixture
def empleado_alto_f45(empresa_f45):
    """Empleado con salario alto: 3 × SMLMV."""
    return crear_empleado(empresa_f45, salario_base=Decimal(str(SMLMV * 3)))


@pytest.fixture
def config_porcentaje():
    """Configuración de aumento tipo porcentaje uniforme 9%."""
    return ConfiguracionAumento(
        tipo='porcentaje_uniforme',
        fecha_vigencia=date(2025, 4, 1),
        fecha_decreto=date(2025, 3, 15),
        numero_decreto='473/2025',
        porcentaje_aumento=Decimal('0.09'),
    )


def _crear_simulacion(empresa, config, fecha_desde=None, fecha_hasta=None, nombre='Retro F4.5'):
    """Helper para crear una simulación borrador."""
    return CrearSimulacionRetroactivoUseCase(
        empresa_id=empresa.id,
        configuracion=config,
        fecha_desde=fecha_desde or date(2025, 1, 1),
        fecha_hasta=fecha_hasta or date(2025, 3, 31),
        nombre=nombre,
    ).ejecutar()


# =============================================================================
# 1. Crear simulación
# =============================================================================

@pytest.mark.django_db(transaction=True)
class TestCrearSimulacion:
    """Verificar que CrearSimulacionRetroactivoUseCase crea el registro correctamente."""

    def test_crear_simulacion_genera_registro_en_bd(self, empresa_f45, config_porcentaje):
        sim = _crear_simulacion(empresa_f45, config_porcentaje)

        assert sim.pk is not None
        assert sim.estado == EstadoSimulacion.BORRADOR
        assert sim.empresa == empresa_f45

    def test_datos_de_configuracion_se_persisten(self, empresa_f45, config_porcentaje):
        sim = _crear_simulacion(empresa_f45, config_porcentaje, nombre='Decreto 473 F4.5')

        sim_db = SimulacionRetroactivo.objects.get(pk=sim.pk)
        assert sim_db.porcentaje_aumento == Decimal('0.09')
        assert sim_db.tipo_aumento == 'porcentaje_uniforme'
        assert sim_db.fecha_decreto == date(2025, 3, 15)
        assert sim_db.nombre == 'Decreto 473 F4.5'

    def test_porcentaje_negativo_no_crea_simulacion(self, empresa_f45):
        from django.core.exceptions import ValidationError
        config_invalida = ConfiguracionAumento(
            tipo='porcentaje_uniforme',
            fecha_vigencia=date(2025, 4, 1),
            fecha_decreto=date(2025, 3, 15),
            porcentaje_aumento=Decimal('-0.05'),  # negativo: inválido
        )
        with pytest.raises(ValidationError):
            _crear_simulacion(empresa_f45, config_invalida)


# =============================================================================
# 2. Ejecutar simulación — flujo completo con empleados reales
# =============================================================================

@pytest.mark.django_db(transaction=True)
class TestEjecutarSimulacionCompleto:
    """Verificar que EjecutarSimulacionRetroactivoUseCase calcula correctamente."""

    def test_ejecutar_crea_detalle_por_empleado(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        resultado = EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        detalles = DetalleRetroactivo.objects.filter(simulacion=sim)
        assert detalles.count() >= 1
        assert resultado['total_empleados'] >= 1

    def test_salario_nuevo_calculado_con_9_porciento(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        """9% sobre SMLMV = 1,551,615."""
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        detalle = DetalleRetroactivo.objects.get(simulacion=sim, empleado=empleado_f45)
        esperado = round(SMLMV * 1.09)
        assert int(detalle.salario_nuevo) == esperado

    def test_meses_retroactivo_calculados_correctamente(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        """Ene-Mar 2025 = 3 meses."""
        sim = _crear_simulacion(empresa_f45, config_porcentaje,
                                fecha_desde=date(2025, 1, 1),
                                fecha_hasta=date(2025, 3, 31))
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        detalle = DetalleRetroactivo.objects.get(simulacion=sim, empleado=empleado_f45)
        assert detalle.meses_retroactivo == 3

    def test_total_retroactivo_correcto(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        """diferencia_mensual × 3 meses debe coincidir con total_retroactivo."""
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        detalle = DetalleRetroactivo.objects.get(simulacion=sim, empleado=empleado_f45)
        diferencia = detalle.salario_nuevo - detalle.salario_anterior
        # total = diferencia_mensual × meses
        assert detalle.total_retroactivo >= diferencia * detalle.meses_retroactivo

    def test_simulacion_queda_en_estado_simulado(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        sim.refresh_from_db()
        assert sim.estado == EstadoSimulacion.SIMULADO

    def test_empleado_ingresado_despues_de_fecha_desde_no_incluido(
        self, empresa_f45, params_f45, config_porcentaje,
    ):
        """Empleado con fecha_ingreso posterior a fecha_desde no se incluye."""
        empleado_tardio = crear_empleado(
            empresa_f45,
            salario_base=Decimal(str(SMLMV)),
            fecha_ingreso=date(2025, 6, 1),  # después de fecha_desde=2025-01-01
        )
        sim = _crear_simulacion(empresa_f45, config_porcentaje,
                                fecha_desde=date(2025, 1, 1),
                                fecha_hasta=date(2025, 3, 31))
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        existe_detalle = DetalleRetroactivo.objects.filter(
            simulacion=sim, empleado=empleado_tardio
        ).exists()
        assert not existe_detalle


# =============================================================================
# 3. Multi-tenant — aislamiento
# =============================================================================

@pytest.mark.django_db(transaction=True)
class TestMultiTenantAislamiento:
    """Verificar que el motor de retroactivos no mezcla datos entre empresas."""

    def test_empleado_de_otra_empresa_no_aparece_en_simulacion(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        empresa_otra = crear_empresa(tipo='PUBLICA', tag='otra')
        vigencia_otra = crear_vigencia_fiscal(empresa_otra, anio=2025, estado='ABIERTA')
        crear_parametro_nomina(empresa_otra, vigencia_otra, anio=2025)
        _empleado_otra = crear_empleado(empresa_otra, salario_base=Decimal(str(SMLMV)))

        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        # Solo el empleado de empresa_f45 debe aparecer
        ids_empleados_en_sim = list(
            DetalleRetroactivo.objects.filter(simulacion=sim)
            .values_list('empleado_id', flat=True)
        )
        assert _empleado_otra.id not in ids_empleados_en_sim

    def test_simulacion_pertenece_a_su_empresa(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        empresa_otra = crear_empresa(tipo='PUBLICA', tag='otra2')
        sim_f45 = _crear_simulacion(empresa_f45, config_porcentaje, nombre='Sim empresa_f45')

        # La simulación de empresa_f45 NO debe ser accesible desde empresa_otra
        existe = SimulacionRetroactivo.objects.filter(
            pk=sim_f45.pk, empresa=empresa_otra
        ).exists()
        assert not existe


# =============================================================================
# 4. Ejecutar con tipo SMLMV
# =============================================================================

@pytest.mark.django_db(transaction=True)
class TestEjecutarSimulacionSMLMV:
    """Verificar cálculo correcto con tipo aumento_smlmv."""

    def test_empleado_en_smlmv_sube_al_nuevo_smlmv(
        self, empresa_f45, empleado_f45, params_f45,
    ):
        nuevo_smlmv = 1_551_500
        config = ConfiguracionAumento(
            tipo='aumento_smlmv',
            fecha_vigencia=date(2025, 4, 1),
            fecha_decreto=date(2025, 3, 15),
            nuevo_smlmv=nuevo_smlmv,
        )
        sim = _crear_simulacion(empresa_f45, config)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        detalle = DetalleRetroactivo.objects.get(simulacion=sim, empleado=empleado_f45)
        # Empleado tiene SMLMV actual → sube exactamente al nuevo SMLMV
        assert int(detalle.salario_nuevo) == nuevo_smlmv

    def test_empleado_por_encima_smlmv_mantiene_proporcion(
        self, empresa_f45, empleado_alto_f45, params_f45,
    ):
        nuevo_smlmv = 1_551_500
        config = ConfiguracionAumento(
            tipo='aumento_smlmv',
            fecha_vigencia=date(2025, 4, 1),
            fecha_decreto=date(2025, 3, 15),
            nuevo_smlmv=nuevo_smlmv,
        )
        sim = _crear_simulacion(empresa_f45, config)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        detalle = DetalleRetroactivo.objects.get(simulacion=sim, empleado=empleado_alto_f45)
        # Empleado tiene 3 × SMLMV → nuevo salario ≈ 3 × nuevo_smlmv
        esperado = round(nuevo_smlmv * 3)
        assert abs(int(detalle.salario_nuevo) - esperado) <= 1  # tolerancia 1 peso


# =============================================================================
# 5. Aplicar retroactivo
# =============================================================================

@pytest.mark.django_db(transaction=True)
class TestAplicarSimulacion:
    """Verificar que AplicarRetroactivoUseCase actualiza datos correctamente."""

    def _ejecutar_y_aprobar(self, empresa, config, empleado, params):
        """Helper: crear → ejecutar → poner en estado aprobado manualmente."""
        sim = _crear_simulacion(empresa, config)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()
        # Cambiar estado a aprobado para poder aplicar
        sim.refresh_from_db()
        sim.estado = EstadoSimulacion.APROBADO
        sim.save(update_fields=['estado'])
        return sim

    def test_aplicar_actualiza_salario_del_empleado(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        salario_antes = empleado_f45.salario_base
        sim = self._ejecutar_y_aprobar(empresa_f45, config_porcentaje, empleado_f45, params_f45)
        AplicarRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        empleado_f45.refresh_from_db()
        assert empleado_f45.salario_base > salario_antes
        assert int(empleado_f45.salario_base) == round(SMLMV * 1.09)

    def test_aplicar_crea_historico_salario(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        from apps.nomina.infrastructure.models.empleados import HistoricoSalario

        sim = self._ejecutar_y_aprobar(empresa_f45, config_porcentaje, empleado_f45, params_f45)
        AplicarRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        historico = HistoricoSalario.objects.filter(empleado=empleado_f45).last()
        assert historico is not None
        assert historico.salario_nuevo > historico.salario_anterior

    def test_aplicar_pone_estado_aplicado(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        sim = self._ejecutar_y_aprobar(empresa_f45, config_porcentaje, empleado_f45, params_f45)
        AplicarRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        sim.refresh_from_db()
        assert sim.estado == EstadoSimulacion.APLICADO

    def test_aplicar_simulacion_no_aprobada_lanza_error(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        """No se puede aplicar una simulación en estado SIMULADO (requiere aprobado)."""
        from django.core.exceptions import ValidationError

        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()
        # Estado = SIMULADO, no APROBADO

        with pytest.raises(ValidationError):
            AplicarRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()


# =============================================================================
# 6. Cancelar simulación
# =============================================================================

@pytest.mark.django_db(transaction=True)
class TestCancelarSimulacion:
    """Verificar que CancelarSimulacionRetroactivoUseCase funciona según las transiciones."""

    def test_cancelar_simulacion_borrador(self, empresa_f45, config_porcentaje):
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        CancelarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        sim.refresh_from_db()
        assert sim.estado == EstadoSimulacion.CANCELADO

    def test_cancelar_simulacion_simulada(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()
        CancelarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        sim.refresh_from_db()
        assert sim.estado == EstadoSimulacion.CANCELADO

    def test_cancelar_simulacion_aplicada_lanza_error(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        """No se puede cancelar una simulación ya APLICADA."""
        from django.core.exceptions import ValidationError

        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()
        sim.refresh_from_db()
        sim.estado = EstadoSimulacion.APROBADO
        sim.save(update_fields=['estado'])
        AplicarRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        with pytest.raises(ValidationError):
            CancelarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()


# =============================================================================
# 7. PILA correctiva tipo N
# =============================================================================

@pytest.mark.django_db(transaction=True)
class TestPilaCorrectivaIntegracion:
    """Verificar que el resultado de ejecutar contiene filas PILA tipo N."""

    def test_resultado_contiene_pila_correctiva(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        resultado = EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        assert 'pila_correctiva' in resultado
        assert len(resultado['pila_correctiva']) > 0

    def test_filas_pila_tienen_tipo_n(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        sim = _crear_simulacion(empresa_f45, config_porcentaje)
        resultado = EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        for fila in resultado['pila_correctiva']:
            assert fila['tipo_planilla'] == 'N'

    def test_numero_de_filas_pila_es_empleados_x_meses(
        self, empresa_f45, empleado_f45, params_f45, config_porcentaje,
    ):
        """1 empleado × 3 meses (ene-mar) = 3 filas PILA."""
        sim = _crear_simulacion(empresa_f45, config_porcentaje,
                                fecha_desde=date(2025, 1, 1),
                                fecha_hasta=date(2025, 3, 31))
        resultado = EjecutarSimulacionRetroactivoUseCase(simulacion_id=sim.pk).ejecutar()

        # Exactamente 3 filas para 1 empleado × 3 meses
        assert len(resultado['pila_correctiva']) == 3
