"""
Tests unitarios: Modelos del módulo contabilidad

Cubre:
  - TipoComprobante: creación, __str__, unicidad
  - ComprobanteContable: creación, propiedades calculadas, estados
  - AsientoContable: creación, partida doble
  - PeriodoContable: creación, estados, validaciones, generación masiva
  - ConfiguracionContable: creación, validación de completitud

Para ejecutar:
    python manage.py test apps.contabilidad.tests.test_models -v 2 --keepdb
"""

from decimal import Decimal
from datetime import date

from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.contabilidad.infrastructure.models import (
    TipoComprobante,
    ComprobanteContable,
    AsientoContable,
    EstadoComprobante,
    PeriodoContable,
    EstadoPeriodo,
    ConfiguracionContable,
)
from apps.contabilidad.tests.factories import (
    crear_empresa,
    crear_tipo_comprobante,
    crear_comprobante,
    crear_asiento,
    crear_catalogo_contable,
    crear_periodo_contable,
    crear_configuracion_contable,
)


class TestTipoComprobante(TestCase):
    """Pruebas para el modelo TipoComprobante."""

    def setUp(self):
        self.empresa = crear_empresa(tag='TC')

    def test_crear_tipo_comprobante(self):
        """Se puede crear un TipoComprobante válido."""
        tipo = crear_tipo_comprobante(self.empresa, codigo='CE', nombre='Comprobante Egreso')
        self.assertEqual(tipo.empresa, self.empresa)
        self.assertEqual(tipo.codigo, 'CE')
        self.assertEqual(tipo.consecutivo_actual, 0)

    def test_str_tipo_comprobante(self):
        """__str__ muestra codigo - nombre."""
        tipo = crear_tipo_comprobante(self.empresa, codigo='NO', nombre='Nomina')
        self.assertEqual(str(tipo), 'NO - Nomina')

    def test_unique_together_empresa_codigo(self):
        """No se pueden crear dos tipos con mismo código para la misma empresa."""
        crear_tipo_comprobante(self.empresa, codigo='OP', nombre='Obligacion')
        with self.assertRaises(Exception):
            crear_tipo_comprobante(self.empresa, codigo='OP', nombre='Duplicado')

    def test_diferentes_empresas_pueden_tener_mismo_codigo(self):
        """Empresas distintas pueden tener tipos con el mismo código."""
        otra = crear_empresa(tag='TC2')
        t1 = crear_tipo_comprobante(self.empresa, codigo='CE', nombre='Egreso E1')
        t2 = crear_tipo_comprobante(otra, codigo='CE', nombre='Egreso E2')
        self.assertEqual(t1.codigo, t2.codigo)
        self.assertNotEqual(t1.empresa, t2.empresa)

    def test_incremento_consecutivo(self):
        """El consecutivo puede incrementarse manualmente."""
        tipo = crear_tipo_comprobante(self.empresa, codigo='CI', nombre='Ingreso')
        tipo.consecutivo_actual += 1
        tipo.save()
        tipo.refresh_from_db()
        self.assertEqual(tipo.consecutivo_actual, 1)


class TestComprobanteContable(TestCase):
    """Pruebas para el modelo ComprobanteContable."""

    def setUp(self):
        self.empresa = crear_empresa(tag='CC')
        self.tipo = crear_tipo_comprobante(self.empresa)

    def test_crear_comprobante_borrador(self):
        """Se puede crear un comprobante en estado BORRADOR."""
        comp = crear_comprobante(self.empresa, self.tipo)
        self.assertEqual(comp.estado, EstadoComprobante.BORRADOR)
        self.assertEqual(comp.empresa, self.empresa)

    def test_total_debito_sin_asientos(self):
        """Total débito es 0 cuando no hay asientos."""
        comp = crear_comprobante(self.empresa, self.tipo)
        self.assertEqual(comp.total_debito, Decimal('0.00'))

    def test_total_credito_sin_asientos(self):
        """Total crédito es 0 cuando no hay asientos."""
        comp = crear_comprobante(self.empresa, self.tipo)
        self.assertEqual(comp.total_credito, Decimal('0.00'))

    def test_diferencia_cero_con_asientos_balanceados(self):
        """Diferencia es 0 cuando débito == crédito."""
        comp = crear_comprobante(self.empresa, self.tipo)
        cuenta = crear_catalogo_contable()
        crear_asiento(comp, cuenta, debito=Decimal('1000000.00'))
        crear_asiento(comp, cuenta, credito=Decimal('1000000.00'))
        self.assertEqual(comp.diferencia, Decimal('0.00'))

    def test_diferencia_positiva_mas_debitos(self):
        """Diferencia es positiva cuando débitos > créditos."""
        comp = crear_comprobante(self.empresa, self.tipo)
        cuenta = crear_catalogo_contable()
        crear_asiento(comp, cuenta, debito=Decimal('5000.00'))
        crear_asiento(comp, cuenta, credito=Decimal('3000.00'))
        self.assertEqual(comp.diferencia, Decimal('2000.00'))

    def test_str_comprobante(self):
        """__str__ muestra tipo-número (fecha)."""
        comp = crear_comprobante(self.empresa, self.tipo, numero=1)
        resultado = str(comp)
        self.assertIn('OP', resultado)
        self.assertIn('1', resultado)

    def test_cambiar_estado_a_contabilizado(self):
        """Se puede cambiar el estado a CONTABILIZADO."""
        comp = crear_comprobante(self.empresa, self.tipo)
        comp.estado = EstadoComprobante.CONTABILIZADO
        comp.save()
        comp.refresh_from_db()
        self.assertEqual(comp.estado, EstadoComprobante.CONTABILIZADO)

    def test_unique_together_empresa_tipo_numero(self):
        """No se pueden crear dos comprobantes con mismo tipo+número para la misma empresa."""
        crear_comprobante(self.empresa, self.tipo, numero=99)
        with self.assertRaises(Exception):
            crear_comprobante(self.empresa, self.tipo, numero=99)


class TestAsientoContable(TestCase):
    """Pruebas para el modelo AsientoContable."""

    def setUp(self):
        self.empresa = crear_empresa(tag='AC')
        tipo = crear_tipo_comprobante(self.empresa)
        self.comprobante = crear_comprobante(self.empresa, tipo)
        self.cuenta = crear_catalogo_contable()

    def test_crear_asiento_debito(self):
        """Se puede crear un asiento con solo débito."""
        asiento = crear_asiento(self.comprobante, self.cuenta, debito=Decimal('500000.00'))
        self.assertEqual(asiento.debito, Decimal('500000.00'))
        self.assertEqual(asiento.credito, Decimal('0.00'))

    def test_crear_asiento_credito(self):
        """Se puede crear un asiento con solo crédito."""
        asiento = crear_asiento(self.comprobante, self.cuenta, credito=Decimal('300000.00'))
        self.assertEqual(asiento.debito, Decimal('0.00'))
        self.assertEqual(asiento.credito, Decimal('300000.00'))

    def test_str_asiento(self):
        """__str__ muestra cuenta, débito y crédito."""
        asiento = crear_asiento(
            self.comprobante, self.cuenta,
            debito=Decimal('100.00'), credito=Decimal('0.00')
        )
        resultado = str(asiento)
        self.assertIn('D:', resultado)
        self.assertIn('C:', resultado)

    def test_multiples_asientos_partida_doble(self):
        """Un comprobante puede tener múltiples asientos que sumen a 0."""
        cuenta2 = crear_catalogo_contable(
            codigo='237005', denominacion='Retenciones Salud',
            clase_contable=2, nivel=6,
        )
        crear_asiento(self.comprobante, self.cuenta, debito=Decimal('1000000.00'))
        crear_asiento(self.comprobante, cuenta2, credito=Decimal('600000.00'))
        crear_asiento(self.comprobante, cuenta2, credito=Decimal('400000.00'))

        self.assertEqual(self.comprobante.total_debito, Decimal('1000000.00'))
        self.assertEqual(self.comprobante.total_credito, Decimal('1000000.00'))
        self.assertEqual(self.comprobante.diferencia, Decimal('0.00'))

    def test_asiento_pertenece_a_comprobante(self):
        """El asiento está vinculado al comprobante correcto."""
        asiento = crear_asiento(self.comprobante, self.cuenta, debito=Decimal('100.00'))
        self.assertEqual(asiento.comprobante.id, self.comprobante.id)
        self.assertEqual(self.comprobante.asientos.count(), 1)


class TestPeriodoContable(TestCase):
    """Pruebas para el modelo PeriodoContable."""

    def setUp(self):
        self.empresa = crear_empresa(tag='PC')

    def test_crear_periodo_pendiente(self):
        """Se puede crear un período contable en estado PENDIENTE."""
        periodo = crear_periodo_contable(self.empresa, mes=3)
        self.assertEqual(periodo.estado, EstadoPeriodo.PENDIENTE)
        self.assertEqual(periodo.mes, 3)

    def test_nombre_mes(self):
        """La propiedad nombre_mes retorna el nombre correcto."""
        periodo = crear_periodo_contable(self.empresa, mes=1)
        self.assertEqual(periodo.nombre_mes, 'Enero')

    def test_codigo_periodo(self):
        """codigo_periodo retorna YYYY-MM."""
        periodo = crear_periodo_contable(self.empresa, vigencia=2025, mes=6)
        self.assertEqual(periodo.codigo_periodo, '2025-06')

    def test_esta_abierto(self):
        """esta_abierto es True solo cuando estado es ABIERTO."""
        periodo = crear_periodo_contable(self.empresa, mes=1, estado='ABIERTO')
        self.assertTrue(periodo.esta_abierto)
        self.assertFalse(periodo.esta_cerrado)

    def test_esta_cerrado(self):
        """esta_cerrado es True solo cuando estado es CERRADO."""
        periodo = crear_periodo_contable(self.empresa, mes=2, estado='CERRADO')
        self.assertTrue(periodo.esta_cerrado)
        self.assertFalse(periodo.esta_abierto)

    def test_clean_cerrado_sin_fecha_cierre_falla(self):
        """Un período CERRADO sin fecha_cierre debe fallar validación."""
        from apps.contabilidad.infrastructure.models import PeriodoContable
        periodo = PeriodoContable(
            empresa=self.empresa,
            vigencia=2025,
            mes=4,
            estado=EstadoPeriodo.CERRADO,
            fecha_apertura=date(2025, 4, 1),
            # Sin fecha_cierre
        )
        with self.assertRaises(ValidationError):
            periodo.clean()

    def test_clean_abierto_sin_fecha_apertura_falla(self):
        """Un período ABIERTO sin fecha_apertura debe fallar validación."""
        from apps.contabilidad.infrastructure.models import PeriodoContable
        periodo = PeriodoContable(
            empresa=self.empresa,
            vigencia=2025,
            mes=5,
            estado=EstadoPeriodo.ABIERTO,
            # Sin fecha_apertura
        )
        with self.assertRaises(ValidationError):
            periodo.clean()

    def test_generar_periodos_vigencia(self):
        """generar_periodos_vigencia crea 12 períodos."""
        periodos = PeriodoContable.generar_periodos_vigencia(self.empresa, 2025)
        self.assertEqual(len(periodos), 12)
        # Verificar que todos sean PENDIENTE
        for p in periodos:
            self.assertEqual(p.estado, EstadoPeriodo.PENDIENTE)

    def test_generar_periodos_vigencia_idempotente(self):
        """Llamar generar_periodos_vigencia dos veces no duplica períodos."""
        PeriodoContable.generar_periodos_vigencia(self.empresa, 2025)
        periodos2 = PeriodoContable.generar_periodos_vigencia(self.empresa, 2025)
        self.assertEqual(len(periodos2), 0)  # Ya existían, no crea nuevos
        total = PeriodoContable.objects.filter(
            empresa=self.empresa, vigencia=2025
        ).count()
        self.assertEqual(total, 12)

    def test_unique_together_empresa_vigencia_mes(self):
        """No se pueden duplicar períodos para la misma empresa+vigencia+mes."""
        crear_periodo_contable(self.empresa, vigencia=2025, mes=1)
        with self.assertRaises(Exception):
            crear_periodo_contable(self.empresa, vigencia=2025, mes=1)

    def test_str_periodo(self):
        """__str__ muestra mes, vigencia, estado y empresa."""
        periodo = crear_periodo_contable(self.empresa, vigencia=2025, mes=3)
        resultado = str(periodo)
        self.assertIn('Marzo', resultado)
        self.assertIn('2025', resultado)


class TestConfiguracionContable(TestCase):
    """Pruebas para el modelo ConfiguracionContable."""

    def setUp(self):
        self.empresa = crear_empresa(tag='CFG')

    def test_crear_configuracion(self):
        """Se puede crear una configuración contable básica."""
        config = crear_configuracion_contable(self.empresa)
        self.assertEqual(config.empresa, self.empresa)

    def test_str_configuracion(self):
        """__str__ muestra el nombre de la empresa."""
        config = crear_configuracion_contable(self.empresa)
        self.assertIn(self.empresa.nombre, str(config))

    def test_obtener_o_crear_nueva(self):
        """obtener_o_crear crea nueva si no existe."""
        config = ConfiguracionContable.obtener_o_crear(self.empresa)
        self.assertEqual(config.empresa, self.empresa)

    def test_obtener_o_crear_existente(self):
        """obtener_o_crear retorna la existente si ya existe."""
        config1 = crear_configuracion_contable(self.empresa)
        config2 = ConfiguracionContable.obtener_o_crear(self.empresa)
        self.assertEqual(config1.pk, config2.pk)

    def test_validar_configuracion_incompleta(self):
        """Sin cuentas configuradas, la validación reporta errores."""
        config = crear_configuracion_contable(self.empresa)
        es_valido, errores = config.validar_configuracion_completa()
        self.assertFalse(es_valido)
        self.assertTrue(len(errores) > 0)

    def test_validar_configuracion_parcial(self):
        """Con solo algunas cuentas, la validación muestra errores faltantes."""
        config = crear_configuracion_contable(self.empresa)
        cuenta = crear_catalogo_contable(codigo='111001', denominacion='Banco', clase_contable=1)
        config.cuenta_banco_defecto = cuenta
        config.save()
        es_valido, errores = config.validar_configuracion_completa()
        self.assertFalse(es_valido)
        # Debe faltar gasto_salarios y pasivo_salarios
        self.assertTrue(any('salarios' in e.lower() for e in errores))

    def test_valores_por_defecto_parametros(self):
        """Los parámetros de negocio tienen valores por defecto."""
        config = crear_configuracion_contable(self.empresa)
        self.assertEqual(config.porcentaje_provision_cartera, Decimal('1.0'))
        self.assertEqual(config.dias_cartera_vencida, 90)
        self.assertTrue(config.calcular_depreciacion_automatica)
