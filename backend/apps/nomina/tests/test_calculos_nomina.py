"""
Tests unitarios para las funciones de cálculo de nómina
Sistema de Gestión de Nómina para Entidades Públicas - Colombia 2025

NOTA: Este sistema está configurado para SECTOR PÚBLICO (Personería Municipal)
- ICBF y SENA NO están exonerados (Ley 1607/2012 no aplica a entidades públicas)
- Bonificación/Prima usa reglas especiales (50% ≤2 SMLMV, 35% >2 SMLMV)
- Aportes se redondean al múltiplo de 100 superior (estándar PILA/ASOPAGOS)

Normativa aplicable:
- Decreto 1045/1978 (Prestaciones sociales sector público)
- Decreto 330/2018 (Sistema salarial empleados públicos)
- Decreto 473/2022 (Tope aportes salud)
- Ley 1393/2010 (IBC pagos no salariales)
"""

from apps.nomina.domain.constants.nomina_constants import (
    DIAS_MES,
    HORAS_MES,
    PARAMETROS_2025,
    PORCENTAJES_ARL,
    PORCENTAJES_SEGURIDAD_SOCIAL,
    RECARGOS,
)

# Importar servicios de dominio
from apps.nomina.domain.services import (
    calcular_aportes_patronales,
    calcular_auxilio_transporte,
    calcular_fsp,
    calcular_horas_extras_diurnas,
    calcular_horas_extras_dominicales_diurnas,
    calcular_horas_extras_dominicales_nocturnas,
    calcular_horas_extras_nocturnas,
    calcular_ibc,
    calcular_pension_empleado,
    calcular_provisiones_mensuales,
    calcular_recargo_dominical_festivo,
    calcular_recargo_nocturno,
    calcular_retencion_fuente,
    calcular_salario_basico,
    calcular_salud_empleado,
    calcular_valor_hora,
    redondear_a_pila,
)
from django.test import TestCase


class TestParametrosColombia2025(TestCase):
    """Tests para verificar los parámetros legales 2025"""
    
    def test_smlmv_correcto_2025(self):
        """Debe tener el SMLMV correcto para 2025"""
        self.assertEqual(PARAMETROS_2025.SMLMV, 1423500)
    
    def test_auxilio_transporte_correcto_2025(self):
        """Debe tener el auxilio de transporte correcto para 2025"""
        self.assertEqual(PARAMETROS_2025.AUXILIO_TRANSPORTE, 200000)
    
    def test_uvt_correcto_2025(self):
        """Debe tener el UVT correcto para 2025"""
        self.assertEqual(PARAMETROS_2025.UVT, 49799)
    
    def test_tope_maximo_ibc_25_smlmv(self):
        """Debe tener el tope máximo de IBC correcto (25 SMLMV)"""
        self.assertEqual(PARAMETROS_2025.TOPE_MAXIMO_IBC, 1423500 * 25)
    
    def test_tope_minimo_ibc_1_smlmv(self):
        """Debe tener el tope mínimo de IBC correcto (1 SMLMV)"""
        self.assertEqual(PARAMETROS_2025.TOPE_MINIMO_IBC, 1423500)


class TestRedondearAPila(TestCase):
    """Tests para el redondeo PILA (al múltiplo de 100 superior)"""
    
    def test_redondear_hacia_arriba_multiplo_100(self):
        """Debe redondear hacia arriba al múltiplo de 100 más cercano"""
        self.assertEqual(redondear_a_pila(56940), 57000)
        self.assertEqual(redondear_a_pila(56901), 57000)
        self.assertEqual(redondear_a_pila(57000), 57000)
        self.assertEqual(redondear_a_pila(57001), 57100)
    
    def test_manejar_valores_exactos(self):
        """Debe manejar valores exactos"""
        self.assertEqual(redondear_a_pila(100), 100)
        self.assertEqual(redondear_a_pila(200), 200)
    
    def test_manejar_valores_pequenos(self):
        """Debe manejar valores pequeños"""
        self.assertEqual(redondear_a_pila(1), 100)
        self.assertEqual(redondear_a_pila(99), 100)


class TestCalcularValorHora(TestCase):
    """Tests para el cálculo del valor hora"""
    
    def test_valor_hora_salario_minimo(self):
        """Debe calcular correctamente el valor hora para salario mínimo"""
        valor_hora = calcular_valor_hora(1423500)
        # 1423500 / 240 = 5931.25, redondeado = 5931
        self.assertEqual(valor_hora, round(1423500 / HORAS_MES))
    
    def test_valor_hora_tres_millones(self):
        """Debe calcular correctamente el valor hora para salario de 3 millones"""
        valor_hora = calcular_valor_hora(3000000)
        # 3000000 / 240 = 12500 (exacto)
        self.assertEqual(valor_hora, 12500)
    
    def test_divisor_240_horas_mensuales(self):
        """Debe usar 240 horas mensuales como divisor"""
        self.assertEqual(HORAS_MES, 240)


class TestCalcularSalarioBasico(TestCase):
    """Tests para el cálculo del salario básico proporcional"""
    
    def test_salario_completo_30_dias(self):
        """Debe calcular salario completo para 30 días trabajados"""
        salario = calcular_salario_basico(1423500, 30)
        self.assertEqual(salario, 1423500)
    
    def test_salario_proporcional_15_dias(self):
        """Debe calcular salario proporcional para 15 días trabajados"""
        salario = calcular_salario_basico(1423500, 15)
        self.assertEqual(salario, round(1423500 * 15 / DIAS_MES))
    
    def test_salario_proporcional_1_dia(self):
        """Debe calcular salario proporcional para 1 día trabajado"""
        salario = calcular_salario_basico(1423500, 1)
        self.assertEqual(salario, round(1423500 / DIAS_MES))


class TestCalcularAuxilioTransporte(TestCase):
    """Tests para el cálculo del auxilio de transporte"""
    
    def test_auxilio_completo_salario_minimo_30_dias(self):
        """Debe aplicar auxilio de transporte completo para salario mínimo y 30 días"""
        auxilio = calcular_auxilio_transporte(1423500, 30,
                                             auxilio_transporte=PARAMETROS_2025.AUXILIO_TRANSPORTE,
                                             smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(auxilio, 200000)
    
    def test_auxilio_proporcional_15_dias(self):
        """Debe aplicar auxilio proporcional para 15 días"""
        auxilio = calcular_auxilio_transporte(1423500, 15,
                                             auxilio_transporte=PARAMETROS_2025.AUXILIO_TRANSPORTE,
                                             smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(auxilio, round(200000 * 15 / DIAS_MES))
    
    def test_auxilio_transporte_2_smlmv(self):
        """Debe aplicar auxilio de transporte para salario de 2 SMLMV"""
        auxilio = calcular_auxilio_transporte(2847000, 30,
                                             auxilio_transporte=PARAMETROS_2025.AUXILIO_TRANSPORTE,
                                             smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(auxilio, 200000)
    
    def test_sin_auxilio_mayor_2_smlmv(self):
        """NO debe aplicar auxilio de transporte para salario mayor a 2 SMLMV"""
        auxilio = calcular_auxilio_transporte(2847001, 30,
                                             auxilio_transporte=PARAMETROS_2025.AUXILIO_TRANSPORTE,
                                             smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(auxilio, 0)


class TestHorasExtras(TestCase):
    """Tests para el cálculo de horas extras y recargos"""
    
    def setUp(self):
        self.salario_base = 1423500
        self.valor_hora = round(self.salario_base / HORAS_MES)  # 5931
    
    def test_hora_extra_diurna_25_porciento(self):
        """Debe calcular correctamente hora extra diurna (25%)"""
        resultado = calcular_horas_extras_diurnas(self.salario_base, 1)
        esperado = round(self.valor_hora * float(RECARGOS.HORA_EXTRA_DIURNA))
        self.assertEqual(resultado, esperado)
    
    def test_hora_extra_nocturna_75_porciento(self):
        """Debe calcular correctamente hora extra nocturna (75%)"""
        resultado = calcular_horas_extras_nocturnas(self.salario_base, 1)
        esperado = round(self.valor_hora * float(RECARGOS.HORA_EXTRA_NOCTURNA))
        self.assertEqual(resultado, esperado)
    
    def test_hora_extra_dominical_diurna_100_porciento(self):
        """Debe calcular correctamente hora extra dominical diurna (100%)"""
        resultado = calcular_horas_extras_dominicales_diurnas(self.salario_base, 1)
        esperado = round(self.valor_hora * float(RECARGOS.HORA_EXTRA_DOMINICAL_DIURNA))
        self.assertEqual(resultado, esperado)
    
    def test_hora_extra_dominical_nocturna_150_porciento(self):
        """Debe calcular correctamente hora extra dominical nocturna (150%)"""
        resultado = calcular_horas_extras_dominicales_nocturnas(self.salario_base, 1)
        esperado = round(self.valor_hora * float(RECARGOS.HORA_EXTRA_DOMINICAL_NOCTURNA))
        self.assertEqual(resultado, esperado)
    
    def test_recargo_nocturno_35_porciento(self):
        """Debe calcular correctamente recargo nocturno (35%)"""
        resultado = calcular_recargo_nocturno(self.salario_base, 1)
        esperado = round(self.valor_hora * float(RECARGOS.RECARGO_NOCTURNO))
        self.assertEqual(resultado, esperado)
    
    def test_recargo_dominical_festivo_75_porciento(self):
        """Debe calcular correctamente recargo dominical/festivo (75%)"""
        resultado = calcular_recargo_dominical_festivo(self.salario_base, 1)
        esperado = round(self.valor_hora * float(RECARGOS.RECARGO_DOMINICAL_FESTIVO))
        self.assertEqual(resultado, esperado)
    
    def test_multiplicar_por_cantidad_horas(self):
        """Debe multiplicar por la cantidad de horas"""
        resultado = calcular_horas_extras_diurnas(self.salario_base, 10)
        esperado = round(self.valor_hora * float(RECARGOS.HORA_EXTRA_DIURNA) * 10)
        self.assertEqual(resultado, esperado)


class TestAportesSeguridadSocialConRedondeoPila(TestCase):
    """Tests para aportes de seguridad social con redondeo PILA"""
    
    def setUp(self):
        self.ibc = 1423500
    
    def test_salud_empleado_4_porciento_redondeado(self):
        """Debe calcular 4% de salud empleado sobre IBC y redondear al 100 superior"""
        resultado = calcular_salud_empleado(self.ibc)
        # 1423500 * 0.04 = 56940 → redondeado PILA = 57000
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_SEGURIDAD_SOCIAL.SALUD_EMPLEADO))
        self.assertEqual(resultado, esperado)
    
    def test_pension_empleado_4_porciento_redondeado(self):
        """Debe calcular 4% de pensión empleado sobre IBC y redondear al 100 superior"""
        resultado = calcular_pension_empleado(self.ibc)
        # 1423500 * 0.04 = 56940 → redondeado PILA = 57000
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_SEGURIDAD_SOCIAL.PENSION_EMPLEADO))
        self.assertEqual(resultado, esperado)
    
    def test_aportes_salud_pension_iguales(self):
        """Los aportes de salud y pensión empleado deben ser iguales"""
        salud = calcular_salud_empleado(self.ibc)
        pension = calcular_pension_empleado(self.ibc)
        self.assertEqual(salud, pension)


class TestFondoSolidaridadPensional(TestCase):
    """Tests para el Fondo de Solidaridad Pensional"""
    
    def test_sin_fsp_menor_4_smlmv(self):
        """NO debe aplicar FSP para salario menor a 4 SMLMV"""
        salario = int(1423500 * 3.9)
        resultado = calcular_fsp(salario, smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(resultado['fsp'], 0)
        self.assertEqual(resultado['fsp_adicional'], 0)
    
    def test_fsp_1_porciento_entre_4_y_16_smlmv(self):
        """Debe aplicar 1% FSP para salario entre 4 y 16 SMLMV"""
        salario = 1423500 * 5  # 7,117,500
        resultado = calcular_fsp(salario, smlmv=PARAMETROS_2025.SMLMV)
        # 7117500 * 0.01 = 71175 → redondeado PILA = 71200
        esperado = redondear_a_pila(salario * 0.01)
        self.assertEqual(resultado['fsp'], esperado)
        self.assertEqual(resultado['fsp_adicional'], 0)
    
    def test_fsp_adicional_17_smlmv(self):
        """Debe aplicar FSP adicional para salario de 17 SMLMV (0.4%)"""
        salario = 1423500 * 17  # 24,199,500
        resultado = calcular_fsp(salario, smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(resultado['fsp'], redondear_a_pila(salario * 0.01))  # 1% base
        self.assertEqual(resultado['fsp_adicional'], redondear_a_pila(salario * 0.004))  # 0.4% adicional
    
    def test_fsp_adicional_maximo_20_smlmv(self):
        """Debe aplicar FSP adicional máximo para salario >= 20 SMLMV (1%)"""
        salario = 1423500 * 20  # 28,470,000
        resultado = calcular_fsp(salario, smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(resultado['fsp'], redondear_a_pila(salario * 0.01))  # 1% base
        self.assertEqual(resultado['fsp_adicional'], redondear_a_pila(salario * 0.01))  # 1% adicional


class TestRetencionFuente(TestCase):
    """Tests para la retención en la fuente"""
    
    def test_sin_retencion_ingresos_bajos(self):
        """NO debe aplicar retención para ingresos netos menores al umbral"""
        ingreso_bajo = PARAMETROS_2025.UVT * 50  # Bien por debajo del umbral
        retencion = calcular_retencion_fuente(ingreso_bajo, uvt=PARAMETROS_2025.UVT)
        self.assertEqual(retencion, 0)
    
    def test_retencion_ingresos_altos(self):
        """Debe aplicar retención para ingresos altos"""
        ingreso_alto = PARAMETROS_2025.UVT * 500  # ~25 millones
        retencion = calcular_retencion_fuente(ingreso_alto, uvt=PARAMETROS_2025.UVT)
        self.assertGreater(retencion, 0)
    
    def test_deducciones_reducen_retencion(self):
        """Debe considerar deducciones permitidas en el cálculo"""
        ingreso = PARAMETROS_2025.UVT * 200
        sin_deducciones = calcular_retencion_fuente(ingreso, 0, uvt=PARAMETROS_2025.UVT)
        con_deducciones = calcular_retencion_fuente(ingreso, 1000000, uvt=PARAMETROS_2025.UVT)
        # Con deducciones la retención debe ser menor o igual
        self.assertLessEqual(con_deducciones, sin_deducciones)


class TestProvisionesPrestacionesSocialesSectorPublico(TestCase):
    """
    Tests para provisiones de prestaciones sociales - Sector Público
    Con efecto cascada de doceavas según Decreto 1045/1978
    """
    
    def setUp(self):
        self.salario = 1423500
        self.auxilio = 200000
        
        # ═══════════════════════════════════════════════════════════════════
        # CÁLCULO MANUAL DEL EFECTO CASCADA
        # ═══════════════════════════════════════════════════════════════════
        
        # 1. Bonificación Servicios = salario * 50% (anual) → provisión = anual/12
        bonificacion_anual = self.salario * 0.50
        self.bonificacion_mensual = round(bonificacion_anual / 12)
        doceava_bonif = bonificacion_anual / 12
        
        # 2. Prima Servicios = (salario + auxilio + doceava Bonif) * 15/30 (anual)
        base_prima_serv = self.salario + self.auxilio + doceava_bonif
        prima_serv_anual = (base_prima_serv * 15) / 30
        self.prima_mensual = round(prima_serv_anual / 12)
        doceava_prima_serv = prima_serv_anual / 12
        
        # 3. Prima Vacaciones = (salario + auxilio + doceava Bonif + doceava Prima Serv) * 15/30
        base_prima_vac = self.salario + self.auxilio + doceava_bonif + doceava_prima_serv
        prima_vac_anual = (base_prima_vac * 15) / 30
        self.prima_vac_mensual = round(prima_vac_anual / 12)
        doceava_prima_vac = prima_vac_anual / 12
        
        # 4. Prima Navidad = salario + auxilio + doceava Bonif + doceava Prima Serv + doceava Prima Vac
        #    Art. 33, Decreto Ley 1045/1978 - incluye auxilio transporte
        base_prima_nav = self.salario + self.auxilio + doceava_bonif + doceava_prima_serv + doceava_prima_vac
        prima_nav_anual = base_prima_nav
        self.prima_nav_mensual = round(prima_nav_anual / 12)
        doceava_prima_nav = prima_nav_anual / 12
        
        # 5. Cesantías = (salario + auxilio + TODAS doceavas)
        base_cesantias = self.salario + self.auxilio + doceava_bonif + doceava_prima_serv + doceava_prima_vac + doceava_prima_nav
        cesantias_anual = base_cesantias
        self.cesantias_mensual = round(cesantias_anual / 12)
        
        # 6. Bonificación Recreación = (basePrimaVac * 2 / 30)
        bonif_recreacion_anual = (base_prima_vac * 2) / 30
        self.bonif_recreacion_mensual = round(bonif_recreacion_anual / 12)
    
    def test_cesantias_con_efecto_cascada(self):
        """Debe calcular cesantías con efecto cascada de doceavas"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        self.assertEqual(resultado['cesantias'], self.cesantias_mensual)
    
    def test_intereses_cesantias_12_porciento(self):
        """Debe calcular intereses cesantías como cesantías * 12%"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        self.assertEqual(resultado['intereses_cesantias'], round(self.cesantias_mensual * 0.12))
    
    def test_prima_servicios_incluye_doceava_bonificacion(self):
        """Debe calcular prima de servicios incluyendo 1/12 de bonificación"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        self.assertEqual(resultado['prima'], self.prima_mensual)
    
    def test_vacaciones_salario_dividido_24(self):
        """Debe calcular vacaciones como salario / 24 (sin auxilio ni doceavas)"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        # Vacaciones = solo salario / 24 (Art. 17 Decreto 1045)
        self.assertEqual(resultado['vacaciones'], round(self.salario / 24))
    
    def test_prima_navidad_incluye_doceavas(self):
        """Debe calcular prima de navidad incluyendo doceavas"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        self.assertEqual(resultado['prima_navidad'], self.prima_nav_mensual)
    
    def test_prima_vacaciones_incluye_doceavas(self):
        """Debe calcular prima de vacaciones incluyendo doceavas"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        self.assertEqual(resultado['prima_vacaciones'], self.prima_vac_mensual)
    
    def test_bonificacion_servicios_50_porciento_menor_2_smlmv(self):
        """Debe calcular bonificación por servicios al 50% para salario <= 2 SMLMV"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        self.assertEqual(resultado['bonificacion_servicios'], self.bonificacion_mensual)
    
    def test_bonificacion_servicios_35_porciento_mayor_2_smlmv(self):
        """Debe calcular bonificación por servicios al 35% para salario > 2 SMLMV"""
        salario_alto = 3000000
        resultado = calcular_provisiones_mensuales(salario_alto, 0, 'ordinario',
                                                   smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(resultado['bonificacion_servicios'], round((salario_alto * 0.35) / 12))
    
    def test_bonificacion_recreacion_base_ajustada(self):
        """Debe calcular bonificación de recreación con base ajustada"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        self.assertEqual(resultado['bonificacion_recreacion'], self.bonif_recreacion_mensual)
    
    def test_sin_prestaciones_salario_integral(self):
        """NO debe generar cesantías ni prima para salario integral"""
        resultado = calcular_provisiones_mensuales(5000000, 0, 'integral')
        self.assertEqual(resultado['cesantias'], 0)
        self.assertEqual(resultado['prima'], 0)
        self.assertEqual(resultado['intereses_cesantias'], 0)
        self.assertEqual(resultado['prima_navidad'], 0)
        self.assertEqual(resultado['prima_vacaciones'], 0)
        self.assertEqual(resultado['bonificacion_servicios'], 0)
        self.assertEqual(resultado['bonificacion_recreacion'], 0)
    
    def test_vacaciones_70_porciento_salario_integral(self):
        """Debe calcular vacaciones sobre 70% del salario integral"""
        salario_integral = 5000000
        resultado = calcular_provisiones_mensuales(salario_integral, 0, 'integral')
        # Vacaciones = (salario * 70%) / 24 = (5000000 * 0.70) / 24 = 145833
        self.assertEqual(resultado['vacaciones'], round((salario_integral * 0.70) / 24))
    
    def test_total_provisiones_correcto(self):
        """Debe calcular el total de provisiones correctamente"""
        resultado = calcular_provisiones_mensuales(self.salario, self.auxilio, 'ordinario')
        total_esperado = (
            resultado['cesantias'] + 
            resultado['intereses_cesantias'] + 
            resultado['prima'] + 
            resultado['vacaciones'] +
            resultado['prima_navidad'] + 
            resultado['prima_vacaciones'] +
            resultado['bonificacion_servicios'] + 
            resultado['bonificacion_recreacion']
        )
        self.assertEqual(resultado['total'], total_esperado)


class TestIBC(TestCase):
    """Tests para el Ingreso Base de Cotización"""
    
    def test_tope_minimo_1_smlmv(self):
        """Debe aplicar tope mínimo de 1 SMLMV"""
        ibc = calcular_ibc(500000, 0, 0, 0, smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(ibc, PARAMETROS_2025.SMLMV)
    
    def test_tope_maximo_25_smlmv(self):
        """Debe aplicar tope máximo de 25 SMLMV"""
        ibc = calcular_ibc(50000000, 0, 0, 0, smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(ibc, PARAMETROS_2025.TOPE_MAXIMO_IBC)
    
    def test_sumar_horas_extras_comisiones_bonificaciones(self):
        """Debe sumar horas extras, comisiones y bonificaciones al IBC"""
        ibc = calcular_ibc(2000000, 100000, 200000, 300000)
        self.assertEqual(ibc, 2600000)
    
    def test_ley_1393_2010_pagos_no_salariales(self):
        """Debe aplicar Ley 1393/2010 para pagos no salariales > 40%"""
        # Remuneración salarial = 2,000,000
        # Pagos no salariales = 2,000,000 (100% de lo salarial)
        # Total = 4,000,000
        # Tope 40% = 4,000,000 * 0.40 = 1,600,000
        # Exceso = 2,000,000 - 1,600,000 = 400,000
        # IBC = 2,000,000 + 400,000 = 2,400,000
        ibc = calcular_ibc(2000000, 0, 0, 0, 2000000)
        self.assertEqual(ibc, 2400000)


class TestAportesPatronalesSectorPublico(TestCase):
    """Tests para aportes patronales - Sector Público"""
    
    def setUp(self):
        self.ibc = 1423500
        self.salario_base = 1423500
    
    def test_salud_empleador_8_5_porciento(self):
        """Debe calcular 8.5% de salud empleador (redondeado PILA)"""
        resultado = calcular_aportes_patronales(self.ibc, 'I', self.salario_base)
        # 1423500 * 0.085 = 120997.5 → redondeado PILA = 121000
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_SEGURIDAD_SOCIAL.SALUD_EMPLEADOR))
        self.assertEqual(resultado['salud_empleador'], esperado)
    
    def test_pension_empleador_12_porciento(self):
        """Debe calcular 12% de pensión empleador (redondeado PILA)"""
        resultado = calcular_aportes_patronales(self.ibc, 'I', self.salario_base)
        # 1423500 * 0.12 = 170820 → redondeado PILA = 170900
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_SEGURIDAD_SOCIAL.PENSION_EMPLEADOR))
        self.assertEqual(resultado['pension_empleador'], esperado)
    
    def test_caja_compensacion_4_porciento(self):
        """Debe calcular 4% de caja de compensación (redondeado PILA)"""
        resultado = calcular_aportes_patronales(self.ibc, 'I', self.salario_base)
        # 1423500 * 0.04 = 56940 → redondeado PILA = 57000
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_SEGURIDAD_SOCIAL.CAJA_COMPENSACION))
        self.assertEqual(resultado['caja_compensacion'], esperado)
    
    def test_icbf_sector_publico_no_exonerado(self):
        """Debe calcular ICBF para sector público (NO exonerado)"""
        resultado = calcular_aportes_patronales(self.ibc, 'I', self.salario_base)
        # Sector público NO está exonerado de ICBF
        # 1423500 * 0.03 = 42705 → redondeado PILA = 42800
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_SEGURIDAD_SOCIAL.ICBF))
        self.assertEqual(resultado['icbf'], esperado)
        self.assertGreater(resultado['icbf'], 0)
    
    def test_sena_sector_publico_no_exonerado(self):
        """Debe calcular SENA para sector público (NO exonerado)"""
        resultado = calcular_aportes_patronales(self.ibc, 'I', self.salario_base)
        # Sector público NO está exonerado de SENA
        # 1423500 * 0.005 = 7117.5 → redondeado PILA = 7200
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_SEGURIDAD_SOCIAL.SENA))
        self.assertEqual(resultado['sena'], esperado)
        self.assertGreater(resultado['sena'], 0)
    
    def test_arl_clase_riesgo_i(self):
        """Debe calcular ARL para clase de riesgo I (0.522%)"""
        resultado = calcular_aportes_patronales(self.ibc, 'I', self.salario_base)
        # Clase I = 0.522%
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_ARL['I']))
        self.assertEqual(resultado['arl'], esperado)
    
    def test_arl_clase_riesgo_v(self):
        """Debe calcular ARL para clase de riesgo V (6.960%)"""
        resultado = calcular_aportes_patronales(self.ibc, 'V', self.salario_base)
        # Clase V = 6.96%
        esperado = redondear_a_pila(self.ibc * float(PORCENTAJES_ARL['V']))
        self.assertEqual(resultado['arl'], esperado)


class TestCalculoDeduccionesCompleto(TestCase):
    """Tests para el cálculo completo de deducciones"""
    
    def test_deducciones_empleado_salario_minimo(self):
        """Debe calcular correctamente las deducciones básicas para salario mínimo"""
        ibc = 1423500
        
        # Salud = 57000 (4% redondeado PILA)
        salud = calcular_salud_empleado(ibc)
        self.assertEqual(salud, 57000)
        
        # Pensión = 57000 (4% redondeado PILA)
        pension = calcular_pension_empleado(ibc)
        self.assertEqual(pension, 57000)
        
        # FSP = 0 (salario < 4 SMLMV)
        fsp_result = calcular_fsp(ibc, smlmv=PARAMETROS_2025.SMLMV)
        self.assertEqual(fsp_result['fsp'], 0)
        self.assertEqual(fsp_result['fsp_adicional'], 0)
        
        # Retención = 0 (ingresos bajos)
        retencion = calcular_retencion_fuente(ibc)
        self.assertEqual(retencion, 0)
        
        # Total deducciones básicas = 114000 (salud + pensión)
        total = salud + pension + fsp_result['fsp'] + fsp_result['fsp_adicional'] + retencion
        self.assertEqual(total, 114000)
