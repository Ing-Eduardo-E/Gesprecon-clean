"""
Servicio de generación de archivo plano PILA tipo K (Estudiantes/Pasantes).
Resolución 2388/2016 modificada por 5858/2016, 3559/2018, 454/2020, 2421/2020.

Planilla K: Solo cotiza ARL (riesgos laborales) sobre IBC = SMLMV vigente.
NO cotiza pensión, salud, CCF ni parafiscales.
Tipo cotizante: 23 (Estudiantes — convenios de práctica universitaria).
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


class GeneradorArchivoPILAK:
    """
    Genera archivo plano PILA tipo K (estudiantes/pasantes).

    Características planilla K:
    - Solo paga ARL (riesgos laborales)
    - IBC Riesgos = SMLMV vigente
    - IBC Pensión/Salud/CCF/Parafiscales = $0
    - AFP: vacío, EPS: vacío, CCF: vacío
    - Tipo cotizante: 23 (Estudiante)
    - Subtipo cotizante: 00

    Formato pipe-separated per Resolución 2388/2016:
    - Registro 01: Encabezado del aportante
    - Registros 02: Detalle por cotizante (solo ARL)
    """

    @classmethod
    def generar(
        cls,
        empresa,
        periodo,
        codigo_sucursal: str = '0001',
        smmlv: Decimal = Decimal('1423500'),
    ) -> dict:
        """
        Genera archivo plano PILA K para un período de nómina.

        Solo incluye empleados con tipo_contrato='pasante' y estado activo.
        No requiere NominaEmpleado — los pasantes no se liquidan como nómina.

        Args:
            empresa: Instancia de Empresa
            periodo: Instancia de PeriodoNomina
            codigo_sucursal: Código de sucursal (default '0001')
            smmlv: SMLMV vigente para el período

        Returns:
            Dict con contenido, código, resumen de totales
        """
        from apps.nomina.infrastructure.models.empleados import Empleado

        pasantes = Empleado.objects.filter(
            empresa=empresa,
            tipo_contrato='pasante',
            estado__in=['activo', 'licencia'],
        ).select_related(
            'beneficiario',
            'arl',
        ).order_by('beneficiario__primer_apellido', 'beneficiario__primer_nombre')

        if not pasantes.exists():
            raise ValueError(
                'No hay pasantes/estudiantes activos para generar planilla tipo K.'
            )

        lines: list[str] = []

        # Registro 01 — Encabezado
        lines.append(cls._registro_encabezado(
            empresa=empresa,
            periodo=periodo,
            codigo_sucursal=codigo_sucursal,
            num_cotizantes=pasantes.count(),
        ))

        total_cotizacion_arl = Decimal('0')

        # Registros 02 — Detalle por cotizante (solo ARL)
        for seq, pasante in enumerate(pasantes, start=1):
            try:
                linea, cotizacion_arl = cls._registro_cotizante(
                    empleado=pasante,
                    secuencia=seq,
                    empresa=empresa,
                    periodo=periodo,
                    smmlv=smmlv,
                )
                lines.append(linea)
                total_cotizacion_arl += Decimal(str(cotizacion_arl))
            except Exception as e:
                nombre = (
                    f'{pasante.beneficiario.primer_nombre} {pasante.beneficiario.primer_apellido}'
                    if pasante.beneficiario
                    else f'ID:{pasante.id}'
                )
                logger.warning(f'Error generando registro PILA K para {nombre}: {e}')
                continue

        contenido = '\n'.join(lines)
        codigo = f'PILA_K_{periodo.anio}-{str(periodo.mes).zfill(2)}'

        return {
            'contenido': contenido,
            'codigo': codigo,
            'tipo_planilla': 'K',
            'total_cotizantes': pasantes.count(),
            'periodo': f'{periodo.anio}-{str(periodo.mes).zfill(2)}',
            'resumen': {
                'total_ibc_pension': 0,
                'total_ibc_salud': 0,
                'total_cotizacion_pension': 0,
                'total_cotizacion_salud': 0,
                'total_cotizacion_arl': int(total_cotizacion_arl),
                'total_cotizacion_ccf': 0,
                'total_cotizacion_sena': 0,
                'total_cotizacion_icbf': 0,
                'total_fsp': 0,
            },
        }

    @classmethod
    def _registro_encabezado(
        cls,
        empresa,
        periodo,
        codigo_sucursal: str,
        num_cotizantes: int,
    ) -> str:
        """Registro tipo 01 — Encabezado del aportante (planilla K)."""
        nit_parts = empresa.nit.split('-') if empresa.nit else ['', '']
        nit_numero = nit_parts[0]
        digito_verificacion = nit_parts[1] if len(nit_parts) > 1 else ''

        periodo_str = f'{periodo.anio}-{str(periodo.mes).zfill(2)}'

        # Código ARL de la empresa (desde un pasante)
        codigo_arl = ''
        from apps.nomina.infrastructure.models.empleados import Empleado
        primer_pasante = Empleado.objects.filter(
            empresa=empresa,
            tipo_contrato='pasante',
            arl__isnull=False,
        ).select_related('arl').first()
        if primer_pasante and primer_pasante.arl:
            codigo_arl = primer_pasante.arl.codigo_pila or primer_pasante.arl.codigo or ''

        campos = [
            '01',                                                          # 1  Tipo registro
            '3',                                                           # 2  Modalidad (3=archivo plano)
            '0001',                                                        # 3  Secuencia
            (empresa.razon_social or empresa.nombre or '').upper()[:200],  # 4  Razón social
            'NI',                                                          # 5  Tipo documento aportante
            nit_numero,                                                    # 6  Número identificación
            digito_verificacion,                                           # 7  Dígito verificación
            'K',                                                           # 8  Tipo planilla (K=Estudiantes)
            '',                                                            # 9  Número planilla asociada
            '',                                                            # 10 Fecha pago planilla asociada
            'U',                                                           # 11 Forma presentación (U=único)
            codigo_sucursal,                                               # 12 Código sucursal
            '',                                                            # 13 Nombre sucursal
            codigo_arl,                                                    # 14 Código ARL
            '',                                                            # 15 Período salud (vacío: no aplica K)
            '',                                                            # 16 Período pensión (vacío: no aplica K)
            '',                                                            # 17 Período ATFP
            '',                                                            # 18 Número radicación
            '',                                                            # 19 Fecha pago
            str(num_cotizantes),                                           # 20 Número cotizantes
        ]
        return '|'.join(campos)

    @classmethod
    def _registro_cotizante(
        cls,
        empleado,
        secuencia: int,
        empresa,
        periodo,
        smmlv: Decimal,
    ) -> tuple:
        """
        Registro tipo 02 — Detalle de cotizante (planilla K: solo ARL).
        Retorna (linea, cotizacion_arl).
        """
        beneficiario = empleado.beneficiario

        tipo_doc = TIPO_DOC_PILA.get(
            beneficiario.tipo_identificacion, 'CC'
        )

        # IBC Riesgos = SMLMV vigente (siempre para planilla K)
        ibc_arl = smmlv

        # Clase de riesgo ARL (generalmente Clase I para pasantes)
        clase_riesgo = empleado.clase_riesgo_arl or 'I'
        tarifa_arl = TARIFAS_ARL.get(clase_riesgo, TARIFAS_ARL['I'])

        # Cotización ARL
        cotizacion_arl = _round_pila(ibc_arl * tarifa_arl)

        # Novedades (ingreso/retiro)
        novedades = cls._detectar_novedades(empleado, periodo)

        # Código ARL
        codigo_arl = ''
        if empleado.arl:
            codigo_arl = empleado.arl.codigo_pila or empleado.arl.codigo or ''

        # Días cotizados
        dias = 30

        # Ajustar días si ingresó o se retiró durante el período
        if novedades.get('ING') and empleado.fecha_ingreso:
            dias = (periodo.fecha_fin - empleado.fecha_ingreso).days + 1
            dias = min(max(dias, 1), 30)
        if novedades.get('RET') and empleado.fecha_retiro:
            dias = (empleado.fecha_retiro - periodo.fecha_inicio).days + 1
            dias = min(max(dias, 1), 30)

        campos = [
            '02',                                           # 1  Tipo registro
            str(secuencia).zfill(5),                        # 2  Secuencia
            tipo_doc,                                       # 3  Tipo documento cotizante
            beneficiario.numero_identificacion,             # 4  Número identificación
            '23',                                           # 5  Tipo cotizante (23=Estudiante)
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
            '',                                             # 17 Novedad TDE (no aplica K)
            '',                                             # 18 Novedad TAE (no aplica K)
            '',                                             # 19 Novedad TDP (no aplica K)
            '',                                             # 20 Novedad TAP (no aplica K)
            '',                                             # 21 Novedad VSP (no aplica K)
            '',                                             # 22 Tipo corrección
            # --- PENSIÓN (vacío: no cotiza) ---
            '',                                             # 23 Código AFP
            '0',                                            # 24 IBC pensión
            '0.0000',                                       # 25 Tarifa pensión
            '0',                                            # 26 Cotización pensión
            '0',                                            # 27 Aporte FSP solidaridad
            '0',                                            # 28 Aporte voluntario
            '0',                                            # 29 Cotización subsistencia
            # --- SALUD (vacío: no cotiza) ---
            '',                                             # 30 Código EPS
            '0',                                            # 31 IBC salud
            '0.0000',                                       # 32 Tarifa salud
            '0',                                            # 33 Cotización salud
            '0',                                            # 34 UPC adicional
            '',                                             # 35 Autorización incapacidad
            '0',                                            # 36 Cotización empleado salud
            '0',                                            # 37 Cotización patronal salud
            # --- ARL (ÚNICO aporte de planilla K) ---
            codigo_arl,                                     # 38 Código ARL
            str(clase_riesgo),                              # 39 Clase riesgo
            str(int(ibc_arl)),                              # 40 IBC ARL
            f'{float(tarifa_arl * 100):.4f}',              # 41 Tarifa ARL
            str(cotizacion_arl),                            # 42 Cotización ARL
            # --- CCF (vacío: no cotiza) ---
            '',                                             # 43 Código CCF
            '0',                                            # 44 IBC CCF
            '0.0000',                                       # 45 Tarifa CCF
            '0',                                            # 46 Cotización CCF
            # --- SENA (vacío: no cotiza) ---
            '0',                                            # 47 IBC SENA
            '0.0000',                                       # 48 Tarifa SENA
            '0',                                            # 49 Cotización SENA
            # --- ICBF (vacío: no cotiza) ---
            '0',                                            # 50 IBC ICBF
            '0.0000',                                       # 51 Tarifa ICBF
            '0',                                            # 52 Cotización ICBF
            # --- ESAP ---
            '0',                                            # 53 Cotización ESAP
            # --- MEN ---
            '0',                                            # 54 Cotización MEN
            # --- Días cotizados ---
            '0',                                            # 55 Días cotizados pensión (no aplica)
            '0',                                            # 56 Días cotizados salud (no aplica)
            str(dias),                                      # 57 Días cotizados ARL
            '0',                                            # 58 Días cotizados CCF (no aplica)
        ]

        return '|'.join(campos), cotizacion_arl

    @classmethod
    def _detectar_novedades(cls, empleado, periodo) -> dict[str, str]:
        """
        Detecta novedades PILA para pasantes.
        Solo ING y RET son relevantes en planilla K.
        """
        novedades: dict[str, str] = {}
        fecha_inicio = periodo.fecha_inicio
        fecha_fin = periodo.fecha_fin

        if empleado.fecha_ingreso and fecha_inicio <= empleado.fecha_ingreso <= fecha_fin:
            novedades['ING'] = 'X'

        if empleado.fecha_retiro and fecha_inicio <= empleado.fecha_retiro <= fecha_fin:
            novedades['RET'] = 'X'

        return novedades
