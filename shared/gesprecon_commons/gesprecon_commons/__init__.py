"""gesprecon-commons — librería compartida entre servicios y monolito.

Re-exporta los símbolos públicos de cada módulo. Importar siempre desde el paquete raíz:

    from gesprecon_commons import (
        CENTAVO, to_decimal, m2_str,
        es_festivo_colombiano, obtener_festivos_colombianos,
        validar_fecha_habil,
        EventEnvelope, build_event, OUTBOX_PENDING,
        tenant_context, require_current_tenant_id,
        calcular_dv_nit, formatear_nit,
    )
"""

from .decimal_helpers import (
    CENTAVO,
    CERO,
    MoneyLike,
    m2,
    m2_str,
    redondear,
    to_decimal,
)
from .dias_laborales import (
    CONFIG_DEFAULT_DIAS_LABORALES,
    CONFIGURACIONES_HORARIO,
    DIAS_SEMANA_MAP,
    ajustar_a_dia_laboral,
    calcular_dias_trabajados_mes,
    calcular_fecha_pago_rango,
    crear_snapshot_configuracion,
    es_dia_laboral,
    generar_cronograma_inteligente,
    generar_fechas_cronograma,
    obtener_resumen_dias_laborales,
    obtener_ultimo_dia_mes,
    obtener_ultimos_dias_habiles_mes,
)
from .event_envelope import EventEnvelope
from .fecha_habil import FestivoEmpresaLookup, ajustar_a_dia_habil, validar_fecha_habil
from .festivos_colombianos import (
    FESTIVOS_FIJOS,
    FESTIVOS_TRASLADABLES,
    calcular_domingo_pascua,
    contar_dias_habiles_entre_fechas,
    es_festivo_colombiano,
    mover_a_siguiente_lunes,
    obtener_festivos_colombianos,
    obtener_festivos_del_mes,
    obtener_nombre_festivo,
)
from .identificacion import (
    TIPOS_IDENTIFICACION,
    TIPOS_VALIDOS,
    TipoIdentificacion,
    calcular_dv_nit,
    es_tipo_valido,
    formatear_nit,
    validar_nit_con_dv,
)
from .outbox import (
    OUTBOX_FAILED,
    OUTBOX_PENDING,
    OUTBOX_PUBLISHED,
    OUTBOX_STATUSES,
    OutboxEventProtocol,
    build_event,
)
from .tenant_context import (
    TenantNotActiveError,
    get_current_tenant_id,
    require_current_tenant_id,
    tenant_context,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    # decimal
    "MoneyLike",
    "CENTAVO",
    "CERO",
    "to_decimal",
    "redondear",
    "m2",
    "m2_str",
    # festivos
    "FESTIVOS_FIJOS",
    "FESTIVOS_TRASLADABLES",
    "calcular_domingo_pascua",
    "mover_a_siguiente_lunes",
    "obtener_festivos_colombianos",
    "es_festivo_colombiano",
    "obtener_nombre_festivo",
    "obtener_festivos_del_mes",
    "contar_dias_habiles_entre_fechas",
    # días laborales
    "DIAS_SEMANA_MAP",
    "CONFIG_DEFAULT_DIAS_LABORALES",
    "CONFIGURACIONES_HORARIO",
    "es_dia_laboral",
    "ajustar_a_dia_laboral",
    "obtener_ultimo_dia_mes",
    "calcular_fecha_pago_rango",
    "obtener_ultimos_dias_habiles_mes",
    "generar_fechas_cronograma",
    "obtener_resumen_dias_laborales",
    "crear_snapshot_configuracion",
    "calcular_dias_trabajados_mes",
    "generar_cronograma_inteligente",
    # fecha hábil
    "FestivoEmpresaLookup",
    "validar_fecha_habil",
    "ajustar_a_dia_habil",
    # identificación
    "TipoIdentificacion",
    "TIPOS_IDENTIFICACION",
    "TIPOS_VALIDOS",
    "es_tipo_valido",
    "calcular_dv_nit",
    "formatear_nit",
    "validar_nit_con_dv",
    # eventos
    "EventEnvelope",
    "build_event",
    "OUTBOX_PENDING",
    "OUTBOX_PUBLISHED",
    "OUTBOX_FAILED",
    "OUTBOX_STATUSES",
    "OutboxEventProtocol",
    # tenant context
    "tenant_context",
    "get_current_tenant_id",
    "require_current_tenant_id",
    "TenantNotActiveError",
]
