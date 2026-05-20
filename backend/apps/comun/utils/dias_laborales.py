"""
Utilidades para manejo de días laborales y cálculo de fechas de pago
Sistema GESPRECON - Módulo Presupuestal

Funcionalidades:
- Verificar si una fecha es día laboral según configuración de empresa
- Ajustar fechas a días laborales
- Calcular fecha de pago dentro del rango 25-30 del mes
- Integración con festivos colombianos
- Soporte para historial de configuraciones

Referencias:
- Configuración de días laborales por empresa
- Calendario de festivos colombianos (Ley Emiliani)
"""

from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple, Union
from decimal import Decimal

from .festivos_colombianos import es_festivo_colombiano, obtener_festivos_colombianos


# Mapeo de día de la semana a nombre en español
DIAS_SEMANA_MAP = {
    0: 'lunes',
    1: 'martes', 
    2: 'miercoles',
    3: 'jueves',
    4: 'viernes',
    5: 'sabado',
    6: 'domingo'
}

# Configuración predeterminada de días laborales
CONFIG_DEFAULT_DIAS_LABORALES = {
    'lunes': True,
    'martes': True,
    'miercoles': True,
    'jueves': True,
    'viernes': True,
    'sabado': False,
    'domingo': False
}

# Configuraciones predefinidas por tipo de horario
CONFIGURACIONES_HORARIO = {
    'LUN_VIE': {
        'lunes': True, 'martes': True, 'miercoles': True,
        'jueves': True, 'viernes': True, 'sabado': False, 'domingo': False
    },
    'LUN_SAB': {
        'lunes': True, 'martes': True, 'miercoles': True,
        'jueves': True, 'viernes': True, 'sabado': True, 'domingo': False
    },
    'MAR_SAB': {
        'lunes': False, 'martes': True, 'miercoles': True,
        'jueves': True, 'viernes': True, 'sabado': True, 'domingo': False
    },
}


def es_dia_laboral(
    fecha: date,
    config_dias_laborales: Optional[Dict[str, bool]] = None,
    verificar_festivos: bool = True
) -> bool:
    """
    Verifica si una fecha es día laboral según configuración.
    También verifica que no sea festivo colombiano.
    
    Args:
        fecha: Fecha a verificar (date o datetime)
        config_dias_laborales: Configuración de días laborales.
            Formato: {'lunes': True, 'martes': True, ..., 'domingo': False}
        verificar_festivos: Si debe verificar festivos colombianos (default: True)
        
    Returns:
        True si es día laboral, False si no
    """
    # Asegurar que es tipo date
    if hasattr(fecha, 'date'):
        fecha = fecha.date()
    
    # Usar configuración default si no se proporciona
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    
    # Verificar si es festivo colombiano
    if verificar_festivos and es_festivo_colombiano(fecha):
        return False
    
    # Verificar según configuración de días laborales
    dia_nombre = DIAS_SEMANA_MAP[fecha.weekday()]
    return config_dias_laborales.get(dia_nombre, False)


def ajustar_a_dia_laboral(
    fecha: date,
    config_dias_laborales: Optional[Dict[str, bool]] = None,
    direccion: str = 'siguiente',
    max_intentos: int = 14
) -> date:
    """
    Ajusta una fecha al día laboral más cercano.
    
    Args:
        fecha: Fecha a ajustar
        config_dias_laborales: Configuración de días laborales
        direccion: 'siguiente' busca hacia adelante, 'anterior' hacia atrás
        max_intentos: Máximo de días a buscar (default: 14)
        
    Returns:
        Fecha ajustada al día laboral más cercano
    """
    # Asegurar que es tipo date
    if hasattr(fecha, 'date'):
        fecha = fecha.date()
    
    # Si ya es día laboral, retornar
    if es_dia_laboral(fecha, config_dias_laborales):
        return fecha
    
    # Buscar el día laboral más cercano
    delta = timedelta(days=1 if direccion == 'siguiente' else -1)
    fecha_actual = fecha
    
    for _ in range(max_intentos):
        fecha_actual = fecha_actual + delta
        if es_dia_laboral(fecha_actual, config_dias_laborales):
            return fecha_actual
    
    # Si no encuentra en max_intentos días, retornar fecha original
    return fecha


def obtener_ultimo_dia_mes(anio: int, mes: int) -> int:
    """
    Obtiene el último día de un mes.
    
    Args:
        anio: Año
        mes: Mes (1-12)
        
    Returns:
        Último día del mes
    """
    # Usar el día 1 del mes siguiente y restar 1
    if mes == 12:
        siguiente_mes = date(anio + 1, 1, 1)
    else:
        siguiente_mes = date(anio, mes + 1, 1)
    
    return (siguiente_mes - timedelta(days=1)).day


def calcular_fecha_pago_rango(
    anio: int,
    mes: int,
    dia_inicio_rango: int = 25,
    dia_fin_rango: int = 30,
    config_dias_laborales: Optional[Dict[str, bool]] = None
) -> date:
    """
    Calcula la fecha de pago dentro del rango especificado (ej: 25-30 del mes).
    Busca el primer día hábil dentro del rango, o el último día hábil antes del rango
    si no hay días hábiles en el rango.
    
    REGLA PRINCIPAL:
    - Buscar primer día hábil entre día_inicio_rango y día_fin_rango
    - Si no hay día hábil en el rango, retroceder al último día hábil anterior
    - Nunca pasar al mes siguiente
    
    Args:
        anio: Año del pago
        mes: Mes del pago (1-12)
        dia_inicio_rango: Día de inicio del rango (default: 25)
        dia_fin_rango: Día de fin del rango (default: 30)
        config_dias_laborales: Configuración de días laborales de la empresa
        
    Returns:
        Fecha de pago ajustada a día hábil dentro del rango
    """
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    
    # Obtener el último día real del mes
    ultimo_dia_mes = obtener_ultimo_dia_mes(anio, mes)
    
    # Ajustar el rango al último día del mes si es necesario
    dia_fin_real = min(dia_fin_rango, ultimo_dia_mes)
    dia_inicio_real = min(dia_inicio_rango, dia_fin_real)
    
    # Buscar primer día hábil en el rango
    for dia in range(dia_inicio_real, dia_fin_real + 1):
        fecha_candidata = date(anio, mes, dia)
        if es_dia_laboral(fecha_candidata, config_dias_laborales):
            return fecha_candidata
    
    # Si no hay día hábil en el rango, buscar el último día hábil anterior
    # Empezar desde día_inicio_rango - 1 y retroceder
    for dia in range(dia_inicio_real - 1, 0, -1):
        fecha_candidata = date(anio, mes, dia)
        if es_dia_laboral(fecha_candidata, config_dias_laborales):
            return fecha_candidata
    
    # Caso extremo: no hay días hábiles en todo el mes (no debería pasar)
    # Retornar el día inicio del rango como fallback
    return date(anio, mes, dia_inicio_real)


def obtener_ultimos_dias_habiles_mes(
    anio: int,
    mes: int,
    cantidad_dias: int = 2,
    config_dias_laborales: Optional[Dict[str, bool]] = None
) -> List[date]:
    """
    Obtiene los últimos N días hábiles de un mes.
    
    Args:
        anio: Año
        mes: Mes (1-12)
        cantidad_dias: Cantidad de días hábiles a obtener (default: 2)
        config_dias_laborales: Configuración de días laborales
        
    Returns:
        Lista de fechas de los últimos días hábiles (del más reciente al más antiguo)
    """
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    
    dias_habiles: List[date] = []
    ultimo_dia = obtener_ultimo_dia_mes(anio, mes)
    
    for dia in range(ultimo_dia, 0, -1):
        fecha_actual = date(anio, mes, dia)
        if es_dia_laboral(fecha_actual, config_dias_laborales):
            dias_habiles.append(fecha_actual)
            if len(dias_habiles) >= cantidad_dias:
                break
    
    return dias_habiles


def generar_fechas_cronograma(
    fecha_inicio: date,
    numero_cuotas: int,
    modalidad_pago: str,
    dia_inicio_rango_pago: int = 25,
    dia_fin_rango_pago: int = 30,
    config_dias_laborales: Optional[Dict[str, bool]] = None
) -> List[Dict]:
    """
    Genera las fechas del cronograma de pagos ajustadas a días hábiles.
    
    REGLA PRINCIPAL:
    Los pagos se realizan entre el día_inicio_rango_pago y dia_fin_rango_pago
    de cada mes, ajustando a día hábil según configuración de la empresa
    y festivos colombianos.
    
    Args:
        fecha_inicio: Fecha de inicio del contrato
        numero_cuotas: Número de cuotas a generar
        modalidad_pago: 'MENSUAL', 'BIMESTRAL', 'TRIMESTRAL', 'SEMESTRAL', 'ANUAL', 'UNICO_PAGO'
        dia_inicio_rango_pago: Día de inicio del rango de pago (default: 25)
        dia_fin_rango_pago: Día de fin del rango de pago (default: 30)
        config_dias_laborales: Configuración de días laborales de la empresa
        
    Returns:
        Lista de diccionarios con número de cuota y fecha de pago
    """
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    
    # Mapeo de modalidad a meses de incremento
    incrementos_meses = {
        'MENSUAL': 1,
        'BIMESTRAL': 2,
        'TRIMESTRAL': 3,
        'SEMESTRAL': 6,
        'ANUAL': 12,
        'UNICO_PAGO': 0
    }
    
    incremento = incrementos_meses.get(modalidad_pago, 1)
    fechas_cronograma: List[Dict] = []
    
    # Asegurar que es tipo date
    if hasattr(fecha_inicio, 'date'):
        fecha_inicio = fecha_inicio.date()
    
    for i in range(numero_cuotas):
        # Calcular mes y año del pago
        if modalidad_pago == 'UNICO_PAGO':
            mes_pago = fecha_inicio.month
            anio_pago = fecha_inicio.year
        else:
            # El primer pago es en el mes siguiente al inicio
            meses_adicionales = (i + 1) * incremento
            mes_total = fecha_inicio.month + meses_adicionales - 1  # -1 porque empezamos desde mes actual
            anio_pago = fecha_inicio.year + (mes_total // 12)
            mes_pago = (mes_total % 12) + 1
            
            # Corrección para cuando el mes es diciembre
            if mes_pago == 0:
                mes_pago = 12
                anio_pago -= 1
        
        # Calcular fecha de pago dentro del rango
        fecha_pago = calcular_fecha_pago_rango(
            anio_pago,
            mes_pago,
            dia_inicio_rango_pago,
            dia_fin_rango_pago,
            config_dias_laborales
        )
        
        fechas_cronograma.append({
            'numero_cuota': i + 1,
            'fecha_pago': fecha_pago,
            'mes': mes_pago,
            'anio': anio_pago
        })
    
    return fechas_cronograma


def obtener_resumen_dias_laborales(config_dias_laborales: Dict[str, bool]) -> str:
    """
    Genera un resumen legible de la configuración de días laborales.
    
    Args:
        config_dias_laborales: Configuración de días laborales
        
    Returns:
        String describiendo los días laborales (ej: "Lunes a Viernes")
    """
    dias_orden = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado', 'domingo']
    dias_activos = [dia for dia in dias_orden if config_dias_laborales.get(dia, False)]
    
    if not dias_activos:
        return 'Ningún día configurado'
    
    if len(dias_activos) == 7:
        return 'Todos los días'
    
    # Detectar patrones comunes
    if dias_activos == ['lunes', 'martes', 'miercoles', 'jueves', 'viernes']:
        return 'Lunes a Viernes'
    
    if dias_activos == ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado']:
        return 'Lunes a Sábado'
    
    if dias_activos == ['martes', 'miercoles', 'jueves', 'viernes', 'sabado']:
        return 'Martes a Sábado'
    
    # Si no coincide con patrones, listar días activos
    nombres_capitalizados = [dia.capitalize() for dia in dias_activos]
    
    if len(nombres_capitalizados) <= 3:
        return ', '.join(nombres_capitalizados)
    
    return f'{len(nombres_capitalizados)} días por semana'


def crear_snapshot_configuracion(
    config_dias_laborales: Dict[str, bool],
    dia_inicio_rango: int = 25,
    dia_fin_rango: int = 30,
    ajustar_pagos_primeros_dias: bool = True,
    dia_limite_pago_mes: int = 28
) -> Dict:
    """
    Crea un snapshot de la configuración de días laborales para guardar
    junto con un cronograma. Esto permite que el cronograma mantenga
    su configuración original aunque la empresa cambie después.
    
    Args:
        config_dias_laborales: Configuración de días laborales
        dia_inicio_rango: Día inicio del rango de pago
        dia_fin_rango: Día fin del rango de pago
        ajustar_pagos_primeros_dias: Si ajusta pagos de primeros días
        dia_limite_pago_mes: Día límite del mes
        
    Returns:
        Diccionario con toda la configuración para snapshot
    """
    return {
        'dias_laborales': config_dias_laborales.copy(),
        'dia_inicio_rango_pago': dia_inicio_rango,
        'dia_fin_rango_pago': dia_fin_rango,
        'ajustar_pagos_primeros_dias': ajustar_pagos_primeros_dias,
        'dia_limite_pago_mes': dia_limite_pago_mes,
        'resumen': obtener_resumen_dias_laborales(config_dias_laborales)
    }


def calcular_dias_trabajados_mes(
    fecha_inicio: date,
    anio: int,
    mes: int
) -> Tuple[int, int, bool]:
    """
    Calcula los días del mes que le corresponden trabajar según fecha de inicio.
    
    REGLA: Si el contrato inicia del 1 al 5, se considera mes completo.
    
    Args:
        fecha_inicio: Fecha de inicio del contrato
        anio: Año
        mes: Mes (1-12)
        
    Returns:
        Tupla (días_trabajados, días_mes, es_mes_completo)
    """
    if hasattr(fecha_inicio, 'date'):
        fecha_inicio = fecha_inicio.date()
    
    dias_mes = obtener_ultimo_dia_mes(anio, mes)
    dia_inicio = fecha_inicio.day
    
    # Si el contrato inicia del 1 al 5, se considera mes completo
    es_mes_completo = 1 <= dia_inicio <= 5
    
    if es_mes_completo:
        return (dias_mes, dias_mes, True)
    
    # Calcular días desde el día de inicio hasta fin de mes
    dias_trabajados = dias_mes - dia_inicio + 1
    
    return (dias_trabajados, dias_mes, False)


def generar_cronograma_inteligente(
    fecha_contrato: date,
    duracion_meses: int,
    valor_total: Decimal,
    vigencia_fiscal: int,
    modalidad_pago: str = 'MENSUAL',
    tiene_anticipo: bool = False,
    valor_anticipo: Decimal = Decimal('0'),
    config_dias_laborales: Optional[Dict[str, bool]] = None,
    dia_inicio_rango_pago: int = 25,
    dia_fin_rango_pago: int = 30
) -> List[Dict]:
    """
    Genera un cronograma de pagos inteligente que:
    1. NO se sale de la vigencia fiscal actual
    2. Aplica regla de primeros 5 días (mes completo si contrato del 1-5)
    3. Calcula pago proporcional si contrato después del día 5
    4. Programa pagos entre el 25-30 de cada mes
    5. Respeta días laborales y festivos colombianos
    
    REGLAS PRINCIPALES:
    - Contrato firmado días 1-5: Primer mes se paga completo
    - Contrato firmado después del día 5: Primer mes proporcional
    - El primer pago siempre es entre el 25-30 del MES DEL CONTRATO
    - Último pago debe quedar dentro de la vigencia fiscal
    
    Args:
        fecha_contrato: Fecha del contrato
        duracion_meses: Duración del contrato en meses
        valor_total: Valor total del contrato
        vigencia_fiscal: Año de la vigencia fiscal (los pagos no pueden salir de este año)
        modalidad_pago: 'MENSUAL', 'BIMESTRAL', 'TRIMESTRAL', etc.
        tiene_anticipo: Si el contrato tiene anticipo
        valor_anticipo: Valor del anticipo
        config_dias_laborales: Configuración de días laborales
        dia_inicio_rango_pago: Día inicio del rango de pago (default: 25)
        dia_fin_rango_pago: Día fin del rango de pago (default: 30)
        
    Returns:
        Lista de diccionarios con información de cada cuota del cronograma
    """
    if config_dias_laborales is None:
        config_dias_laborales = CONFIG_DEFAULT_DIAS_LABORALES
    
    # Asegurar tipos correctos
    if hasattr(fecha_contrato, 'date'):
        fecha_contrato = fecha_contrato.date()
    
    valor_total = Decimal(str(valor_total))
    valor_anticipo = Decimal(str(valor_anticipo))
    
    dia_contrato = fecha_contrato.day
    mes_contrato = fecha_contrato.month
    anio_contrato = fecha_contrato.year
    
    # Calcular el valor restante después del anticipo
    valor_restante = valor_total - valor_anticipo
    
    # Calcular información del primer mes
    dias_trabajados, dias_mes, es_mes_completo = calcular_dias_trabajados_mes(
        fecha_contrato, anio_contrato, mes_contrato
    )
    
    cuotas: List[Dict] = []
    numero_cuota_actual = 1
    total_distribuido = Decimal('0')
    
    # Mapeo de modalidad a meses de incremento
    incrementos_meses = {
        'MENSUAL': 1,
        'BIMESTRAL': 2,
        'TRIMESTRAL': 3,
        'SEMESTRAL': 6,
        'ANUAL': 12,
        'UNICO_PAGO': 0
    }
    incremento = incrementos_meses.get(modalidad_pago, 1)
    
    # Calcular número de pagos según modalidad
    numero_pagos = duracion_meses
    if modalidad_pago != 'MENSUAL' and modalidad_pago != 'UNICO_PAGO':
        numero_pagos = (duracion_meses + incremento - 1) // incremento  # Redondeo hacia arriba
    if modalidad_pago == 'UNICO_PAGO':
        numero_pagos = 1
    
    # Si hay anticipo, agregarlo primero
    if tiene_anticipo and valor_anticipo > 0:
        valor_anticipo_redondeado = round(valor_anticipo, 0)
        porcentaje_anticipo = (valor_anticipo_redondeado / valor_total * 100) if valor_total > 0 else Decimal('0')
        total_distribuido += valor_anticipo_redondeado
        
        # Fecha del anticipo: entre 25-30 del mes del contrato
        fecha_anticipo = calcular_fecha_pago_rango(
            anio_contrato, mes_contrato,
            dia_inicio_rango_pago, dia_fin_rango_pago,
            config_dias_laborales
        )
        
        cuotas.append({
            'numero_cuota': 1,  # Anticipo es cuota 1
            'fecha_pago': fecha_anticipo,
            'valor_cuota': valor_anticipo_redondeado,
            'porcentaje': round(porcentaje_anticipo, 2),
            'porcentaje_cuota': round(porcentaje_anticipo, 2),
            'descripcion': 'Anticipo',
            'es_proporcional': False,
            'dias_trabajados': None,
            'dias_mes': None
        })
        
        # Incrementar el contador de cuotas para las siguientes cuotas
        numero_cuota_actual = 2
    
    # Calcular valor base por cuota (sin el primer mes si es proporcional)
    valor_primer_mes = Decimal('0')
    numero_cuotas_completas = numero_pagos
    
    if not es_mes_completo and numero_pagos > 1 and modalidad_pago == 'MENSUAL':
        # Primer mes proporcional
        proporcion = Decimal(str(dias_trabajados)) / Decimal(str(dias_mes))
        valor_primer_mes = round((valor_restante / numero_pagos) * proporcion, 0)
        numero_cuotas_completas = numero_pagos - 1
    
    # Valor por cuota completa
    if numero_cuotas_completas > 0:
        valor_cuota_completa = round((valor_restante - valor_primer_mes) / numero_cuotas_completas, 0)
    else:
        valor_cuota_completa = valor_restante
    
    # Mes máximo permitido (diciembre de la vigencia)
    mes_maximo_permitido = 12
    anio_maximo_permitido = vigencia_fiscal
    
    # Generar las cuotas
    for i in range(numero_pagos):
        es_primera_cuota = i == 0
        es_ultima_cuota = i == numero_pagos - 1
        
        # Calcular mes y año del pago
        if modalidad_pago == 'UNICO_PAGO':
            # Pago único: en el mes del contrato
            mes_pago = mes_contrato
            anio_pago = anio_contrato
        else:
            # Primer pago en el mes del contrato, los siguientes incrementan
            meses_adicionales = i * incremento
            mes_total = mes_contrato + meses_adicionales - 1
            anio_pago = anio_contrato + (mes_total // 12)
            mes_pago = (mes_total % 12) + 1
        
        # VALIDACIÓN: No permitir pagos fuera de la vigencia fiscal
        if anio_pago > anio_maximo_permitido or (anio_pago == anio_maximo_permitido and mes_pago > mes_maximo_permitido):
            # Ajustar al último mes de la vigencia
            anio_pago = anio_maximo_permitido
            mes_pago = mes_maximo_permitido
        
        # Calcular fecha de pago dentro del rango 25-30
        fecha_pago = calcular_fecha_pago_rango(
            anio_pago, mes_pago,
            dia_inicio_rango_pago, dia_fin_rango_pago,
            config_dias_laborales
        )
        
        # Calcular valor de la cuota
        es_proporcional = False
        dias_trabajados_cuota = None
        dias_mes_cuota = None
        
        if es_primera_cuota and not es_mes_completo and modalidad_pago == 'MENSUAL':
            # Primera cuota proporcional
            valor_cuota = valor_primer_mes
            es_proporcional = True
            dias_trabajados_cuota = dias_trabajados
            dias_mes_cuota = dias_mes
        elif es_ultima_cuota:
            # Última cuota: ajustar para que sume exactamente el valor total
            # Restar el total ya distribuido del valor restante (sin contar anticipo)
            valor_cuota = valor_restante - total_distribuido + (valor_anticipo if tiene_anticipo and valor_anticipo > 0 else Decimal('0'))
        else:
            # Cuotas normales
            valor_cuota = valor_cuota_completa
        
        total_distribuido += valor_cuota
        
        porcentaje_cuota = (valor_cuota / valor_total * 100) if valor_total > 0 else Decimal('0')
        
        descripcion = f'Cuota {numero_cuota_actual} de {numero_pagos}'
        if es_proporcional:
            descripcion = f'Cuota {numero_cuota_actual} de {numero_pagos} (proporcional: {dias_trabajados}/{dias_mes} días)'
        
        cuotas.append({
            'numero_cuota': numero_cuota_actual,
            'fecha_pago': fecha_pago,
            'valor_cuota': valor_cuota,
            'porcentaje': round(porcentaje_cuota, 2),
            'porcentaje_cuota': round(porcentaje_cuota, 2),  # Alias para compatibilidad con modelo
            'descripcion': descripcion,
            'es_proporcional': es_proporcional,
            'dias_trabajados': dias_trabajados_cuota,
            'dias_mes': dias_mes_cuota
        })
        
        numero_cuota_actual += 1
    
    # Verificar que la suma sea correcta y ajustar última cuota si es necesario
    suma_total = sum(c['valor_cuota'] for c in cuotas)
    diferencia = valor_total - suma_total
    
    if abs(diferencia) > Decimal('0.01') and cuotas:
        # Ajustar la última cuota (la que tiene el numero_cuota más alto)
        ultima_cuota = max(cuotas, key=lambda x: x['numero_cuota'])
        ultima_cuota['valor_cuota'] += diferencia
        
        # Asegurar que no sea negativa o cero
        if ultima_cuota['valor_cuota'] < Decimal('0.01'):
            ultima_cuota['valor_cuota'] = Decimal('0.01')
        
        ultima_cuota['porcentaje'] = round((ultima_cuota['valor_cuota'] / valor_total * 100), 2) if valor_total > 0 else Decimal('0')
        ultima_cuota['porcentaje_cuota'] = ultima_cuota['porcentaje']
    
    return cuotas


def obtener_config_dias_laborales_empresa(empresa, fecha=None) -> Dict:
    """
    Obtiene la configuración de días laborales vigente de una empresa.
    
    Esta función es un helper que facilita obtener la configuración
    de días laborales desde el modelo ConfiguracionDiasLaboralesHistorial.
    
    Args:
        empresa: Instancia de Empresa
        fecha: Fecha para la cual buscar configuración (default: hoy)
        
    Returns:
        dict: Diccionario con la configuración de días laborales
              Incluye: tipo_horario, dias_laborales, dia_inicio_rango_pago, 
                       dia_fin_rango_pago, ajustar_pagos_primeros_dias, etc.
    """
    from django.utils import timezone
    from apps.comun.models import ConfiguracionDiasLaboralesHistorial
    
    if fecha is None:
        fecha = timezone.now().date()
    
    try:
        config = ConfiguracionDiasLaboralesHistorial.obtener_configuracion_vigente(
            empresa=empresa,
            fecha=fecha
        )
        
        if hasattr(config, 'to_dict'):
            return config.to_dict()
        elif isinstance(config, dict):
            return config
        else:
            # Fallback: usar configuración de la empresa directamente
            return {
                'tipo_horario': getattr(empresa, 'tipo_horario', 'LUN_VIE'),
                'dias_laborales': empresa.get_dias_laborales_config() if hasattr(empresa, 'get_dias_laborales_config') else CONFIG_DEFAULT_DIAS_LABORALES,
                'ajustar_pagos_primeros_dias': getattr(empresa, 'ajustar_pagos_primeros_dias', True),
                'dia_limite_pago_mes': getattr(empresa, 'dia_limite_pago_mes', 5),
                'dia_inicio_rango_pago': getattr(empresa, 'dia_inicio_rango_pago', 25),
                'dia_fin_rango_pago': getattr(empresa, 'dia_fin_rango_pago', 30),
            }
    except Exception as e:
        # En caso de error, retornar configuración por defecto
        return {
            'tipo_horario': 'LUN_VIE',
            'dias_laborales': CONFIG_DEFAULT_DIAS_LABORALES,
            'ajustar_pagos_primeros_dias': True,
            'dia_limite_pago_mes': 5,
            'dia_inicio_rango_pago': 25,
            'dia_fin_rango_pago': 30,
        }


# Exportar funciones principales
__all__ = [
    'es_dia_laboral',
    'ajustar_a_dia_laboral',
    'obtener_ultimo_dia_mes',
    'calcular_fecha_pago_rango',
    'obtener_ultimos_dias_habiles_mes',
    'generar_fechas_cronograma',
    'obtener_resumen_dias_laborales',
    'crear_snapshot_configuracion',
    'calcular_dias_trabajados_mes',
    'generar_cronograma_inteligente',
    'obtener_config_dias_laborales_empresa',
    'CONFIG_DEFAULT_DIAS_LABORALES',
    'CONFIGURACIONES_HORARIO',
    'DIAS_SEMANA_MAP',
]