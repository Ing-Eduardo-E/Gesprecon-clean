"""Tests del helper _construir_detalles_rubro en IntegracionPresupuestalRetroactivoService."""
from decimal import Decimal
from unittest.mock import MagicMock, patch

from apps.nomina.application.services.integracion_presupuestal_retroactivo_service import (
    IntegracionPresupuestalRetroactivoService,
)
from apps.nomina.infrastructure.models.configuracion_rubros import GrupoGasto

# Path exacto según el import real del servicio
CONF_RUBRO_PATH = (
    'apps.nomina.application.services'
    '.integracion_presupuestal_retroactivo_service.ConfiguracionRubroNomina'
)


class TestConstruirDetallesRubro:
    def test_omite_grupos_con_valor_cero(self):
        """Grupos con valor = 0 no aparecen en los detalles."""
        servicio = IntegracionPresupuestalRetroactivoService()
        advertencias = []
        mock_config = MagicMock()
        mock_config.rubro = MagicMock()

        with patch(CONF_RUBRO_PATH) as MockConf:
            MockConf.objects.filter.return_value.select_related.return_value.first.return_value = mock_config

            grupos = {
                GrupoGasto.SALARIOS: Decimal('1000000'),
                GrupoGasto.AUX_TRANSPORTE: Decimal('0'),
            }
            resultado = servicio._construir_detalles_rubro(
                empresa=MagicMock(), vigencia=2026,
                grupos_valores=grupos, advertencias=advertencias,
                tipo_operacion=None,
            )

        # Solo SALARIOS tiene valor > 0, AUX_TRANSPORTE se omite
        assert len(resultado) == 1
        assert resultado[0]['valor'] == Decimal('1000000')

    def test_agrega_advertencia_si_rubro_no_configurado(self):
        """Si no hay ConfiguracionRubroNomina para un grupo, agrega advertencia y omite."""
        servicio = IntegracionPresupuestalRetroactivoService()
        advertencias = []

        with patch(CONF_RUBRO_PATH) as MockConf:
            MockConf.objects.filter.return_value.select_related.return_value.first.return_value = None

            grupos = {GrupoGasto.SS_SALUD: Decimal('500000')}
            resultado = servicio._construir_detalles_rubro(
                empresa=MagicMock(), vigencia=2026,
                grupos_valores=grupos, advertencias=advertencias,
                tipo_operacion=None,
            )

        assert resultado == []
        assert len(advertencias) == 1
        assert 'SS_SALUD' in advertencias[0]

    def test_retorna_multiples_grupos_configurados(self):
        """Varios grupos con valor > 0 y config existente → todos aparecen en resultado."""
        servicio = IntegracionPresupuestalRetroactivoService()
        advertencias = []

        mock_config_salud = MagicMock()
        mock_config_salud.rubro = MagicMock()
        mock_config_pension = MagicMock()
        mock_config_pension.rubro = MagicMock()

        # Siempre retorna config (ambos grupos configurados)
        with patch(CONF_RUBRO_PATH) as MockConf:
            MockConf.objects.filter.return_value.select_related.return_value.first.return_value = mock_config_salud

            grupos = {
                GrupoGasto.SS_SALUD: Decimal('850000'),
                GrupoGasto.SS_PENSION: Decimal('1200000'),
            }
            resultado = servicio._construir_detalles_rubro(
                empresa=MagicMock(), vigencia=2026,
                grupos_valores=grupos, advertencias=advertencias,
                tipo_operacion=None,
            )

        assert len(resultado) == 2
        valores = {r['valor'] for r in resultado}
        assert Decimal('850000') in valores
        assert Decimal('1200000') in valores

    def test_no_agrega_advertencia_cuando_todo_ok(self):
        """Sin problemas de config → lista de advertencias permanece vacía."""
        servicio = IntegracionPresupuestalRetroactivoService()
        advertencias = []
        mock_config = MagicMock()
        mock_config.rubro = MagicMock()

        with patch(CONF_RUBRO_PATH) as MockConf:
            MockConf.objects.filter.return_value.select_related.return_value.first.return_value = mock_config

            grupos = {GrupoGasto.PARA_ICBF: Decimal('300000')}
            servicio._construir_detalles_rubro(
                empresa=MagicMock(), vigencia=2026,
                grupos_valores=grupos, advertencias=advertencias,
                tipo_operacion=None,
            )

        assert advertencias == []

    def test_dict_resultado_contiene_claves_esperadas(self):
        """Cada elemento del resultado tiene claves: rubro, valor, centro_costos."""
        servicio = IntegracionPresupuestalRetroactivoService()
        advertencias = []
        mock_config = MagicMock()
        mock_config.rubro = MagicMock()

        with patch(CONF_RUBRO_PATH) as MockConf:
            MockConf.objects.filter.return_value.select_related.return_value.first.return_value = mock_config

            grupos = {GrupoGasto.PARA_SENA: Decimal('50000')}
            resultado = servicio._construir_detalles_rubro(
                empresa=MagicMock(), vigencia=2026,
                grupos_valores=grupos, advertencias=advertencias,
                tipo_operacion=None,
            )

        assert len(resultado) == 1
        item = resultado[0]
        assert 'rubro' in item
        assert 'valor' in item
        assert 'centro_costos' in item
        assert item['centro_costos'] == ''
