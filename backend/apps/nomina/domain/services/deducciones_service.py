"""
SERVICIO DE CÁLCULO DE DEDUCCIONES - SECTOR PÚBLICO COLOMBIA
Sistema de Gestión de Nómina para Entidades Públicas

Replicado de: temp_nomina_repo/shared/calculosNomina.ts (función calcularDeducciones)
"""
from typing import Any, TypedDict

from ..constants.nomina_constants import (
    PRIORIDAD_EMBARGOS,
)
from .calculos_nomina_service import (
    calcular_fsp,
    calcular_ibc,
    calcular_pension_empleado,
    calcular_retencion_fuente,
    calcular_salud_empleado,
)
from .embargo_service import calcular_embargo_efectivo


class DeduccionesResult(TypedDict):
    """Resultado del cálculo de deducciones"""
    ibc: int
    salud: int
    pension: int
    fsp: int
    fsp_adicional: int
    retencion_fuente: int
    libranzas: int
    embargos: int
    embargo_alimentos: int
    embargo_cooperativa: int
    embargo_civil: int
    prestamos_empresa: int
    otros_descuentos: int
    afc: int
    avp: int
    sindicato: int
    fondo_empleados: int
    deduccion_vivienda: int
    deduccion_salud: int
    deduccion_dependientes: int
    sancion_disciplinaria: int
    total_deducciones: int


def calcular_deducciones(
    salario_base: int,
    total_devengado: int,
    tipo_salario: str,
    smlmv: int = 0,
    uvt: int = 0,
    horas_extras: int = 0,
    comisiones: int = 0,
    bonificaciones: int = 0,
    pagos_no_salariales: int = 0,
    novedades: list[dict[str, Any]] = None
) -> DeduccionesResult:
    """
    Función agregada para calcular todas las deducciones de un empleado.
    
    Args:
        salario_base: Salario base del empleado
        total_devengado: Total devengado del período
        tipo_salario: 'ordinario' o 'integral'
        smlmv: Salario mínimo legal mensual vigente (viene de ParametroNomina)
        uvt: Unidad de Valor Tributario vigente (viene de ParametroNomina)
        horas_extras: Total de horas extras del período
        comisiones: Total de comisiones del período
        bonificaciones: Total de bonificaciones salariales
        pagos_no_salariales: Total de pagos no constitutivos de salario
        novedades: Lista de novedades de deducciones
        
    Returns:
        Diccionario con todas las deducciones calculadas
    """
    if novedades is None:
        novedades = []
    
    # Calcular IBC aplicando Ley 1393 de 2010
    ibc = calcular_ibc(salario_base, horas_extras, comisiones, bonificaciones, pagos_no_salariales, smlmv)

    # Calcular deducciones de seguridad social
    salud = calcular_salud_empleado(ibc)
    pension = calcular_pension_empleado(ibc)

    # Calcular FSP
    fsp_result = calcular_fsp(salario_base, smlmv)
    fsp = fsp_result['fsp']
    fsp_adicional = fsp_result['fsp_adicional']

    # Procesar novedades de deducciones
    libranzas = 0
    embargos = 0
    embargo_alimentos = 0
    embargo_cooperativa = 0
    embargo_civil = 0
    prestamos_empresa = 0
    otros_descuentos = 0
    afc = 0
    avp = 0
    sindicato = 0
    deduccion_vivienda = 0
    deduccion_salud = 0
    deduccion_dependientes = 0
    fondo_empleados = 0
    sancion_disciplinaria = 0

    # Recopilar todos los embargos para procesarlos por prioridad
    embargos_novedades: list[dict] = []

    for novedad in novedades:
        tipo_novedad = novedad.get('tipo', '')
        valor = float(novedad.get('valor', 0) or 0)

        # Libranzas - todos los tipos según Ley 1527/2012
        if tipo_novedad in (
            'libranza', 'libranza_vivienda', 'libranza_educacion',
            'libranza_cooperativa', 'libranza_vehiculo', 'libranza_libre_inversion',
            'LIB', 'LIB_VIV', 'LIB_EDU', 'LIB_COO', 'LIB_VEH', 'LIB_LIB'
        ):
            libranzas += int(valor)

        # Embargos - recopilar para procesar por prioridad
        elif tipo_novedad in ('embargo_alimentos', 'EMB_ALI'):
            embargos_novedades.append({
                'tipo': 'alimentos',
                'valor': int(valor),
                'prioridad': PRIORIDAD_EMBARGOS.ALIMENTOS,
                'descripcion': novedad.get('descripcion'),
            })
        elif tipo_novedad in ('embargo_cooperativa', 'EMB_COO'):
            embargos_novedades.append({
                'tipo': 'cooperativa',
                'valor': int(valor),
                'prioridad': PRIORIDAD_EMBARGOS.COOPERATIVA,
                'descripcion': novedad.get('descripcion'),
            })
        elif tipo_novedad in ('embargo_judicial', 'embargo_civil', 'EMB', 'EMB_JUD'):
            embargos_novedades.append({
                'tipo': 'civil',
                'valor': int(valor),
                'prioridad': PRIORIDAD_EMBARGOS.CIVIL,
                'descripcion': novedad.get('descripcion'),
            })

        # Préstamos y deudas con la empresa
        elif tipo_novedad in (
            'prestamo_empresa', 'PRE', 'anticipo', 'ANT',
            'deuda_empresa', 'DEU', 'reintegro_valores', 'REI'
        ):
            prestamos_empresa += int(valor)

        # Descuentos educativos (convenios directos)
        elif tipo_novedad in ('descuento_educacion', 'EDU'):
            otros_descuentos += int(valor)

        # Aportes voluntarios (reducen base de retención)
        elif tipo_novedad in ('afc', 'AFC'):
            afc += int(valor)
        elif tipo_novedad in ('avp', 'AVP'):
            avp += int(valor)

        # Sindicato
        elif tipo_novedad in ('sindicato', 'SIN'):
            sindicato += int(valor)

        # Fondo de empleados
        elif tipo_novedad in ('descuento_fondo_empleados', 'fondo_empleados', 'FDE'):
            fondo_empleados += int(valor)

        # Deducciones que reducen retención en la fuente
        elif tipo_novedad in ('deduccion_vivienda', 'DED_VIV'):
            deduccion_vivienda += int(valor)
        elif tipo_novedad in ('deduccion_salud', 'DED_SAL'):
            deduccion_salud += int(valor)
        elif tipo_novedad in ('deduccion_dependientes', 'DED_DEP'):
            deduccion_dependientes += int(valor)

        # Sanción disciplinaria
        elif tipo_novedad in ('sancion_disciplinaria', 'SAN'):
            sancion_disciplinaria += int(valor)

        # Otros descuentos
        elif tipo_novedad in ('otros_descuentos', 'OTR_DED'):
            otros_descuentos += int(valor)

    # Procesar embargos por orden de prioridad (alimentos > cooperativa > civil)
    embargos_novedades.sort(key=lambda e: e.get('prioridad', 99))
    
    total_embargos_aplicados = 0
    
    for embargo in embargos_novedades:
        resultado = calcular_embargo_efectivo(
            salario_neto=total_devengado,
            smlmv=smlmv,
            tipo_embargo=embargo['tipo'],
            valor_solicitado=embargo['valor'],
            embargos_anteriores=total_embargos_aplicados
        )
        
        # Aplicar según tipo
        if embargo['tipo'] == 'alimentos':
            embargo_alimentos += resultado['valor']
        elif embargo['tipo'] == 'cooperativa':
            embargo_cooperativa += resultado['valor']
        elif embargo['tipo'] == 'civil':
            embargo_civil += resultado['valor']
        
        total_embargos_aplicados += resultado['valor']
    
    # Total de embargos no alimentarios
    embargos = embargo_cooperativa + embargo_civil

    # Calcular retención en la fuente
    # Deducciones permitidas incluyen: salud, pensión, FSP, AFC, AVP, vivienda, salud prepagada, dependientes
    deducciones_permitidas = (
        salud + pension + fsp + fsp_adicional + afc + avp +
        deduccion_vivienda + deduccion_salud + deduccion_dependientes
    )
    retencion_fuente = calcular_retencion_fuente(total_devengado, deducciones_permitidas, uvt)

    total_deducciones = (
        salud + pension + fsp + fsp_adicional + retencion_fuente +
        libranzas + embargos + embargo_alimentos + prestamos_empresa + otros_descuentos +
        afc + avp + sindicato + fondo_empleados + sancion_disciplinaria
    )

    return {
        'ibc': ibc,
        'salud': salud,
        'pension': pension,
        'fsp': fsp,
        'fsp_adicional': fsp_adicional,
        'retencion_fuente': retencion_fuente,
        'libranzas': libranzas,
        'embargos': embargos,
        'embargo_alimentos': embargo_alimentos,
        'embargo_cooperativa': embargo_cooperativa,
        'embargo_civil': embargo_civil,
        'prestamos_empresa': prestamos_empresa,
        'otros_descuentos': otros_descuentos,
        'afc': afc,
        'avp': avp,
        'sindicato': sindicato,
        'fondo_empleados': fondo_empleados,
        'deduccion_vivienda': deduccion_vivienda,
        'deduccion_salud': deduccion_salud,
        'deduccion_dependientes': deduccion_dependientes,
        'sancion_disciplinaria': sancion_disciplinaria,
        'total_deducciones': total_deducciones,
    }
