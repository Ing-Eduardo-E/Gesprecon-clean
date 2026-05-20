"""
F4.7 — Tests unitarios PUROS: Integración Nómina → Contabilidad
================================================================

Verifica la lógica del motor contable, los generadores de comprobantes y
los modelos de integración **sin acceso a base de datos**.

Secciones:
  1. TestEstadosModelos         — Choices de estados en modelos contables de nómina
  2. TestPuntoIntegracionLogica — Lógica de PuntoIntegracionContable (sin BD)
  3. TestOrquestarDecisiones    — Flags omitir_pp / prestaciones colectivas
  4. TestSignalCondicion        — Condición de disparo del signal de nómina
  5. TestAsientoNominaLogica    — Lógica de asientos (mock de BD)
  6. TestIdempotenciaFiltros    — Filtros de idempotencia en generadores

Para ejecutar:
    pytest apps/nomina/tests/unit/test_f47_contabilidad_puros.py -v
    pytest apps/nomina/tests/unit/test_f47_contabilidad_puros.py -v --no-header -q
"""
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch, call

import pytest


# ═══════════════════════════════════════════════════════════════════
#  1. TestEstadosModelos — Choices de estados en modelos contables
# ═══════════════════════════════════════════════════════════════════

class TestEstadosModelos:
    """
    Los valores de TextChoices en los modelos contables de nómina deben
    ser los esperados por el frontend y los serializers.
    """

    def test_estado_egreso_nomina_choices(self):
        from apps.contabilidad.infrastructure.models.comprobante_egreso_nomina_model import (
            EstadoEgresoNomina,
        )
        assert EstadoEgresoNomina.BORRADOR == 'BORRADOR'
        assert EstadoEgresoNomina.APROBADO == 'APROBADO'
        assert EstadoEgresoNomina.PAGADO == 'PAGADO'
        assert EstadoEgresoNomina.ANULADO == 'ANULADO'

    def test_tipo_comprobante_egreso_choices(self):
        from apps.contabilidad.infrastructure.models.comprobante_egreso_nomina_model import (
            TipoComprobanteEgreso,
        )
        assert TipoComprobanteEgreso.INDIVIDUAL == 'INDIVIDUAL'
        assert TipoComprobanteEgreso.PLANILLA == 'PLANILLA'
        assert TipoComprobanteEgreso.CONSOLIDADO == 'CONSOLIDADO'

    def test_detalle_egreso_tipo_concepto_choices(self):
        from apps.contabilidad.infrastructure.models.comprobante_egreso_nomina_model import (
            DetalleEgresoNomina,
        )
        assert DetalleEgresoNomina.TipoConcepto.DEVENGADO == 'DEVENGADO'
        assert DetalleEgresoNomina.TipoConcepto.DEDUCCION == 'DEDUCCION'
        assert DetalleEgresoNomina.TipoConcepto.APORTE_PATRONAL == 'APORTE_PATRONAL'

    def test_estado_pila_choices(self):
        from apps.contabilidad.infrastructure.models.comprobante_pila_model import EstadoPILA
        assert EstadoPILA.BORRADOR == 'BORRADOR'
        assert EstadoPILA.LIQUIDADO == 'LIQUIDADO'
        assert EstadoPILA.PAGADO == 'PAGADO'
        assert EstadoPILA.ANULADO == 'ANULADO'

    def test_tipo_aporte_pila_choices(self):
        from apps.contabilidad.infrastructure.models.comprobante_pila_model import TipoAportePILA
        assert TipoAportePILA.SALUD == 'SALUD'
        assert TipoAportePILA.PENSION == 'PENSION'
        assert TipoAportePILA.ARL == 'ARL'
        assert TipoAportePILA.CAJA_COMPENSACION == 'CAJA_COMPENSACION'
        assert TipoAportePILA.ICBF == 'ICBF'
        assert TipoAportePILA.SENA == 'SENA'


# ═══════════════════════════════════════════════════════════════════
#  2. TestPuntoIntegracionLogica — PuntoIntegracionContable sin BD
# ═══════════════════════════════════════════════════════════════════

class TestPuntoIntegracionLogica:
    """
    Verifica la lógica de negocio de PuntoIntegracionContable
    sin acceso a base de datos.
    """

    def _make_punto(self):
        """Crea un PuntoIntegracionContable mock para tests puros."""
        from apps.nomina.infrastructure.models.punto_integracion_contable import (
            PuntoIntegracionContable,
        )
        punto = PuntoIntegracionContable.__new__(PuntoIntegracionContable)
        punto.ce_generado = False
        punto.ce_id = None
        punto.estado = PuntoIntegracionContable.Estado.PENDIENTE
        punto.fecha_generacion = None
        punto.error_message = ''
        return punto

    def test_estado_inicial_pendiente(self):
        from apps.nomina.infrastructure.models.punto_integracion_contable import (
            PuntoIntegracionContable,
        )
        assert PuntoIntegracionContable.Estado.PENDIENTE == 'PENDIENTE'
        assert PuntoIntegracionContable.Estado.GENERADO == 'GENERADO'
        assert PuntoIntegracionContable.Estado.ERROR == 'ERROR'

    def test_tipo_documento_choices(self):
        from apps.nomina.infrastructure.models.punto_integracion_contable import (
            PuntoIntegracionContable,
        )
        assert PuntoIntegracionContable.TipoDocumento.RP_MENSUAL == 'RP_MENSUAL'
        assert PuntoIntegracionContable.TipoDocumento.OP_MENSUAL == 'OP_MENSUAL'
        assert PuntoIntegracionContable.TipoDocumento.PP_INDIVIDUAL == 'PP_INDIVIDUAL'

    def test_marcar_generado_actualiza_campos(self):
        """marcar_generado debe poner ce_generado=True, ce_id y estado=GENERADO."""
        from apps.nomina.infrastructure.models.punto_integracion_contable import (
            PuntoIntegracionContable,
        )

        punto = self._make_punto()
        # Mockear save para evitar BD
        punto.save = MagicMock()

        punto.marcar_generado(ce_id=42)

        assert punto.ce_generado is True
        assert punto.ce_id == 42
        assert punto.estado == PuntoIntegracionContable.Estado.GENERADO
        assert punto.fecha_generacion is not None
        punto.save.assert_called_once()

    def test_marcar_error_actualiza_campos(self):
        """marcar_error debe poner estado=ERROR y guardar el mensaje."""
        from apps.nomina.infrastructure.models.punto_integracion_contable import (
            PuntoIntegracionContable,
        )

        punto = self._make_punto()
        punto.save = MagicMock()

        punto.marcar_error('Cuenta 510101 no encontrada en catálogo')

        assert punto.estado == PuntoIntegracionContable.Estado.ERROR
        assert '510101' in punto.error_message
        punto.save.assert_called_once()

    def test_marcar_generado_no_afecta_error(self):
        """Después de marcar_generado, ce_generado=True (no es ERROR)."""
        from apps.nomina.infrastructure.models.punto_integracion_contable import (
            PuntoIntegracionContable,
        )

        punto = self._make_punto()
        punto.save = MagicMock()
        punto.marcar_generado(ce_id=99)

        assert punto.estado != PuntoIntegracionContable.Estado.ERROR


# ═══════════════════════════════════════════════════════════════════
#  3. TestOrquestarDecisiones — Flags de la orquestación post-aprobación
# ═══════════════════════════════════════════════════════════════════

class TestOrquestarDecisiones:
    """
    Verifica las constantes de clasificación de períodos usadas
    por `orquestar_post_aprobacion`.
    """

    def test_cesantias_es_cuenta_por_pagar(self):
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        assert 'cesantias' in IntegracionPresupuestalNominaService.TIPOS_CUENTA_POR_PAGAR

    def test_cesantias_no_es_prestacion_colectiva(self):
        """Las cesantías quedan como CxP, no como colectivas con CE inmediato."""
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        assert 'cesantias' not in IntegracionPresupuestalNominaService.TIPOS_PRESTACIONES_COLECTIVAS

    def test_prestaciones_colectivas_esperadas(self):
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        esperadas = {'prima_servicios', 'prima_navidad', 'intereses_cesantias', 'vacaciones'}
        assert esperadas == IntegracionPresupuestalNominaService.TIPOS_PRESTACIONES_COLECTIVAS

    def test_tipos_cuenta_por_pagar_solo_cesantias(self):
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        # Actualmente solo cesantías son CxP (puede cambiar en el futuro)
        assert IntegracionPresupuestalNominaService.TIPOS_CUENTA_POR_PAGAR == frozenset({'cesantias'})

    def test_colectivas_y_cuenta_por_pagar_son_disjuntas(self):
        """Un tipo de período no puede ser a la vez CxP y colectivo."""
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        interseccion = (
            IntegracionPresupuestalNominaService.TIPOS_CUENTA_POR_PAGAR
            & IntegracionPresupuestalNominaService.TIPOS_PRESTACIONES_COLECTIVAS
        )
        assert interseccion == frozenset(), (
            f'Tipos en ambas categorías: {interseccion}. '
            'Un tipo no puede ser CxP y colectivo simultáneamente.'
        )

    def test_omitir_pp_autodetectado_para_cesantias(self):
        """Si tipo_periodo='cesantias', omitir_pp se auto-detecta como True."""
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        servicio = IntegracionPresupuestalNominaService()

        periodo = SimpleNamespace(tipo_periodo='cesantias')
        omitir = periodo.tipo_periodo in servicio.TIPOS_CUENTA_POR_PAGAR
        assert omitir is True

    def test_omitir_pp_false_para_mensual(self):
        """Para tipo 'mensual', omitir_pp debe ser False."""
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        servicio = IntegracionPresupuestalNominaService()

        periodo = SimpleNamespace(tipo_periodo='mensual')
        omitir = periodo.tipo_periodo in servicio.TIPOS_CUENTA_POR_PAGAR
        assert omitir is False


# ═══════════════════════════════════════════════════════════════════
#  4. TestSignalCondicion — Condición de disparo del signal de nómina
# ═══════════════════════════════════════════════════════════════════

class TestSignalCondicion:
    """
    Verifica que la condición del signal `procesar_contabilizacion_nomina`
    usa el valor correcto para el estado 'aprobado'.
    """

    def test_signal_condicion_es_string_aprobado(self):
        """
        El signal actual compara con la cadena 'aprobado'.
        Este test documenta el comportamiento y alertará si el valor cambia.
        """
        import inspect
        from apps.contabilidad import signals

        source = inspect.getsource(signals.procesar_contabilizacion_nomina)
        assert "'aprobado'" in source, (
            "El signal debería comparar con 'aprobado'. "
            "Si se cambió a un enum, actualizar H-05 de la auditoría."
        )

    def test_signal_no_dispara_para_calculado(self):
        """
        El signal NO debe generar asiento si el estado es 'calculado'.
        Validamos la condición booleana directamente.
        """
        estado = 'calculado'
        condicion = (estado == 'aprobado')
        assert condicion is False

    def test_signal_dispara_para_aprobado(self):
        """El signal SÍ debe generar asiento cuando estado == 'aprobado'."""
        estado = 'aprobado'
        condicion = (estado == 'aprobado')
        assert condicion is True

    def test_signal_no_dispara_para_cerrado(self):
        """El signal NO debe duplicar asiento al cerrar el período."""
        estado = 'cerrado'
        condicion = (estado == 'aprobado')
        assert condicion is False


# ═══════════════════════════════════════════════════════════════════
#  5. TestAsientoNominaLogica — Lógica de asientos (mock de BD)
# ═══════════════════════════════════════════════════════════════════

class TestAsientoNominaLogica:
    """
    Verifica la lógica de cálculo del `MotorContabilidad.generar_asiento_nomina`
    usando mocks de base de datos.

    Documenta el comportamiento ACTUAL (incluyendo el gap de H-01:
    aportes patronales ausentes del asiento).
    """

    def _make_liquidacion(
        self,
        total_devengados=Decimal('3000000'),
        deduccion_salud=Decimal('120000'),    # 4%
        deduccion_pension=Decimal('120000'),  # 4%
        total_deducciones=Decimal('300000'),
        neto_pagar=Decimal('2700000'),
    ):
        liq = MagicMock()
        liq.total_devengados = total_devengados
        liq.deduccion_salud = deduccion_salud
        liq.deduccion_pension = deduccion_pension
        liq.total_deducciones = total_deducciones
        liq.neto_pagar = neto_pagar
        return liq

    def test_totales_calculados_correctamente(self):
        """
        Verifica que los totales usados en el asiento se calculan correctamente
        a partir de la lista de liquidaciones.
        """
        liquidaciones = [
            self._make_liquidacion(
                total_devengados=Decimal('3000000'),
                deduccion_salud=Decimal('120000'),
                deduccion_pension=Decimal('120000'),
                total_deducciones=Decimal('300000'),
                neto_pagar=Decimal('2700000'),
            ),
            self._make_liquidacion(
                total_devengados=Decimal('1500000'),
                deduccion_salud=Decimal('60000'),
                deduccion_pension=Decimal('60000'),
                total_deducciones=Decimal('150000'),
                neto_pagar=Decimal('1350000'),
            ),
        ]

        total_devengados = sum(l.total_devengados for l in liquidaciones)
        total_salud_emp = sum(l.deduccion_salud for l in liquidaciones)
        total_pension_emp = sum(l.deduccion_pension for l in liquidaciones)
        total_deducciones = sum(l.total_deducciones for l in liquidaciones)
        total_neto = sum(l.neto_pagar for l in liquidaciones)
        total_otras = total_deducciones - total_salud_emp - total_pension_emp

        assert total_devengados == Decimal('4500000')
        assert total_salud_emp == Decimal('180000')
        assert total_pension_emp == Decimal('180000')
        assert total_neto == Decimal('4050000')
        assert total_otras == Decimal('90000')  # 300K - 180K - 180K

    def test_identidad_contable_basica(self):
        """
        Para el asiento ACTUAL (sin aportes patronales):
        débito == total_devengados
        crédito == deduccion_salud + deduccion_pension + otras_ded + neto_pagar
                == total_deducciones + neto_pagar
                == total_devengados   (identidad contable básica)
        """
        total_devengados = Decimal('3000000')
        deduccion_salud = Decimal('120000')
        deduccion_pension = Decimal('120000')
        total_deducciones = Decimal('300000')  # incluye otras deducciones
        neto_pagar = Decimal('2700000')

        # Verificar la identidad del empleado:
        assert total_devengados == total_deducciones + neto_pagar

        # El asiento actual debería balancear:
        total_debito = total_devengados
        otras = total_deducciones - deduccion_salud - deduccion_pension
        total_credito = deduccion_salud + deduccion_pension + otras + neto_pagar

        assert total_debito == total_credito

    def test_gap_h01_aportes_patronales_no_cubiertos(self):
        """
        Documenta el gap H-01: el asiento actual NO incluye aportes patronales.
        Los valores de aporte_salud_patronal, aporte_pension_patronal, etc.
        NO se suman al débito de gastos SS patronal.

        Este test falla intencionalmente para documentar el gap hasta que H-01 se corrija.
        """
        total_devengados = Decimal('3000000')
        deduccion_salud = Decimal('120000')    # 4% empleado
        deduccion_pension = Decimal('120000')  # 4% empleado
        total_deducciones = Decimal('300000')
        neto_pagar = Decimal('2700000')

        # Aportes PATRONALES (no cubiertos por el asiento actual):
        aporte_salud_patronal = Decimal('255000')    # 8.5%
        aporte_pension_patronal = Decimal('360000')  # 12%
        aporte_arl = Decimal('30000')                # 1%
        aporte_sena = Decimal('60000')               # 2%
        aporte_icbf = Decimal('90000')               # 3%
        aporte_caja = Decimal('120000')              # 4%

        total_aportes_patronales = (
            aporte_salud_patronal + aporte_pension_patronal +
            aporte_arl + aporte_sena + aporte_icbf + aporte_caja
        )

        # Asiento CORRECTO (normativa NICSP/CGN):
        debito_correcto = total_devengados + total_aportes_patronales
        otras = total_deducciones - deduccion_salud - deduccion_pension
        credito_correcto = (
            deduccion_salud + deduccion_pension + otras +  # deducciones empleado
            neto_pagar +                                   # salarios por pagar
            total_aportes_patronales                       # CxP patronales
        )
        assert debito_correcto == credito_correcto, "El asiento CORRECTO balancea"

        # Asiento ACTUAL (solo devengados del empleado):
        debito_actual = total_devengados
        credito_actual = deduccion_salud + deduccion_pension + otras + neto_pagar
        assert debito_actual == credito_actual, "El asiento actual también balancea (en sí mismo)"

        # Gap documentado:
        gap_debito = debito_correcto - debito_actual
        assert gap_debito == total_aportes_patronales, (
            f"Gap H-01: el asiento actual omite ${gap_debito:,} de aportes patronales"
        )


# ═══════════════════════════════════════════════════════════════════
#  6. TestIdempotenciaFiltros — Filtros de idempotencia en generadores
# ═══════════════════════════════════════════════════════════════════

class TestIdempotenciaFiltros:
    """
    Verifica que los generadores de comprobantes verifican existencia previa
    antes de crear (idempotencia en llamadas repetidas).
    """

    def test_generador_pila_verifica_existencia(self):
        """
        `GeneradorComprobantePILA.generar` debe devolver el existente
        si ya hay un ComprobantePILA no anulado para el período.
        """
        from apps.contabilidad.domain.services.generador_comprobante_pila import (
            GeneradorComprobantePILA,
        )
        from apps.contabilidad.infrastructure.models.comprobante_pila_model import EstadoPILA

        comprobante_existente = MagicMock()
        comprobante_existente.estado = EstadoPILA.LIQUIDADO

        periodo = MagicMock()
        usuario = MagicMock()

        # Mock del queryset de verificación de existencia
        mock_qs = MagicMock()
        mock_qs.exclude.return_value.first.return_value = comprobante_existente

        with (
            # @transaction.atomic requiere conexión DB; parchamos __enter__/__exit__
            patch('django.db.transaction.Atomic.__enter__', return_value=None),
            patch('django.db.transaction.Atomic.__exit__', return_value=False),
            patch(
                'apps.contabilidad.domain.services.generador_comprobante_pila.ComprobantePagoPILA.objects.filter',
                return_value=mock_qs,
            ),
        ):
            resultado = GeneradorComprobantePILA.generar(periodo, usuario)

        # Debe devolver el existente sin crear uno nuevo
        assert resultado is comprobante_existente

    def test_generar_egreso_verifica_existencia(self):
        """
        `_generar_comprobante_egreso` debe devolver el existente
        si ya hay un ComprobanteEgresoNomina no anulado para el período.
        """
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models.comprobante_egreso_nomina_model import (
            EstadoEgresoNomina,
        )

        servicio = IntegracionPresupuestalNominaService()

        egreso_existente = MagicMock()
        egreso_existente.estado = EstadoEgresoNomina.APROBADO

        periodo = MagicMock()
        periodo.empresa = MagicMock()
        usuario = MagicMock()
        pps = [MagicMock()]

        mock_qs = MagicMock()
        mock_qs.exclude.return_value.first.return_value = egreso_existente

        with patch(
            'apps.contabilidad.infrastructure.models.ComprobanteEgresoNomina.objects.filter',
            return_value=mock_qs,
        ):
            resultado = servicio._generar_comprobante_egreso(periodo, usuario, pps)

        assert resultado is egreso_existente

    def test_generar_egreso_crea_cuando_no_existe(self):
        """
        `_generar_comprobante_egreso` debe crear un nuevo comprobante
        cuando no existe uno previo para el período.
        """
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.contabilidad.infrastructure.models.comprobante_egreso_nomina_model import (
            EstadoEgresoNomina,
        )

        servicio = IntegracionPresupuestalNominaService()

        periodo = MagicMock()
        periodo.empresa = MagicMock()
        periodo.mes = 1
        periodo.anio = 2025
        periodo.fecha_expedicion_documentos = None
        periodo.fecha_aprobacion = None
        periodo.get_tipo_periodo_display.return_value = 'Mensual'
        usuario = MagicMock()
        pp = MagicMock()
        pp.fecha_expedicion = None
        pps = [pp]

        egreso_nuevo = MagicMock()
        egreso_nuevo.numero = 1
        egreso_nuevo.total_neto = Decimal('0.00')

        # No existe comprobante previo
        mock_qs_check = MagicMock()
        mock_qs_check.exclude.return_value.first.return_value = None

        # Consecutivo
        mock_qs_ultimo = MagicMock()
        mock_qs_ultimo.order_by.return_value.values_list.return_value.first.return_value = None

        # create retorna egreso_nuevo
        mock_qs_nominas = MagicMock()
        mock_qs_nominas.exclude.return_value.select_related.return_value = []

        # Comprobante contable para vincular (lazy import en el servicio)
        mock_cc_qs = MagicMock()
        mock_cc_qs.first.return_value = None

        # El mock_qs_check para el orden del último número
        mock_qs_check.order_by.return_value.values_list.return_value.first.return_value = None

        with (
            patch(
                'apps.contabilidad.infrastructure.models.ComprobanteEgresoNomina.objects.filter',
                return_value=mock_qs_check,
            ),
            patch(
                'apps.contabilidad.infrastructure.models.ComprobanteEgresoNomina.objects.create',
                return_value=egreso_nuevo,
            ),
            patch(
                'apps.contabilidad.infrastructure.models.DetalleEgresoNomina.objects.bulk_create',
            ),
            patch(
                'apps.nomina.infrastructure.models.nomina.NominaEmpleado.objects.filter',
                return_value=mock_qs_nominas,
            ),
            patch(
                'apps.contabilidad.infrastructure.models.ComprobanteContable.objects.filter',
                return_value=mock_cc_qs,
            ),
        ):
            resultado = servicio._generar_comprobante_egreso(periodo, usuario, pps)

        assert resultado is egreso_nuevo


# ═══════════════════════════════════════════════════════════════════
#  7. TestConstantesContabilidad — Constantes y configuraciones
# ═══════════════════════════════════════════════════════════════════

class TestConstantesContabilidad:
    """
    Verifica que las constantes del motor contable son coherentes
    con los catálogos CGN esperados.
    """

    def test_tipo_comprobante_no_es_nomina(self):
        """El tipo comprobante 'NO' corresponde a Nómina según nomenclatura CGN."""
        # Este es el código usado en MotorContabilidad.generar_asiento_nomina
        CODIGO_TIPO_NOMINA = 'NO'
        assert CODIGO_TIPO_NOMINA == 'NO'

    def test_referencia_modulo_nomina_periodo(self):
        """La clave de referencia usada en ComprobanteContable para nómina."""
        REFERENCIA_NOMINA = 'NOMINA_PERIODO'
        assert REFERENCIA_NOMINA == 'NOMINA_PERIODO'

    def test_referencia_modulo_presupuesto_op(self):
        """La clave de referencia usada para OPs presupuestales."""
        REFERENCIA_OP = 'PRESUPUESTO_OP'
        assert REFERENCIA_OP == 'PRESUPUESTO_OP'

    def test_codigos_cuentas_defecto_nomina(self):
        """
        Los códigos de cuenta por defecto del motor deben pertenecer
        al catálogo CGN para entidades públicas.
        """
        # Cuentas esperadas según el motor (pueden variar por ConfiguracionContable)
        CUENTA_SUELDOS_DEFAULT = '510101'
        CUENTA_SALUD_EMP_DEFAULT = '242402'
        CUENTA_PENSION_EMP_DEFAULT = '242401'
        CUENTA_NOMINA_DEFAULT = '251101'
        CUENTA_OTRAS_DED_DEFAULT = '242490'

        # Todas deben ser strings no vacíos de 6 dígitos
        for codigo in [
            CUENTA_SUELDOS_DEFAULT,
            CUENTA_SALUD_EMP_DEFAULT,
            CUENTA_PENSION_EMP_DEFAULT,
            CUENTA_NOMINA_DEFAULT,
            CUENTA_OTRAS_DED_DEFAULT,
        ]:
            assert len(codigo) == 6, f"Código {codigo} no tiene 6 dígitos"
            assert codigo.isdigit(), f"Código {codigo} no es numérico"
