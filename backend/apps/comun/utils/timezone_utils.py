"""
Utilidades de Timezone para Colombia

Este módulo proporciona funciones para manejar fechas en la zona
horaria de Colombia (America/Bogota, UTC-5), evitando
problemas de conversión de timezone.

Las funciones principales son:
- get_colombia_date_today(): Obtiene la fecha actual en Colombia
- get_colombia_datetime_now(): Obtiene el datetime actual en Colombia
- naive_date_from_string(): Convierte string a date sin conversión de timezone
"""
from datetime import datetime, date
from django.utils import timezone


# ============================================================================
# CONSTANTES
# ============================================================================

COLOMBIA_TZ = 'America/Bogota'


# ============================================================================
# FUNCIONES PRINCIPALES
# ============================================================================

def get_colombia_date_today() -> date:
    """
    Obtiene la fecha actual en la zona horaria de Colombia.

    Esta función debe usarse para fechas civiles (como fechas de
    expedición, fechas de apertura/cierre de vigencias, etc.)
    que no deben cambiar según la zona horaria del servidor.

    Returns:
        date: Fecha actual en Colombia (UTC-5)

    Ejemplo:
        >>> get_colombia_date_today()
        datetime.date(2026, 2, 21)
    """
    # Activar timezone de Colombia
    tz = timezone.activate(COLOMBIA_TZ)

    # Obtener fecha actual
    colombia_now = timezone.now()
    result = colombia_now.date()

    # Desactivar para no afectar otras operaciones
    timezone.deactivate()

    return result


def get_colombia_datetime_now() -> datetime:
    """
    Obtiene el datetime actual en la zona horaria de Colombia.

    Esta función debe usarse para datetimes que necesitan incluir
    la hora, manteniendo la zona horaria correcta.

    Returns:
        datetime: Datetime actual en Colombia (UTC-5, timezone-aware)

    Ejemplo:
        >>> get_colombia_datetime_now()
        datetime.datetime(2026, 2, 21, 10, 30, 0, tzinfo=zoneinfo.ZoneInfo('America/Bogota'))
    """
    # Activar timezone de Colombia
    tz = timezone.activate(COLOMBIA_TZ)

    # Obtener datetime actual
    result = timezone.now()

    # Desactivar para no afectar otras operaciones
    timezone.deactivate()

    return result


def naive_date_from_string(value: str, fmt: str = '%Y-%m-%d') -> date:
    """
    Convierte un string a date sin conversión de timezone.

    Esta función es útil para parsear fechas de input de usuario
    sin que se apliquen conversiones de timezone.

    Args:
        value: String de fecha (ej: '2026-02-21' o '21-02-2026')
        fmt: Formato de fecha (default: '%Y-%m-%d')

    Returns:
        date: Objeto date sin timezone

    Raises:
        ValueError: Si el string no tiene el formato esperado

    Ejemplo:
        >>> naive_date_from_string('2026-02-21')
        datetime.date(2026, 2, 21)

        >>> naive_date_from_string('21-02-2026', '%d-%m-%Y')
        datetime.date(2026, 2, 21)
    """
    dt = datetime.strptime(value, fmt)
    return dt.date()


def naive_date_from_iso_string(value: str) -> date:
    """
    Convierte un string ISO (YYYY-MM-DD) a date sin timezone.

    Esta es la forma más común de recibir fechas del frontend.

    Args:
        value: String de fecha en formato ISO (ej: '2026-02-21')

    Returns:
        date: Objeto date sin timezone

    Raises:
        ValueError: Si el string no tiene formato ISO válido

    Ejemplo:
        >>> naive_date_from_iso_string('2026-02-21')
        datetime.date(2026, 2, 21)
    """
    return naive_date_from_string(value, '%Y-%m-%d')


def naive_date_from_colombian_string(value: str) -> date:
    """
    Convierte un string en formato colombiano (DD-MM-YYYY) a date.

    Args:
        value: String de fecha (ej: '21-02-2026')

    Returns:
        date: Objeto date sin timezone

    Raises:
        ValueError: Si el string no tiene el formato esperado

    Ejemplo:
        >>> naive_date_from_colombian_string('21-02-2026')
        datetime.date(2026, 2, 21)
    """
    return naive_date_from_string(value, '%d-%m-%Y')


def date_to_iso_string(value: date) -> str:
    """
    Convierte un objeto date a string ISO (YYYY-MM-DD).

    Esta función es útil para serializar fechas para el frontend.

    Args:
        value: Objeto date

    Returns:
        str: String en formato ISO (YYYY-MM-DD)

    Ejemplo:
        >>> date_to_iso_string(datetime.date(2026, 2, 21))
        '2026-02-21'
    """
    return value.isoformat()


# ============================================================================
# FUNCIONES DE UTILIDAD
# ============================================================================

def is_date_in_colombia_tz(d: datetime) -> bool:
    """
    Verifica si un datetime está en timezone de Colombia.

    Args:
        d: Datetime a verificar

    Returns:
        bool: True si el datetime tiene timezone de Colombia
    """
    from zoneinfo import ZoneInfo
    colombia_tz = ZoneInfo(COLOMBIA_TZ)
    return d.tzinfo == colombia_tz


def convert_to_colombia_tz(d: datetime) -> datetime:
    """
    Convierte un datetime a timezone de Colombia.

    Args:
        d: Datetime a convertir (puede ser naive o timezone-aware)

    Returns:
        datetime: Datetime en timezone de Colombia

    Ejemplo:
        >>> utc_now = datetime(2026, 2, 21, 15, 30, 0, tzinfo=ZoneInfo('UTC'))
        >>> convert_to_colombia_tz(utc_now)
        datetime.datetime(2026, 2, 21, 10, 30, 0, tzinfo=ZoneInfo('America/Bogota'))
    """
    from zoneinfo import ZoneInfo
    colombia_tz = ZoneInfo(COLOMBIA_TZ)

    if d.tzinfo is None:
        # Si es naive, asumir que está en UTC
        d = d.replace(tzinfo=ZoneInfo('UTC'))

    return d.astimezone(colombia_tz)


def start_of_colombia_year(year: int) -> date:
    """
    Obtiene la fecha de inicio del año en Colombia.

    Args:
        year: Año fiscal

    Returns:
        date: 1 de enero del año especificado

    Ejemplo:
        >>> start_of_colombia_year(2026)
        datetime.date(2026, 1, 1)
    """
    return date(year, 1, 1)


def end_of_colombia_year(year: int) -> date:
    """
    Obtiene la fecha de fin del año en Colombia.

    Args:
        year: Año fiscal

    Returns:
        date: 31 de diciembre del año especificado

    Ejemplo:
        >>> end_of_colombia_year(2026)
        datetime.date(2026, 12, 31)
    """
    return date(year, 12, 31)
