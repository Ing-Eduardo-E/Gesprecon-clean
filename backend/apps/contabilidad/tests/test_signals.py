"""
Tests para los receivers de signals del módulo contabilidad.

Cubre:
  - procesar_contabilizacion_op: OPs de nómina NO deben generar PRESUPUESTO_OP
  - procesar_anulacion_op: OPs de nómina anuladas NO deben revertir PRESUPUESTO_OP

Las OPs de tipo NOMINA ya tienen su causación financiera cubierta por el
comprobante NOMINA_PERIODO (generado al aprobar el PeriodoNomina). Generar
además un PRESUPUESTO_OP provoca doble débito en cuentas de gastos de nómina.

Para ejecutar:
    python manage.py test apps.contabilidad.tests.test_signals -v 2
    pytest apps/contabilidad/tests/test_signals.py -v
"""
from unittest.mock import MagicMock, patch

import pytest

from apps.presupuestal.infrastructure.models.op.op_model import EstadoOP


def _mock_op(estado, documento_tipo=None):
    """Helper: mock de ObligacionPresupuestal con atributos mínimos."""
    op = MagicMock()
    op.estado = estado
    op.documento_tipo = documento_tipo
    op.id = 99999
    return op


# ══════════════════════════════════════════════════════════════
# procesar_contabilizacion_op
# ══════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestSignalCausacionOP:
    """
    Verifica que procesar_contabilizacion_op NO llama al motor contable
    cuando la OP es de tipo NOMINA.
    """

    def test_op_nomina_causada_no_genera_presupuesto_op(self):
        """
        BRECHA 3: OP con documento_tipo='NOMINA' en estado CAUSADA
        NO debe invocar MotorContabilidad.generar_asiento_presupuestal.

        Sin la corrección, el signal genera un PRESUPUESTO_OP duplicando
        el débito a cuentas de gastos ya registrado por NOMINA_PERIODO.
        """
        from apps.contabilidad.signals import procesar_contabilizacion_op

        op_nomina = _mock_op(estado=EstadoOP.CAUSADA, documento_tipo='NOMINA')

        with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
            procesar_contabilizacion_op(
                sender=None,
                instance=op_nomina,
                created=False,
            )
            mock_motor.generar_asiento_presupuestal.assert_not_called()

    def test_op_factura_causada_si_genera_presupuesto_op(self):
        """
        Regresión: OP con documento_tipo='FACTURA' (no nómina) en estado CAUSADA
        SÍ debe invocar MotorContabilidad.generar_asiento_presupuestal.
        """
        from apps.contabilidad.signals import procesar_contabilizacion_op

        op_factura = _mock_op(estado=EstadoOP.CAUSADA, documento_tipo='FACTURA')

        with patch(
            'apps.contabilidad.infrastructure.models.ComprobanteContable'
        ) as mock_cc:
            mock_cc.objects.filter.return_value.exists.return_value = False
            with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
                procesar_contabilizacion_op(
                    sender=None,
                    instance=op_factura,
                    created=False,
                )
                mock_motor.generar_asiento_presupuestal.assert_called_once()

    def test_op_sin_documento_tipo_causada_si_genera_presupuesto_op(self):
        """
        Regresión: OP sin documento_tipo (None) en estado CAUSADA
        SÍ debe invocar MotorContabilidad.generar_asiento_presupuestal.
        """
        from apps.contabilidad.signals import procesar_contabilizacion_op

        op_sin_tipo = _mock_op(estado=EstadoOP.CAUSADA, documento_tipo=None)

        with patch(
            'apps.contabilidad.infrastructure.models.ComprobanteContable'
        ) as mock_cc:
            mock_cc.objects.filter.return_value.exists.return_value = False
            with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
                procesar_contabilizacion_op(
                    sender=None,
                    instance=op_sin_tipo,
                    created=False,
                )
                mock_motor.generar_asiento_presupuestal.assert_called_once()

    def test_op_nomina_en_estado_elaborada_no_genera_nada(self):
        """
        OP de nómina en estado ELABORADA no debe generar comprobante alguno.
        (Estado no-CAUSADA no activa el signal de causación.)
        """
        from apps.contabilidad.signals import procesar_contabilizacion_op

        op_nomina = _mock_op(estado=EstadoOP.ELABORADA, documento_tipo='NOMINA')

        with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
            procesar_contabilizacion_op(
                sender=None,
                instance=op_nomina,
                created=False,
            )
            mock_motor.generar_asiento_presupuestal.assert_not_called()


# ══════════════════════════════════════════════════════════════
# procesar_anulacion_op
# ══════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestSignalAnulacionOP:
    """
    Verifica que procesar_anulacion_op NO llama al motor contable
    cuando la OP es de tipo NOMINA (no existe PRESUPUESTO_OP que revertir).
    """

    def test_op_nomina_anulada_no_revierte_asiento(self):
        """
        OP con documento_tipo='NOMINA' en estado ANULADA
        NO debe invocar MotorContabilidad.revertir_asiento_op.
        """
        from apps.contabilidad.signals import procesar_anulacion_op

        op_nomina = _mock_op(estado=EstadoOP.ANULADA, documento_tipo='NOMINA')

        with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
            procesar_anulacion_op(
                sender=None,
                instance=op_nomina,
                created=False,
            )
            mock_motor.revertir_asiento_op.assert_not_called()


# ══════════════════════════════════════════════════════════════
# procesar_anulacion_ingreso_reconocido
# ══════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestSignalAnulacionIngresoReconocido:
    """
    Verifica que procesar_anulacion_ingreso_reconocido genera reversión
    cuando IngresoReconocido pasa a estado ANULADO.
    """

    def test_ingreso_reconocido_anulado_genera_reversion(self):
        """
        IngresoReconocido con estado ANULADO debe invocar
        MotorContabilidad.revertir_ingreso_reconocido si existe comprobante original.
        """
        from apps.contabilidad.signals import procesar_anulacion_ingreso_reconocido
        from apps.presupuestal.infrastructure.models.ingresos.ingreso_reconocido_model import IngresoReconocido

        instance = MagicMock()
        instance.estado = IngresoReconocido.EstadoReconocimiento.ANULADO
        instance.id = 12345
        instance.empresa = MagicMock()

        with patch(
            'apps.contabilidad.infrastructure.models.ComprobanteContable'
        ) as mock_cc:
            # Simular que existe comprobante original pero no reversión
            mock_cc.objects.filter.return_value.exists.side_effect = [True, False]
            with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
                procesar_anulacion_ingreso_reconocido(
                    sender=None,
                    instance=instance,
                    created=False,
                )
                mock_motor.revertir_ingreso_reconocido.assert_called_once_with(
                    empresa=instance.empresa,
                    reconocimiento=instance,
                )

    def test_ingreso_reconocido_anulado_no_duplica_reversion(self):
        """
        Si ya existe PRESUPUESTO_INGRESO_REC_REV, no debe generar otra reversión.
        """
        from apps.contabilidad.signals import procesar_anulacion_ingreso_reconocido
        from apps.presupuestal.infrastructure.models.ingresos.ingreso_reconocido_model import IngresoReconocido

        instance = MagicMock()
        instance.estado = IngresoReconocido.EstadoReconocimiento.ANULADO
        instance.id = 12345

        with patch(
            'apps.contabilidad.infrastructure.models.ComprobanteContable'
        ) as mock_cc:
            # Simular que existe tanto el original como la reversión
            mock_cc.objects.filter.return_value.exists.side_effect = [True, True]
            with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
                procesar_anulacion_ingreso_reconocido(
                    sender=None,
                    instance=instance,
                    created=False,
                )
                mock_motor.revertir_ingreso_reconocido.assert_not_called()

    def test_ingreso_reconocido_estado_reconocido_no_revierte(self):
        """
        IngresoReconocido en estado RECONOCIDO no activa la reversión.
        """
        from apps.contabilidad.signals import procesar_anulacion_ingreso_reconocido
        from apps.presupuestal.infrastructure.models.ingresos.ingreso_reconocido_model import IngresoReconocido

        instance = MagicMock()
        instance.estado = IngresoReconocido.EstadoReconocimiento.RECONOCIDO

        with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
            procesar_anulacion_ingreso_reconocido(
                sender=None,
                instance=instance,
                created=False,
            )
            mock_motor.revertir_ingreso_reconocido.assert_not_called()


# ══════════════════════════════════════════════════════════════
# procesar_anulacion_ingreso_recaudado
# ══════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestSignalAnulacionIngresoRecaudado:
    """
    Verifica que procesar_anulacion_ingreso_recaudado genera reversión
    cuando IngresoRecaudado pasa a estado ANULADO.
    """

    def test_ingreso_recaudado_anulado_genera_reversion(self):
        """
        IngresoRecaudado con estado ANULADO debe invocar
        MotorContabilidad.revertir_ingreso_recaudado si existe comprobante original.
        """
        from apps.contabilidad.signals import procesar_anulacion_ingreso_recaudado
        from apps.presupuestal.infrastructure.models.ingresos.ingreso_recaudado_model import IngresoRecaudado

        instance = MagicMock()
        instance.estado = IngresoRecaudado.EstadoRecaudo.ANULADO
        instance.id = 67890
        instance.empresa = MagicMock()

        with patch(
            'apps.contabilidad.infrastructure.models.ComprobanteContable'
        ) as mock_cc:
            mock_cc.objects.filter.return_value.exists.side_effect = [True, False]
            with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
                procesar_anulacion_ingreso_recaudado(
                    sender=None,
                    instance=instance,
                    created=False,
                )
                mock_motor.revertir_ingreso_recaudado.assert_called_once_with(
                    empresa=instance.empresa,
                    recaudo=instance,
                )

    def test_ingreso_recaudado_anulado_no_duplica_reversion(self):
        """
        Si ya existe PRESUPUESTO_INGRESO_RCA_REV, no debe generar otra reversión.
        """
        from apps.contabilidad.signals import procesar_anulacion_ingreso_recaudado
        from apps.presupuestal.infrastructure.models.ingresos.ingreso_recaudado_model import IngresoRecaudado

        instance = MagicMock()
        instance.estado = IngresoRecaudado.EstadoRecaudo.ANULADO
        instance.id = 67890

        with patch(
            'apps.contabilidad.infrastructure.models.ComprobanteContable'
        ) as mock_cc:
            mock_cc.objects.filter.return_value.exists.side_effect = [True, True]
            with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
                procesar_anulacion_ingreso_recaudado(
                    sender=None,
                    instance=instance,
                    created=False,
                )
                mock_motor.revertir_ingreso_recaudado.assert_not_called()

    def test_ingreso_recaudado_estado_recaudado_no_revierte(self):
        """
        IngresoRecaudado en estado RECAUDADO no activa la reversión.
        """
        from apps.contabilidad.signals import procesar_anulacion_ingreso_recaudado
        from apps.presupuestal.infrastructure.models.ingresos.ingreso_recaudado_model import IngresoRecaudado

        instance = MagicMock()
        instance.estado = IngresoRecaudado.EstadoRecaudo.RECAUDADO

        with patch('apps.contabilidad.signals.MotorContabilidad') as mock_motor:
            procesar_anulacion_ingreso_recaudado(
                sender=None,
                instance=instance,
                created=False,
            )
            mock_motor.revertir_ingreso_recaudado.assert_not_called()


# ══════════════════════════════════════════════════════════════
# procesar_cierre_contingencia_liquidacion (Contratación)
# ══════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestSignalCierreContingenciaLiquidacion:
    """
    Verifica que revertir_contingencia_contrato es invocable correctamente.
    El signal real requiere LiquidacionModel registrado en Django,
    aquí validamos la lógica del motor.
    """

    def test_revertir_contingencia_contrato_invocacion(self):
        """
        MotorContabilidad.revertir_contingencia_contrato delega a
        revertir_comprobante con referencia_modulo='CONTRATACION_CONTRATO'.
        """
        contrato_mock = MagicMock()
        contrato_mock.id = 555
        contrato_mock.empresa = MagicMock()
        contrato_mock.numero_contrato = 'CT-2025-001'

        liquidacion_mock = MagicMock()
        liquidacion_mock.numero_liquidacion = 'LIQ-2025-001'

        with patch(
            'apps.contabilidad.domain.services.motor_contabilidad.MotorContabilidad.revertir_comprobante'
        ) as mock_revertir:
            from apps.contabilidad.domain.services.motor_contabilidad import MotorContabilidad
            MotorContabilidad.revertir_contingencia_contrato(
                empresa=contrato_mock.empresa,
                contrato=contrato_mock,
                liquidacion=liquidacion_mock,
            )
            mock_revertir.assert_called_once_with(
                empresa=contrato_mock.empresa,
                referencia_modulo='CONTRATACION_CONTRATO',
                referencia_id=555,
                motivo='Liquidación LIQ-2025-001 del Contrato CT-2025-001',
            )
