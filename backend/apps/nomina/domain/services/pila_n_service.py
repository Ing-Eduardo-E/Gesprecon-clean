"""
Servicio de generación de archivo plano PILA tipo N (corrección).
Resolución 2388/2016 modificada por 5858/2016, 3559/2018, 454/2020, 2421/2020.

Genera archivos pipe-separated para carga en operadores PILA (Asopagos, SOI, etc.)
cuando hay retroactivos salariales que requieren corrección de aportes.
"""
import logging
import math
from datetime import date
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
    """
    if smmlv <= 0:
        return 0, 0

    salarios = ibc / smmlv
    solidaridad = Decimal('0')
    subsistencia = Decimal('0')

    if salarios < 4:
        return 0, 0

    solidaridad = ibc * Decimal('0.005')
    subsistencia = ibc * Decimal('0.005')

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


class GeneradorArchivoPILAN:
    """
    Genera archivo plano PILA tipo N (corrección por retroactivo salarial).

    Formato pipe-separated per Resolución 2388/2016:
    - Registro 01: Encabezado del aportante
    - Registros 02: Detalle por cotizante con tipo corrección 'C'

    El operador PILA carga automáticamente los datos originales como
    registros tipo 'A'. El archivo generado solo contiene los valores
    corregidos (registros 'C').
    """

    @classmethod
    def generar(
        cls,
        simulacion,
        periodo_corregido: date,
        numero_planilla_asociada: str,
        fecha_pago_asociada: date,
        smmlv: Decimal = Decimal('1423500'),
    ) -> str:
        """
        Genera archivo plano PILA N para un período específico.

        Args:
            simulacion: SimulacionRetroactivo con detalles cargados
            periodo_corregido: Mes/año a corregir (primer día del mes)
            numero_planilla_asociada: Número de la planilla original
            fecha_pago_asociada: Fecha de pago de la planilla original
            smmlv: SMMLV vigente para el periodo corregido

        Returns:
            Contenido del archivo plano como string
        """
        empresa = simulacion.empresa
        detalles = simulacion.detalles.select_related(
            'empleado',
            'empleado__beneficiario',
            'empleado__eps',
            'empleado__fondo_pension',
            'empleado__arl',
            'empleado__caja_compensacion',
        ).all()

        if not detalles.exists():
            raise ValueError('La simulación no tiene detalles de empleados.')

        lines: list[str] = []

        # Registro 01 — Encabezado
        lines.append(cls._registro_encabezado(
            empresa=empresa,
            periodo=periodo_corregido,
            numero_planilla_asociada=numero_planilla_asociada,
            fecha_pago_asociada=fecha_pago_asociada,
            num_cotizantes=detalles.count(),
        ))

        # Registros 02 — Detalle por cotizante (solo registros 'C')
        for seq, detalle in enumerate(detalles, start=1):
            try:
                linea = cls._registro_cotizante(
                    detalle=detalle,
                    secuencia=seq,
                    empresa=empresa,
                    smmlv=smmlv,
                )
                lines.append(linea)
            except Exception as e:
                empleado_nombre = getattr(detalle.empleado, 'nombre_completo', f'ID:{detalle.empleado_id}')
                logger.warning(f'Error generando registro PILA para {empleado_nombre}: {e}')
                continue

        return '\n'.join(lines)

    @classmethod
    def _registro_encabezado(
        cls,
        empresa,
        periodo: date,
        numero_planilla_asociada: str,
        fecha_pago_asociada: date,
        num_cotizantes: int,
    ) -> str:
        """Registro tipo 01 — Encabezado del aportante."""
        nit_parts = empresa.nit.split('-') if empresa.nit else ['', '']
        nit_numero = nit_parts[0]
        digito_verificacion = nit_parts[1] if len(nit_parts) > 1 else ''

        periodo_str = periodo.strftime('%Y-%m')

        campos = [
            '01',                                           # 1  Tipo registro
            '3',                                            # 2  Modalidad (3=archivo plano)
            '0001',                                         # 3  Secuencia
            (empresa.razon_social or empresa.nombre or '').upper()[:200],  # 4  Razón social
            'NI',                                           # 5  Tipo documento aportante
            nit_numero,                                     # 6  Número identificación
            digito_verificacion,                            # 7  Dígito verificación
            'N',                                            # 8  Tipo planilla (N=corrección)
            numero_planilla_asociada,                       # 9  Número planilla asociada
            fecha_pago_asociada.strftime('%Y-%m-%d'),       # 10 Fecha pago planilla asociada
            'U',                                            # 11 Forma presentación (U=único)
            '',                                             # 12 Código sucursal
            '',                                             # 13 Nombre sucursal
            '',                                             # 14 Código ARL
            periodo_str,                                    # 15 Período salud (YYYY-MM)
            periodo_str,                                    # 16 Período pensión (YYYY-MM)
            '',                                             # 17 Período ATFP
            '',                                             # 18 Número radicación
            '',                                             # 19 Fecha pago
            str(num_cotizantes),                            # 20 Número cotizantes
        ]
        return '|'.join(campos)

    @classmethod
    def _registro_cotizante(
        cls,
        detalle,
        secuencia: int,
        empresa,
        smmlv: Decimal,
    ) -> str:
        """
        Registro tipo 02 — Detalle de cotizante corregido.
        Solo se generan registros tipo 'C' (valores corregidos).
        """
        empleado = detalle.empleado
        beneficiario = empleado.beneficiario

        tipo_doc = TIPO_DOC_PILA.get(
            beneficiario.tipo_identificacion, 'CC'
        )

        # IBC corregido = salario nuevo
        ibc = Decimal(str(detalle.salario_nuevo))

        # Clase de riesgo ARL
        clase_riesgo = empleado.clase_riesgo_arl or 'I'
        tarifa_arl = TARIFAS_ARL.get(clase_riesgo, TARIFAS_ARL['I'])

        # Cotizaciones mensuales corregidas (valores totales, no solo la parte del empleado)
        cotizacion_pension = _round_pila(ibc * Decimal('0.16'))
        cotizacion_salud = _round_pila(ibc * Decimal('0.125'))
        cotizacion_arl = _round_pila(ibc * tarifa_arl)
        cotizacion_ccf = _round_pila(ibc * Decimal('0.04'))
        cotizacion_sena = _round_pila(ibc * Decimal('0.005'))
        cotizacion_icbf = _round_pila(ibc * Decimal('0.03'))
        cotizacion_esap = _round_pila(ibc * Decimal('0.005'))
        cotizacion_men = _round_pila(ibc * Decimal('0.01'))

        # FSP (solidaridad + subsistencia)
        fsp_solidaridad, fsp_subsistencia = _calcular_fsp(ibc, smmlv)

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

        campos = [
            '02',                                           # 1  Tipo registro
            str(secuencia).zfill(5),                        # 2  Secuencia
            tipo_doc,                                       # 3  Tipo documento cotizante
            beneficiario.numero_identificacion,             # 4  Número identificación
            '01',                                           # 5  Tipo cotizante (01=dependiente)
            '00',                                           # 6  Subtipo cotizante
            'N',                                            # 7  Extranjero (N=No)
            'N',                                            # 8  Colombiano en exterior (N=No)
            (empresa.codigo_dane_municipio or '')[:2],      # 9  Código departamento
            empresa.codigo_dane_municipio or '',            # 10 Código municipio
            (beneficiario.primer_apellido or '').upper(),   # 11 Primer apellido
            (beneficiario.segundo_apellido or '').upper(),  # 12 Segundo apellido
            (beneficiario.primer_nombre or '').upper(),     # 13 Primer nombre
            (beneficiario.segundo_nombre or '').upper(),    # 14 Segundo nombre
            '',                                             # 15 Novedad ingreso
            '',                                             # 16 Novedad retiro
            '',                                             # 17 Novedad TDE
            '',                                             # 18 Novedad TAE
            '',                                             # 19 Novedad TDP
            '',                                             # 20 Novedad TAP
            '',                                             # 21 Novedad VSP
            'C',                                            # 22 Tipo corrección (C=corregido)
            # --- PENSIÓN ---
            codigo_pension,                                 # 23 Código AFP
            str(int(ibc)),                                  # 24 IBC pensión
            '16.0000',                                      # 25 Tarifa pensión
            str(cotizacion_pension),                         # 26 Cotización pensión
            str(fsp_solidaridad),                           # 27 Aporte FSP solidaridad
            '0',                                            # 28 Aporte voluntario
            str(fsp_subsistencia),                           # 29 Cotización subsistencia
            # --- SALUD ---
            codigo_eps,                                     # 30 Código EPS
            str(int(ibc)),                                  # 31 IBC salud
            '12.5000',                                      # 32 Tarifa salud
            str(cotizacion_salud),                           # 33 Cotización salud
            '0',                                            # 34 UPC adicional
            '',                                             # 35 Autorización incapacidad
            str(_round_pila(ibc * Decimal('0.04'))),        # 36 Cotización empleado salud
            str(_round_pila(ibc * Decimal('0.085'))),       # 37 Cotización patronal salud
            # --- ARL ---
            codigo_arl,                                     # 38 Código ARL
            str(clase_riesgo),                              # 39 Clase riesgo
            str(int(ibc)),                                  # 40 IBC ARL
            f'{float(tarifa_arl * 100):.4f}',              # 41 Tarifa ARL
            str(cotizacion_arl),                             # 42 Cotización ARL
            # --- CCF ---
            codigo_ccf,                                     # 43 Código CCF
            str(int(ibc)),                                  # 44 IBC CCF
            '4.0000',                                       # 45 Tarifa CCF
            str(cotizacion_ccf),                             # 46 Cotización CCF
            # --- SENA ---
            str(int(ibc)),                                  # 47 IBC SENA
            '0.5000',                                       # 48 Tarifa SENA
            str(cotizacion_sena),                            # 49 Cotización SENA
            # --- ICBF ---
            str(int(ibc)),                                  # 50 IBC ICBF
            '3.0000',                                       # 51 Tarifa ICBF
            str(cotizacion_icbf),                            # 52 Cotización ICBF
            # --- ESAP ---
            str(cotizacion_esap),                            # 53 Cotización ESAP
            # --- MEN ---
            str(cotizacion_men),                             # 54 Cotización MEN
            # --- Días cotizados ---
            '30',                                           # 55 Días cotizados pensión
            '30',                                           # 56 Días cotizados salud
            '30',                                           # 57 Días cotizados ARL
            '30',                                           # 58 Días cotizados CCF
        ]
        return '|'.join(campos)
