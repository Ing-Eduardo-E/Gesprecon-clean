"""
Tests unitarios para `apps.presupuestal.domain.services.saldos_rubro_service`.

Como el servicio es de funciones puras (no toca ORM ni hace `save()`), usamos
`SimpleTestCase` y un `SimpleNamespace` como doble del rubro. No requiere BD.
"""
from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.presupuestal.domain.services import saldos_rubro_service as svc


def _rubro(presupuesto_actual='1000.00', ejecutado='0.00', cdps_certificados='0.00',
           disponible=None, codigo_completo='2.1.01.01'):
    """Factory de un rubro fake con los atributos que el servicio toca."""
    presupuesto_actual = Decimal(presupuesto_actual)
    ejecutado = Decimal(ejecutado)
    cdps_certificados = Decimal(cdps_certificados)
    if disponible is None:
        disponible = presupuesto_actual - ejecutado - cdps_certificados
    return SimpleNamespace(
        presupuesto_actual=presupuesto_actual,
        ejecutado=ejecutado,
        cdps_certificados=cdps_certificados,
        disponible=Decimal(disponible),
        codigo_completo=codigo_completo,
    )


class CuantizacionTests(SimpleTestCase):
    def test_q_redondea_a_2_decimales_half_up(self):
        self.assertEqual(svc._q(Decimal('1.005')), Decimal('1.01'))
        self.assertEqual(svc._q(Decimal('1.004')), Decimal('1.00'))
        self.assertEqual(svc._q(Decimal('1.015')), Decimal('1.02'))

    def test_q_acepta_valores_enteros(self):
        self.assertEqual(svc._q(Decimal('100')), Decimal('100.00'))


class RecalcularDisponibleTests(SimpleTestCase):
    def test_recalcula_aplicando_invariante(self):
        r = _rubro('1000.00', '300.00', '200.00', disponible='999.99')
        svc.recalcular_disponible(r)
        self.assertEqual(r.disponible, Decimal('500.00'))

    def test_disponible_puede_ser_cero(self):
        r = _rubro('1000.00', '600.00', '400.00', disponible='123.45')
        svc.recalcular_disponible(r)
        self.assertEqual(r.disponible, Decimal('0.00'))

    def test_redondea_a_2_decimales(self):
        r = _rubro('1000.005', '0.00', '0.00', disponible='0.00')
        svc.recalcular_disponible(r)
        self.assertEqual(r.disponible, Decimal('1000.01'))


class ValidarDisponibilidadTests(SimpleTestCase):
    def test_valor_menor_o_igual_al_disponible_no_lanza(self):
        r = _rubro('1000.00', '200.00', '100.00')  # disponible real 700
        svc.validar_disponibilidad(r, Decimal('700.00'))  # exacto: OK
        svc.validar_disponibilidad(r, Decimal('500.00'))  # menor: OK

    def test_valor_mayor_al_disponible_lanza_validation_error(self):
        r = _rubro('1000.00', '200.00', '100.00')
        with self.assertRaises(ValidationError) as ctx:
            svc.validar_disponibilidad(r, Decimal('700.01'))
        msg = str(ctx.exception)
        self.assertIn('2.1.01.01', msg)
        self.assertIn('Saldo insuficiente', msg)


class ReservarCdpTests(SimpleTestCase):
    def test_reservar_incrementa_cdps_y_recalcula_disponible(self):
        r = _rubro('1000.00', '0.00', '0.00')
        svc.reservar_cdp(r, Decimal('300.00'))
        self.assertEqual(r.cdps_certificados, Decimal('300.00'))
        self.assertEqual(r.ejecutado, Decimal('0.00'))
        self.assertEqual(r.disponible, Decimal('700.00'))

    def test_reservas_acumulativas(self):
        r = _rubro('1000.00')
        svc.reservar_cdp(r, Decimal('200.00'))
        svc.reservar_cdp(r, Decimal('150.00'))
        self.assertEqual(r.cdps_certificados, Decimal('350.00'))
        self.assertEqual(r.disponible, Decimal('650.00'))


class LiberarCdpTests(SimpleTestCase):
    def test_liberar_decrementa_cdps_y_recalcula(self):
        r = _rubro('1000.00', '0.00', '300.00')
        svc.liberar_cdp(r, Decimal('100.00'))
        self.assertEqual(r.cdps_certificados, Decimal('200.00'))
        self.assertEqual(r.disponible, Decimal('800.00'))

    def test_liberar_mas_de_lo_reservado_clampa_a_cero(self):
        r = _rubro('1000.00', '0.00', '50.00')
        svc.liberar_cdp(r, Decimal('100.00'))
        self.assertEqual(r.cdps_certificados, Decimal('0.00'))
        self.assertEqual(r.disponible, Decimal('1000.00'))


class ComprometerRpTests(SimpleTestCase):
    def test_compromiso_transfiere_de_cdps_a_ejecutado(self):
        r = _rubro('1000.00', '0.00', '300.00')  # disponible: 700
        svc.comprometer_rp(r, Decimal('300.00'))
        self.assertEqual(r.ejecutado, Decimal('300.00'))
        self.assertEqual(r.cdps_certificados, Decimal('0.00'))
        self.assertEqual(r.disponible, Decimal('700.00'))  # invariante mantenida

    def test_compromiso_parcial_deja_resto_en_cdps(self):
        r = _rubro('1000.00', '0.00', '300.00')
        svc.comprometer_rp(r, Decimal('200.00'))
        self.assertEqual(r.ejecutado, Decimal('200.00'))
        self.assertEqual(r.cdps_certificados, Decimal('100.00'))
        self.assertEqual(r.disponible, Decimal('700.00'))

    def test_compromiso_mayor_que_reserva_clampa_cdps_a_cero(self):
        r = _rubro('1000.00', '0.00', '50.00')
        svc.comprometer_rp(r, Decimal('100.00'))
        self.assertEqual(r.ejecutado, Decimal('100.00'))
        self.assertEqual(r.cdps_certificados, Decimal('0.00'))
        # disponible = 1000 - 100 - 0 = 900
        self.assertEqual(r.disponible, Decimal('900.00'))


class LiberarRpTests(SimpleTestCase):
    def test_liberacion_devuelve_de_ejecutado_a_cdps(self):
        r = _rubro('1000.00', '300.00', '0.00')
        svc.liberar_rp(r, Decimal('300.00'))
        self.assertEqual(r.ejecutado, Decimal('0.00'))
        self.assertEqual(r.cdps_certificados, Decimal('300.00'))
        self.assertEqual(r.disponible, Decimal('700.00'))

    def test_liberacion_parcial(self):
        r = _rubro('1000.00', '500.00', '0.00')
        svc.liberar_rp(r, Decimal('200.00'))
        self.assertEqual(r.ejecutado, Decimal('300.00'))
        self.assertEqual(r.cdps_certificados, Decimal('200.00'))
        self.assertEqual(r.disponible, Decimal('500.00'))


class CicloCompletoTests(SimpleTestCase):
    """
    Verifica el flujo presupuestal end-to-end:
    Rubro -> reservar CDP -> comprometer RP -> liberar RP -> liberar CDP.
    Al final el rubro debe quedar en su estado inicial.
    """

    def test_ciclo_cdp_rp_y_anulaciones_restablecen_estado(self):
        r = _rubro('1000.00')
        estado_inicial = (r.presupuesto_actual, r.ejecutado, r.cdps_certificados, r.disponible)

        svc.reservar_cdp(r, Decimal('400.00'))
        self.assertEqual(r.cdps_certificados, Decimal('400.00'))
        self.assertEqual(r.disponible, Decimal('600.00'))

        svc.comprometer_rp(r, Decimal('400.00'))
        self.assertEqual(r.ejecutado, Decimal('400.00'))
        self.assertEqual(r.cdps_certificados, Decimal('0.00'))
        self.assertEqual(r.disponible, Decimal('600.00'))

        svc.liberar_rp(r, Decimal('400.00'))
        self.assertEqual(r.ejecutado, Decimal('0.00'))
        self.assertEqual(r.cdps_certificados, Decimal('400.00'))

        svc.liberar_cdp(r, Decimal('400.00'))
        self.assertEqual(
            (r.presupuesto_actual, r.ejecutado, r.cdps_certificados, r.disponible),
            estado_inicial,
        )

    def test_invariante_se_mantiene_en_cada_paso(self):
        """disponible == presupuesto_actual - ejecutado - cdps_certificados siempre."""
        r = _rubro('1000.00')
        operaciones = [
            (svc.reservar_cdp, Decimal('250.00')),
            (svc.reservar_cdp, Decimal('150.00')),
            (svc.comprometer_rp, Decimal('300.00')),
            (svc.liberar_cdp, Decimal('100.00')),
            (svc.liberar_rp, Decimal('150.00')),
        ]
        for fn, valor in operaciones:
            fn(r, valor)
            esperado = r.presupuesto_actual - r.ejecutado - r.cdps_certificados
            self.assertEqual(
                r.disponible,
                esperado.quantize(Decimal('0.01')),
                msg=f'Invariante rota tras {fn.__name__}({valor})',
            )


class UpdateFieldsConstanteTests(SimpleTestCase):
    def test_lista_contiene_los_4_campos_esperados(self):
        self.assertEqual(
            set(svc.UPDATE_FIELDS_SALDO),
            {'ejecutado', 'cdps_certificados', 'disponible', 'updated_at'},
        )
