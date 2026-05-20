"""
Modelos del módulo CDP (Certificado de Disponibilidad Presupuestal)
"""
from .cdp_model import CertificadoDisponibilidadPresupuestal
from .cdp_detalle_model import CDPDetalle

__all__ = [
    'CertificadoDisponibilidadPresupuestal',
    'CDPDetalle',
]
