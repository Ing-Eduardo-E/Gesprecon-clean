"""
Modelos de Obligaciones Presupuestales (OP)
"""

from .op_model import ObligacionPresupuestal, EstadoOP
from .cronograma_op_model import CronogramaPagoOP, EstadoCuotaOP
from .op_detalle_rubro_model import OPDetalleRubro

__all__ = [
    'ObligacionPresupuestal',
    'EstadoOP',
    'CronogramaPagoOP',
    'EstadoCuotaOP',
    'OPDetalleRubro',
]

