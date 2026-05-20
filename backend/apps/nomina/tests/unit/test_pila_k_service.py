"""
Tests unitarios para GeneradorArchivoPILAK — Planilla tipo K (Estudiantes/Pasantes).

Verifica:
- Generación correcta de registros 01 (encabezado) y 02 (cotizante)
- Solo ARL se cotiza; pensión, salud, CCF y parafiscales en cero
- Tipo cotizante 23, subtipo 00
- IBC = SMLMV vigente
- Redondeo PILA correcto (ceil/100*100)
- Novedades ING/RET
- Ajuste de días por ingreso/retiro durante el período
- Error si no hay pasantes activos

Para ejecutar:
    pytest apps/nomina/tests/unit/test_pila_k_service.py -v
"""
import math
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, Mock, patch

from apps.nomina.domain.services.pila_k_service import (
    TARIFAS_ARL,
    TIPO_DOC_PILA,
    GeneradorArchivoPILAK,
    _round_pila,
)
from django.test import TestCase

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_empresa(nit='900123456-7', razon_social='EMPRESA TEST SAS',
                  codigo_dane='11001', nombre='Empresa Test'):
    emp = Mock()
    emp.nit = nit
    emp.razon_social = razon_social
    emp.nombre = nombre
    emp.codigo_dane_municipio = codigo_dane
    return emp


def _mock_periodo(anio=2025, mes=6, fecha_inicio=None, fecha_fin=None):
    p = Mock()
    p.anio = anio
    p.mes = mes
    p.fecha_inicio = fecha_inicio or date(anio, mes, 1)
    p.fecha_fin = fecha_fin or date(anio, mes, 30)
    return p


def _mock_beneficiario(
    tipo_id='CC', numero_id='1234567890',
    primer_apellido='GOMEZ', segundo_apellido='PEREZ',
    primer_nombre='JUAN', segundo_nombre='CARLOS',
):
    b = Mock()
    b.tipo_identificacion = tipo_id
    b.numero_identificacion = numero_id
    b.primer_apellido = primer_apellido
    b.segundo_apellido = segundo_apellido
    b.primer_nombre = primer_nombre
    b.segundo_nombre = segundo_nombre
    return b


def _mock_arl(codigo_pila='14-23', codigo='14'):
    arl = Mock()
    arl.codigo_pila = codigo_pila
    arl.codigo = codigo
    return arl


def _mock_pasante(
    id=1,
    clase_riesgo='I',
    fecha_ingreso=None,
    fecha_retiro=None,
    estado='activo',
    beneficiario=None,
    arl=None,
):
    emp = Mock()
    emp.id = id
    emp.tipo_contrato = 'pasante'
    emp.clase_riesgo_arl = clase_riesgo
    emp.estado = estado
    emp.fecha_ingreso = fecha_ingreso
    emp.fecha_retiro = fecha_retiro
    emp.beneficiario = beneficiario or _mock_beneficiario()
    emp.arl = arl or _mock_arl()
    return emp


SMLMV_2025 = Decimal('1423500')


# ---------------------------------------------------------------------------
# _round_pila (función utilitaria)
# ---------------------------------------------------------------------------

class TestRoundPila(TestCase):
    """Redondeo PILA: ceil(valor/100)*100."""

    def test_multiplo_exacto_no_cambia(self):
        self.assertEqual(_round_pila(Decimal('7500')), 7500)

    def test_redondea_hacia_arriba(self):
        self.assertEqual(_round_pila(Decimal('7431')), 7500)

    def test_cero(self):
        self.assertEqual(_round_pila(Decimal('0')), 0)

    def test_un_peso_sobre_multiplo(self):
        self.assertEqual(_round_pila(Decimal('7501')), 7600)

    def test_arl_clase_i_smlmv_2025(self):
        """ARL Clase I sobre SMLMV 2025: 1423500 × 0.00522 = 7430.67 → 7500."""
        cotizacion = SMLMV_2025 * Decimal('0.00522')
        self.assertEqual(_round_pila(cotizacion), 7500)


# ---------------------------------------------------------------------------
# TIPO_DOC_PILA mapping
# ---------------------------------------------------------------------------

class TestTipoDocPila(TestCase):

    def test_cc(self):
        self.assertEqual(TIPO_DOC_PILA['CC'], 'CC')

    def test_pasaporte_mapea_a_pa(self):
        self.assertEqual(TIPO_DOC_PILA['PAS'], 'PA')

    def test_nit_mapea_a_ni(self):
        self.assertEqual(TIPO_DOC_PILA['NIT'], 'NI')


# ---------------------------------------------------------------------------
# GeneradorArchivoPILAK._detectar_novedades
# ---------------------------------------------------------------------------

class TestDetectarNovedades(TestCase):
    """Detección de novedades ING/RET."""

    def test_sin_novedades(self):
        periodo = _mock_periodo()
        emp = _mock_pasante(fecha_ingreso=date(2024, 1, 1), fecha_retiro=None)
        novedades = GeneradorArchivoPILAK._detectar_novedades(emp, periodo)
        self.assertEqual(novedades, {})

    def test_ingreso_dentro_del_periodo(self):
        periodo = _mock_periodo(fecha_inicio=date(2025, 6, 1), fecha_fin=date(2025, 6, 30))
        emp = _mock_pasante(fecha_ingreso=date(2025, 6, 15))
        novedades = GeneradorArchivoPILAK._detectar_novedades(emp, periodo)
        self.assertEqual(novedades, {'ING': 'X'})

    def test_retiro_dentro_del_periodo(self):
        periodo = _mock_periodo(fecha_inicio=date(2025, 6, 1), fecha_fin=date(2025, 6, 30))
        emp = _mock_pasante(fecha_ingreso=date(2024, 1, 1), fecha_retiro=date(2025, 6, 20))
        novedades = GeneradorArchivoPILAK._detectar_novedades(emp, periodo)
        self.assertEqual(novedades, {'RET': 'X'})

    def test_ingreso_y_retiro_en_mismo_periodo(self):
        periodo = _mock_periodo(fecha_inicio=date(2025, 6, 1), fecha_fin=date(2025, 6, 30))
        emp = _mock_pasante(fecha_ingreso=date(2025, 6, 5), fecha_retiro=date(2025, 6, 25))
        novedades = GeneradorArchivoPILAK._detectar_novedades(emp, periodo)
        self.assertIn('ING', novedades)
        self.assertIn('RET', novedades)

    def test_sin_fechas_no_genera_novedades(self):
        periodo = _mock_periodo()
        emp = _mock_pasante(fecha_ingreso=None, fecha_retiro=None)
        novedades = GeneradorArchivoPILAK._detectar_novedades(emp, periodo)
        self.assertEqual(novedades, {})


# ---------------------------------------------------------------------------
# GeneradorArchivoPILAK._registro_encabezado
# ---------------------------------------------------------------------------

class TestRegistroEncabezado(TestCase):
    """Registro tipo 01 — encabezado del aportante."""

    def _generar(self, **kwargs):
        empresa = kwargs.get('empresa', _mock_empresa())
        periodo = kwargs.get('periodo', _mock_periodo())
        codigo_sucursal = kwargs.get('codigo_sucursal', '0001')
        num_cotizantes = kwargs.get('num_cotizantes', 3)

        with patch('apps.nomina.infrastructure.models.empleados.Empleado') as MockEmpleado:
            mock_qs = MagicMock()
            primer_pasante = _mock_pasante()
            mock_qs.first.return_value = primer_pasante
            MockEmpleado.objects.filter.return_value.select_related.return_value = mock_qs

            return GeneradorArchivoPILAK._registro_encabezado(
                empresa=empresa,
                periodo=periodo,
                codigo_sucursal=codigo_sucursal,
                num_cotizantes=num_cotizantes,
            )

    def test_tipo_registro_es_01(self):
        linea = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[0], '01')

    def test_tipo_planilla_es_k(self):
        linea = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[7], 'K')

    def test_nit_se_separa_correctamente(self):
        linea = self._generar(empresa=_mock_empresa(nit='900123456-7'))
        campos = linea.split('|')
        self.assertEqual(campos[5], '900123456')
        self.assertEqual(campos[6], '7')

    def test_num_cotizantes(self):
        linea = self._generar(num_cotizantes=5)
        campos = linea.split('|')
        self.assertEqual(campos[19], '5')

    def test_razon_social_en_mayusculas(self):
        linea = self._generar(empresa=_mock_empresa(razon_social='Empresa Test'))
        campos = linea.split('|')
        self.assertEqual(campos[3], 'EMPRESA TEST')


# ---------------------------------------------------------------------------
# GeneradorArchivoPILAK._registro_cotizante
# ---------------------------------------------------------------------------

class TestRegistroCotizante(TestCase):
    """Registro tipo 02 — detalle por cotizante (solo ARL)."""

    def _generar(self, empleado=None, smmlv=SMLMV_2025, **kwargs):
        empresa = kwargs.get('empresa', _mock_empresa())
        periodo = kwargs.get('periodo', _mock_periodo(
            fecha_inicio=date(2025, 6, 1), fecha_fin=date(2025, 6, 30)))
        emp = empleado or _mock_pasante(fecha_ingreso=date(2024, 1, 1))
        return GeneradorArchivoPILAK._registro_cotizante(
            empleado=emp,
            secuencia=1,
            empresa=empresa,
            periodo=periodo,
            smmlv=smmlv,
        )

    def test_tipo_registro_es_02(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[0], '02')

    def test_tipo_cotizante_es_23(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[4], '23')

    def test_subtipo_cotizante_es_00(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[5], '00')

    def test_ibc_pension_es_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[23], '0')  # IBC pensión

    def test_cotizacion_pension_es_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[25], '0')

    def test_ibc_salud_es_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[30], '0')

    def test_cotizacion_salud_es_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[32], '0')

    def test_ibc_arl_es_smlmv(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[39], str(int(SMLMV_2025)))

    def test_cotizacion_arl_clase_i(self):
        """Clase I: 1423500 × 0.00522 = 7430.67 → 7500 (ceil PILA)."""
        linea, cot_arl = self._generar()
        self.assertEqual(cot_arl, 7500)

    def test_cotizacion_arl_clase_v(self):
        """Clase V: 1423500 × 0.06960 = 99,075.60 → 99100."""
        emp = _mock_pasante(clase_riesgo='V', fecha_ingreso=date(2024, 1, 1))
        _, cot_arl = self._generar(empleado=emp)
        expected = int(math.ceil(float(SMLMV_2025 * Decimal('0.06960')) / 100) * 100)
        self.assertEqual(cot_arl, expected)

    def test_cotizacion_ccf_es_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[45], '0')

    def test_cotizacion_sena_es_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[48], '0')

    def test_cotizacion_icbf_es_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[51], '0')

    def test_dias_arl_30_normal(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[56], '30')

    def test_dias_pension_y_salud_cero(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[54], '0')  # días pensión
        self.assertEqual(campos[55], '0')  # días salud

    def test_nombre_apellido_en_mayusculas(self):
        beneficiario = _mock_beneficiario(primer_nombre='juan', primer_apellido='gomez')
        emp = _mock_pasante(beneficiario=beneficiario, fecha_ingreso=date(2024, 1, 1))
        linea, _ = self._generar(empleado=emp)
        campos = linea.split('|')
        self.assertEqual(campos[10], 'GOMEZ')
        self.assertEqual(campos[12], 'JUAN')

    def test_tipo_documento_cc_mapea_correctamente(self):
        linea, _ = self._generar()
        campos = linea.split('|')
        self.assertEqual(campos[2], 'CC')

    def test_tipo_documento_pasaporte(self):
        beneficiario = _mock_beneficiario(tipo_id='PAS')
        emp = _mock_pasante(beneficiario=beneficiario, fecha_ingreso=date(2024, 1, 1))
        linea, _ = self._generar(empleado=emp)
        campos = linea.split('|')
        self.assertEqual(campos[2], 'PA')

    def test_ingreso_durante_periodo_ajusta_dias(self):
        """Ingreso el 15 de junio → 16 días cotizados ARL."""
        emp = _mock_pasante(fecha_ingreso=date(2025, 6, 15))
        periodo = _mock_periodo(fecha_inicio=date(2025, 6, 1), fecha_fin=date(2025, 6, 30))
        linea, _ = GeneradorArchivoPILAK._registro_cotizante(
            empleado=emp, secuencia=1, empresa=_mock_empresa(),
            periodo=periodo, smmlv=SMLMV_2025,
        )
        campos = linea.split('|')
        # 30 - 15 + 1 = 16 días
        self.assertEqual(campos[56], '16')

    def test_retiro_durante_periodo_ajusta_dias(self):
        """Retiro el 20 de junio → 20 días cotizados ARL."""
        emp = _mock_pasante(fecha_ingreso=date(2024, 1, 1), fecha_retiro=date(2025, 6, 20))
        periodo = _mock_periodo(fecha_inicio=date(2025, 6, 1), fecha_fin=date(2025, 6, 30))
        linea, _ = GeneradorArchivoPILAK._registro_cotizante(
            empleado=emp, secuencia=1, empresa=_mock_empresa(),
            periodo=periodo, smmlv=SMLMV_2025,
        )
        campos = linea.split('|')
        self.assertEqual(campos[56], '20')

    def test_codigo_arl_del_empleado(self):
        arl = _mock_arl(codigo_pila='23-01', codigo='23')
        emp = _mock_pasante(arl=arl, fecha_ingreso=date(2024, 1, 1))
        linea, _ = self._generar(empleado=emp)
        campos = linea.split('|')
        self.assertEqual(campos[37], '23-01')


# ---------------------------------------------------------------------------
# GeneradorArchivoPILAK.generar (integración con mocks)
# ---------------------------------------------------------------------------

class TestGenerarPILAK(TestCase):
    """Test de generar() completo con mocks de QuerySet."""

    def _generar_con_pasantes(self, pasantes_list, smmlv=SMLMV_2025):
        empresa = _mock_empresa()
        periodo = _mock_periodo(fecha_inicio=date(2025, 6, 1), fecha_fin=date(2025, 6, 30))

        with patch('apps.nomina.infrastructure.models.empleados.Empleado') as MockEmpleado:
            # Mock del queryset principal (generar)
            mock_qs = MagicMock()
            mock_qs.exists.return_value = len(pasantes_list) > 0
            mock_qs.count.return_value = len(pasantes_list)
            mock_qs.__iter__ = Mock(return_value=iter(pasantes_list))

            # Encadenar select_related.order_by
            mock_filter_qs = MagicMock()
            mock_filter_qs.select_related.return_value.order_by.return_value = mock_qs

            # Para _registro_encabezado (busca primer pasante con ARL)
            mock_enc_qs = MagicMock()
            if pasantes_list:
                mock_enc_qs.first.return_value = pasantes_list[0]
            else:
                mock_enc_qs.first.return_value = None
            mock_enc_filter = MagicMock()
            mock_enc_filter.select_related.return_value = mock_enc_qs

            # El primer filter() es para generar, el segundo para encabezado
            MockEmpleado.objects.filter.side_effect = [mock_filter_qs, mock_enc_filter]

            return GeneradorArchivoPILAK.generar(
                empresa=empresa,
                periodo=periodo,
                smmlv=smmlv,
            )

    def test_genera_archivo_con_un_pasante(self):
        pasante = _mock_pasante(fecha_ingreso=date(2024, 1, 1))
        resultado = self._generar_con_pasantes([pasante])

        self.assertEqual(resultado['tipo_planilla'], 'K')
        self.assertEqual(resultado['total_cotizantes'], 1)
        self.assertIn('PILA_K_2025-06', resultado['codigo'])

        lineas = resultado['contenido'].split('\n')
        self.assertEqual(len(lineas), 2)  # 1 encabezado + 1 cotizante
        self.assertTrue(lineas[0].startswith('01|'))
        self.assertTrue(lineas[1].startswith('02|'))

    def test_resumen_solo_arl(self):
        pasante = _mock_pasante(fecha_ingreso=date(2024, 1, 1))
        resultado = self._generar_con_pasantes([pasante])

        resumen = resultado['resumen']
        self.assertEqual(resumen['total_ibc_pension'], 0)
        self.assertEqual(resumen['total_ibc_salud'], 0)
        self.assertEqual(resumen['total_cotizacion_pension'], 0)
        self.assertEqual(resumen['total_cotizacion_salud'], 0)
        self.assertEqual(resumen['total_cotizacion_ccf'], 0)
        self.assertEqual(resumen['total_cotizacion_sena'], 0)
        self.assertEqual(resumen['total_cotizacion_icbf'], 0)
        self.assertEqual(resumen['total_fsp'], 0)
        self.assertGreater(resumen['total_cotizacion_arl'], 0)

    def test_cotizacion_arl_total_con_multiples_pasantes(self):
        pasantes = [
            _mock_pasante(id=i, fecha_ingreso=date(2024, 1, 1))
            for i in range(1, 4)
        ]
        resultado = self._generar_con_pasantes(pasantes)

        self.assertEqual(resultado['total_cotizantes'], 3)
        # 3 pasantes × 7500 (ARL Clase I) = 22500
        self.assertEqual(resultado['resumen']['total_cotizacion_arl'], 22500)

    def test_error_sin_pasantes(self):
        with self.assertRaises(ValueError) as ctx:
            self._generar_con_pasantes([])
        self.assertIn('No hay pasantes', str(ctx.exception))

    def test_codigo_formato_correcto(self):
        pasante = _mock_pasante(fecha_ingreso=date(2024, 1, 1))
        resultado = self._generar_con_pasantes([pasante])
        self.assertEqual(resultado['codigo'], 'PILA_K_2025-06')

    def test_periodo_formato_correcto(self):
        pasante = _mock_pasante(fecha_ingreso=date(2024, 1, 1))
        resultado = self._generar_con_pasantes([pasante])
        self.assertEqual(resultado['periodo'], '2025-06')


# ---------------------------------------------------------------------------
# Tarifas ARL por clase de riesgo
# ---------------------------------------------------------------------------

class TestTarifasARL(TestCase):
    """Verifica que las tarifas ARL del Decreto 1295/1994 están correctas."""

    def test_clase_i(self):
        self.assertEqual(TARIFAS_ARL['I'], Decimal('0.00522'))

    def test_clase_ii(self):
        self.assertEqual(TARIFAS_ARL['II'], Decimal('0.01044'))

    def test_clase_iii(self):
        self.assertEqual(TARIFAS_ARL['III'], Decimal('0.02436'))

    def test_clase_iv(self):
        self.assertEqual(TARIFAS_ARL['IV'], Decimal('0.04350'))

    def test_clase_v(self):
        self.assertEqual(TARIFAS_ARL['V'], Decimal('0.06960'))

    def test_cotizacion_clase_i_smlmv_2025(self):
        """ARL Clase I sobre SMLMV 2025 = $7,500."""
        cotizacion = _round_pila(SMLMV_2025 * TARIFAS_ARL['I'])
        self.assertEqual(cotizacion, 7500)

    def test_cotizacion_clase_ii_smlmv_2025(self):
        """ARL Clase II sobre SMLMV 2025 = $14,900."""
        cotizacion = _round_pila(SMLMV_2025 * TARIFAS_ARL['II'])
        self.assertEqual(cotizacion, 14900)
