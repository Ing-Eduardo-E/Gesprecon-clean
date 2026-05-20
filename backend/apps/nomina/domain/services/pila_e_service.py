"""
Servicio de generación de archivo plano PILA tipo E (empleados).
Resolución 2388/2016 modificada por 5858/2016, 3559/2018, 454/2020, 2421/2020.

Genera archivos pipe-separated para carga en operadores PILA (Asopagos/ZEN, SOI, etc.)
para liquidación regular de aportes de seguridad social de empleados.
"""
import logging
import math
from decimal import Decimal

logger = logging.getLogger(__name__)

# Tarifas de ARL por clase de riesgo (Decreto 1295/1994)
TARIFAS_ARL = {
    'I': Decimal('0.00522'),
    'II': Decimal('0.01044'),
    'III': Decimal('0.02436'),
    'IV': Decimal('0.04350'),
    'V': Decimal('0.06960'),
    1: Decimal('0.00522'),
    2: Decimal('0.01044'),
    3: Decimal('0.02436'),
    4: Decimal('0.04350'),
    5: Decimal('0.06960'),
}

# Mapeo de tipos de documento a código PILA
TIPO_DOC_PILA = {
    'CC': 'CC',
    'TI': 'TI',
    'CE': 'CE',
    'PAS': 'PA',
    'DNI': 'CC',
    'NIT': 'NI',
    'RUT': 'NI',
    'OTRO': 'CC',
}


def _round_pila(value: Decimal) -> int:
    """Redondea al siguiente múltiplo de 100 (ceil÷100×100).
    Confirmado con 30 planillas reales de ASOPAGOS."""
    v = float(value)
    return int(math.ceil(v / 100) * 100)


def _calcular_fsp(ibc: Decimal, smmlv: Decimal) -> tuple[int, int]:
    """
    Calcula Fondo de Solidaridad Pensional dividido en dos subcuentas.
    Art. 25 Ley 100/1993, Art. 20 Ley 797/2003.
    Returns: (solidaridad, subsistencia)
    - Solidaridad: 0.5% si IBC >= 4 SMMLV
    - Subsistencia: 0.5% base + escalonada desde 16 SMMLV
    """
    if smmlv <= 0:
        return 0, 0

    salarios = ibc / smmlv
    solidaridad = Decimal('0')
    subsistencia = Decimal('0')

    if salarios < 4:
        return 0, 0

    # Solidaridad: 0.5% si >= 4 SMMLV
    solidaridad = ibc * Decimal('0.005')

    # Subsistencia base: 0.5% si >= 4 SMMLV
    subsistencia = ibc * Decimal('0.005')

    # Subsistencia adicional (escalonada desde 16 SMMLV)
    if salarios >= 25:
        subsistencia += ibc * Decimal('0.002')
    elif salarios >= 20:
        subsistencia += ibc * Decimal('0.0018')
    elif salarios >= 19:
        subsistencia += ibc * Decimal('0.0016')
    elif salarios >= 18:
        subsistencia += ibc * Decimal('0.0014')
    elif salarios >= 17:
        subsistencia += ibc * Decimal('0.0012')
    elif salarios >= 16:
        subsistencia += ibc * Decimal('0.001')

    return _round_pila(solidaridad), _round_pila(subsistencia)


class GeneradorArchivoPILAE:
    """
    Genera archivo plano PILA tipo E (liquidación regular de empleados).

    Formato pipe-separated per Resolución 2388/2016:
    - Registro 01: Encabezado del aportante
    - Registros 02: Detalle por cotizante

    Compatible con carga directa en ZEN (ASOPAGOS) y otros operadores PILA.
    """

    @classmethod
    def generar(
        cls,
        empresa,
        periodo,
        tipo_planilla: str = 'E',
        codigo_sucursal: str = '0001',
        solo_activos: bool = True,
        smmlv: Decimal = Decimal('1423500'),
    ) -> dict:
        """
        Genera archivo plano PILA E/Y para un período de nómina.

        Args:
            empresa: Instancia de Empresa
            periodo: Instancia de PeriodoNomina
            tipo_planilla: 'E' (empleados) o 'Y' (independientes)
            codigo_sucursal: Código de sucursal (default '0001')
            solo_activos: Si True, excluir empleados retirados antes del período
            smmlv: SMMLV vigente para el período

        Returns:
            Dict con contenido, código, resumen de totales
        """
        from apps.nomina.infrastructure.models.nomina import NominaEmpleado

        filtros = {
            'empresa': empresa,
            'periodo': periodo,
        }
        if solo_activos:
            filtros['empleado__estado__in'] = ['activo', 'licencia', 'incapacitado', 'vacaciones']

        nominas = NominaEmpleado.objects.filter(**filtros).select_related(
            'empleado',
            'empleado__beneficiario',
            'empleado__eps',
            'empleado__fondo_pension',
            'empleado__arl',
            'empleado__caja_compensacion',
        ).order_by('empleado__beneficiario__primer_apellido', 'empleado__beneficiario__primer_nombre')

        if not nominas.exists():
            raise ValueError('No hay empleados liquidados para el período seleccionado.')

        lines: list[str] = []

        # Registro 01 — Encabezado
        lines.append(cls._registro_encabezado(
            empresa=empresa,
            periodo=periodo,
            tipo_planilla=tipo_planilla,
            codigo_sucursal=codigo_sucursal,
            num_cotizantes=nominas.count(),
        ))

        # Totales para resumen
        totales = {
            'total_ibc_pension': Decimal('0'),
            'total_ibc_salud': Decimal('0'),
            'total_cotizacion_pension': Decimal('0'),
            'total_cotizacion_salud': Decimal('0'),
            'total_cotizacion_arl': Decimal('0'),
            'total_cotizacion_ccf': Decimal('0'),
            'total_cotizacion_sena': Decimal('0'),
            'total_cotizacion_icbf': Decimal('0'),
            'total_fsp': Decimal('0'),
        }

        # Registros 02 — Detalle por cotizante
        for seq, nomina_emp in enumerate(nominas, start=1):
            try:
                linea, registro_totales = cls._registro_cotizante(
                    nomina_emp=nomina_emp,
                    secuencia=seq,
                    empresa=empresa,
                    periodo=periodo,
                    smmlv=smmlv,
                )
                lines.append(linea)
                for k, v in registro_totales.items():
                    totales[k] += Decimal(str(v))
            except Exception as e:
                emp = nomina_emp.empleado
                nombre = f'{emp.beneficiario.primer_nombre} {emp.beneficiario.primer_apellido}' if emp.beneficiario else f'ID:{emp.id}'
                logger.warning(f'Error generando registro PILA para {nombre}: {e}')
                continue

        contenido = '\n'.join(lines)
        codigo = f'PILA_{tipo_planilla}_{periodo.anio}-{str(periodo.mes).zfill(2)}'

        return {
            'contenido': contenido,
            'codigo': codigo,
            'tipo_planilla': tipo_planilla,
            'total_cotizantes': nominas.count(),
            'periodo': f'{periodo.anio}-{str(periodo.mes).zfill(2)}',
            'resumen': {k: int(v) for k, v in totales.items()},
        }

    @classmethod
    def _registro_encabezado(
        cls,
        empresa,
        periodo,
        tipo_planilla: str,
        codigo_sucursal: str,
        num_cotizantes: int,
    ) -> str:
        """Registro tipo 01 — Encabezado del aportante."""
        nit_parts = empresa.nit.split('-') if empresa.nit else ['', '']
        nit_numero = nit_parts[0]
        digito_verificacion = nit_parts[1] if len(nit_parts) > 1 else ''

        periodo_str = f'{periodo.anio}-{str(periodo.mes).zfill(2)}'

        # Código ARL de la empresa (el primero de un empleado, ya que es por empresa)
        codigo_arl = ''
        from apps.nomina.infrastructure.models.empleados import Empleado
        primer_emp = Empleado.objects.filter(
            empresa=empresa, arl__isnull=False
        ).select_related('arl').first()
        if primer_emp and primer_emp.arl:
            codigo_arl = primer_emp.arl.codigo_pila or primer_emp.arl.codigo or ''

        campos = [
            '01',                                                          # 1  Tipo registro
            '3',                                                           # 2  Modalidad (3=archivo plano)
            '0001',                                                        # 3  Secuencia
            (empresa.razon_social or empresa.nombre or '').upper()[:200],  # 4  Razón social
            'NI',                                                          # 5  Tipo documento aportante
            nit_numero,                                                    # 6  Número identificación
            digito_verificacion,                                           # 7  Dígito verificación
            tipo_planilla,                                                 # 8  Tipo planilla (E/Y)
            '',                                                            # 9  Número planilla asociada (solo tipo N)
            '',                                                            # 10 Fecha pago planilla asociada (solo tipo N)
            'U',                                                           # 11 Forma presentación (U=único)
            codigo_sucursal,                                               # 12 Código sucursal
            '',                                                            # 13 Nombre sucursal
            codigo_arl,                                                    # 14 Código ARL
            periodo_str,                                                   # 15 Período salud (YYYY-MM)
            periodo_str,                                                   # 16 Período pensión (YYYY-MM)
            '',                                                            # 17 Período ATFP
            '',                                                            # 18 Número radicación
            '',                                                            # 19 Fecha pago
            str(num_cotizantes),                                           # 20 Número cotizantes
        ]
        return '|'.join(campos)

    @classmethod
    def _registro_cotizante(
        cls,
        nomina_emp,
        secuencia: int,
        empresa,
        periodo,
        smmlv: Decimal,
    ) -> tuple:
        """
        Registro tipo 02 — Detalle de cotizante.
        Retorna (linea, totales) donde totales es dict con valores para acumular.
        """
        empleado = nomina_emp.empleado
        beneficiario = empleado.beneficiario

        tipo_doc = TIPO_DOC_PILA.get(
            beneficiario.tipo_identificacion, 'CC'
        )

        # IBCs desde NominaEmpleado (pre-calculados)
        ibc_pension = Decimal(str(nomina_emp.ibc_pension or 0))
        ibc_salud = Decimal(str(nomina_emp.ibc_salud or 0))
        ibc_arl = Decimal(str(nomina_emp.ibc_arl or 0))
        ibc_parafiscales = Decimal(str(nomina_emp.ibc_parafiscales or 0))

        # Clase de riesgo ARL
        clase_riesgo = empleado.clase_riesgo_arl or 'I'
        tarifa_arl = TARIFAS_ARL.get(clase_riesgo, TARIFAS_ARL['I'])

        # Cotizaciones totales (empleado + patronal)
        cotizacion_pension = _round_pila(ibc_pension * Decimal('0.16'))
        cotizacion_salud = _round_pila(ibc_salud * Decimal('0.125'))
        cotizacion_arl = _round_pila(ibc_arl * tarifa_arl)
        cotizacion_ccf = _round_pila(ibc_parafiscales * Decimal('0.04'))
        cotizacion_sena = _round_pila(ibc_parafiscales * Decimal('0.005'))
        cotizacion_icbf = _round_pila(ibc_parafiscales * Decimal('0.03'))
        cotizacion_esap = _round_pila(ibc_parafiscales * Decimal('0.005'))
        cotizacion_men = _round_pila(ibc_parafiscales * Decimal('0.01'))

        # FSP (solidaridad + subsistencia)
        fsp_solidaridad, fsp_subsistencia = _calcular_fsp(ibc_pension, smmlv)
        fsp_total = fsp_solidaridad + fsp_subsistencia

        # Novedades
        novedades = cls._detectar_novedades(empleado, periodo)

        # Códigos PILA de entidades
        codigo_eps = ''
        if empleado.eps:
            codigo_eps = empleado.eps.codigo_pila or empleado.eps.codigo or ''

        codigo_pension = ''
        if empleado.fondo_pension:
            codigo_pension = empleado.fondo_pension.codigo_pila or empleado.fondo_pension.codigo or ''

        codigo_arl = ''
        if empleado.arl:
            codigo_arl = empleado.arl.codigo_pila or empleado.arl.codigo or ''

        codigo_ccf = ''
        if empleado.caja_compensacion:
            codigo_ccf = empleado.caja_compensacion.codigo_pila or empleado.caja_compensacion.codigo or ''

        # Días cotizados
        dias = nomina_emp.dias_trabajados or 30

        campos = [
            '02',                                           # 1  Tipo registro
            str(secuencia).zfill(5),                        # 2  Secuencia
            tipo_doc,                                       # 3  Tipo documento cotizante
            beneficiario.numero_identificacion,             # 4  Número identificación
            empleado.tipo_cotizante_pila or '01',           # 5  Tipo cotizante
            '00',                                           # 6  Subtipo cotizante
            'N',                                            # 7  Extranjero (N=No)
            'N',                                            # 8  Colombiano en exterior (N=No)
            (empresa.codigo_dane_municipio or '')[:2],      # 9  Código departamento
            empresa.codigo_dane_municipio or '',            # 10 Código municipio
            (beneficiario.primer_apellido or '').upper(),   # 11 Primer apellido
            (beneficiario.segundo_apellido or '').upper(),  # 12 Segundo apellido
            (beneficiario.primer_nombre or '').upper(),     # 13 Primer nombre
            (beneficiario.segundo_nombre or '').upper(),    # 14 Segundo nombre
            novedades.get('ING', ''),                       # 15 Novedad ingreso
            novedades.get('RET', ''),                       # 16 Novedad retiro
            novedades.get('TDE', ''),                       # 17 Novedad TDE
            novedades.get('TAE', ''),                       # 18 Novedad TAE
            novedades.get('TDP', ''),                       # 19 Novedad TDP
            novedades.get('TAP', ''),                       # 20 Novedad TAP
            novedades.get('VSP', ''),                       # 21 Novedad VSP
            '',                                             # 22 Tipo corrección (solo tipo N)
            # --- PENSIÓN ---
            codigo_pension,                                 # 23 Código AFP
            str(int(ibc_pension)),                          # 24 IBC pensión
            '16.0000',                                      # 25 Tarifa pensión
            str(cotizacion_pension),                         # 26 Cotización pensión
            str(fsp_solidaridad),                           # 27 Aporte FSP solidaridad
            str(int(nomina_emp.aporte_voluntario_pension or 0)),  # 28 Aporte voluntario
            str(fsp_subsistencia),                           # 29 Cotización subsistencia
            # --- SALUD ---
            codigo_eps,                                     # 30 Código EPS
            str(int(ibc_salud)),                            # 31 IBC salud
            '12.5000',                                      # 32 Tarifa salud
            str(cotizacion_salud),                           # 33 Cotización salud
            '0',                                            # 34 UPC adicional
            '',                                             # 35 Autorización incapacidad
            str(_round_pila(ibc_salud * Decimal('0.04'))),  # 36 Cotización empleado salud
            str(_round_pila(ibc_salud * Decimal('0.085'))), # 37 Cotización patronal salud
            # --- ARL ---
            codigo_arl,                                     # 38 Código ARL
            str(clase_riesgo),                              # 39 Clase riesgo
            str(int(ibc_arl)),                              # 40 IBC ARL
            f'{float(tarifa_arl * 100):.4f}',              # 41 Tarifa ARL
            str(cotizacion_arl),                             # 42 Cotización ARL
            # --- CCF ---
            codigo_ccf,                                     # 43 Código CCF
            str(int(ibc_parafiscales)),                     # 44 IBC CCF
            '4.0000',                                       # 45 Tarifa CCF
            str(cotizacion_ccf),                             # 46 Cotización CCF
            # --- SENA ---
            str(int(ibc_parafiscales)),                     # 47 IBC SENA
            '0.5000',                                       # 48 Tarifa SENA
            str(cotizacion_sena),                            # 49 Cotización SENA
            # --- ICBF ---
            str(int(ibc_parafiscales)),                     # 50 IBC ICBF
            '3.0000',                                       # 51 Tarifa ICBF
            str(cotizacion_icbf),                            # 52 Cotización ICBF
            # --- ESAP ---
            str(cotizacion_esap),                            # 53 Cotización ESAP
            # --- MEN ---
            str(cotizacion_men),                             # 54 Cotización MEN
            # --- Días cotizados ---
            str(dias),                                      # 55 Días cotizados pensión
            str(dias),                                      # 56 Días cotizados salud
            str(dias),                                      # 57 Días cotizados ARL
            str(dias),                                      # 58 Días cotizados CCF
        ]

        registro_totales = {
            'total_ibc_pension': ibc_pension,
            'total_ibc_salud': ibc_salud,
            'total_cotizacion_pension': cotizacion_pension,
            'total_cotizacion_salud': cotizacion_salud,
            'total_cotizacion_arl': cotizacion_arl,
            'total_cotizacion_ccf': cotizacion_ccf,
            'total_cotizacion_sena': cotizacion_sena,
            'total_cotizacion_icbf': cotizacion_icbf,
            'total_fsp': fsp_total,
        }

        return '|'.join(campos), registro_totales

    @classmethod
    def _detectar_novedades(cls, empleado, periodo) -> dict[str, str]:
        """
        Detecta novedades PILA para el cotizante en el período.
        Retorna dict con claves ING, RET, TDE, TAE, TDP, TAP, VSP.
        Valor 'X' si aplica, '' si no.
        """
        novedades: dict[str, str] = {}
        fecha_inicio = periodo.fecha_inicio
        fecha_fin = periodo.fecha_fin

        # ING: Ingreso durante el período
        if empleado.fecha_ingreso and fecha_inicio <= empleado.fecha_ingreso <= fecha_fin:
            novedades['ING'] = 'X'

        # RET: Retiro durante el período
        if empleado.fecha_retiro and fecha_inicio <= empleado.fecha_retiro <= fecha_fin:
            novedades['RET'] = 'X'

        # VSP: Variación salarial permanente (revisar historial de salarios)
        try:
            from apps.nomina.infrastructure.models.empleados import HistoricoSalario
            tiene_cambio = HistoricoSalario.objects.filter(
                empleado=empleado,
                fecha_cambio__gte=fecha_inicio,
                fecha_cambio__lte=fecha_fin,
            ).exists()
            if tiene_cambio:
                novedades['VSP'] = 'X'
        except Exception:
            pass

        return novedades
